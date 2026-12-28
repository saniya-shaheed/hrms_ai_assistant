from datetime import date, timedelta
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.leave_calender import get_working_days
from app.models.users import Users
from app.repositories.employees import get_employee_by_id
from app.repositories.leave_approvals import create_leave_approval_record, get_leave_request_for_update, get_pending_leave_requests
from app.repositories.leave_balances import adjust_leave_balance, create_leave_balance_record, get_balance_by_id, get_balances_by_employee
from app.repositories.leave_entitlement_rules import create_entitlement_rule_record, get_entitlement_days_by_leave_type, get_entitlement_rule_by_id, get_overlapping_entitlement_rule, update_entitlement_rule_record
from app.repositories.leave_requests import create_leave_request_record, get_leave_balance_for_year, get_leave_request_by_id, get_overlapping_leave_request, get_pending_leave_days
from app.repositories.leave_types import create_leave_type_record, get_leave_type_by_code, get_leave_type_by_id, get_leave_type_by_name, update_leave_type_record
from app.repositories.public_holidays import get_duplicate_public_holiday, get_public_holiday_by_id, update_public_holiday_record
from app.repositories.users import get_user_permissions
from app.schema.leave_balances_trasactions import LeaveBalanceAdjustment, LeaveBalancesOut
from app.schema.leave_entitlement_rules import LeaveEntitlementRulesCreate, LeaveEntitlementRulesUpdate
from app.schema.leave_requests import LeaveRequestsCreate
from app.schema.leave_types import LeaveTypesCreate, LeaveTypesUpdate
from app.schema.public_holidays import PublicHolidaysUpdate

def create_leave_type_service(db: Session, leave_type_data: LeaveTypesCreate):
    try:
        # Check duplicate leave type code
        existing_leave_type_code = get_leave_type_by_code(
            db,
            leave_type_data.leave_type_code
        )
        
        if existing_leave_type_code:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Leave type code already exists"
            )

        # Check duplicate leave type name
        existing_leave_type_name = get_leave_type_by_name(
            db,
            leave_type_data.leave_type_name
        )
                
        if existing_leave_type_name:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Leave type name already exists"
            )
                
        return create_leave_type_record(
            db,
            leave_type_data.model_dump()
        )
        
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Leave type conflicts with existing records"
        )

def update_leave_type_service(db: Session, leave_type_id: int, leave_type_data: LeaveTypesUpdate):
    try:
        # Find leave type
        leave_type = get_leave_type_by_id(
            db,
            leave_type_id
        )
        
        if leave_type is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Leave type not found"
            )
        
        # Retrieve only the supplied fields
        update_data = leave_type_data.model_dump(
            exclude_unset=True
        )
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields provided for update"
            )
        
        # Required fields cannot be NULL
        required_fields = [
            "leave_type_code",
            "leave_type_name",
            "is_paid",
            "requires_approval",
            "min_notice_calender_days",
            "is_active"
        ]
        
        for field in required_fields:
            if field in update_data and update_data[field] is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"{field} cannot be null"
                )
        
        # Check duplicate leave type code
        if update_data.get("leave_type_code") is not None:
        
            existing_leave_type_code = get_leave_type_by_code(
                db,
                update_data["leave_type_code"],
                exclude_leave_type_id=leave_type_id
            )
        
            if existing_leave_type_code:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Leave type code already exists"                    
                )

        # Check duplicate leave type name
        if update_data.get("leave_type_name") is not None:
                    
            existing_leave_type_name = get_leave_type_by_name(
                db,
                update_data["leave_type_name"]
            )
                    
            if existing_leave_type_name:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Leave type name already exists"                    
                )
        
        return update_leave_type_record(
            db,
            leave_type,
            update_data
        )
        
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Leave type update conflicts with existing records: {e}"
        )

def create_leave_entitlement_rule_service(db: Session, rule_data: LeaveEntitlementRulesCreate):
    try:
        # Check leave type
        leave_type = get_leave_type_by_id(
            db,
            rule_data.leave_type_id
        )

        if leave_type is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Leave type not found"
            )

        if not leave_type.is_active: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot create entitlement for an inactive leave type"
            )

        # Check overlapping active rules
        if rule_data.is_active:
            existing_rule = get_overlapping_entitlement_rule(
                db,
                rule_data.leave_type_id,
                rule_data.employment_category,
                rule_data.effective_from,
                rule_data.effective_to
            )

            if existing_rule:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="An active entitlement rule already exists for this leave type, category and effective period"
                )

        return create_entitlement_rule_record(
            db,
            rule_data.model_dump()
        )

    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Entitlement rule conflicts with existing database records: {e}"
        )

def update_entitlement_rule_service(db: Session, entitlement_rule_id: int, rule_data: LeaveEntitlementRulesUpdate):
    try:
        # Find existing rule
        rule = get_entitlement_rule_by_id(
            db,
            entitlement_rule_id
        )
        
        if rule is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Entitlement rule not found"
            )
        
        update_data = rule_data.model_dump(
            exclude_unset=True
        )
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields provided for update"
            )
        
        # Required fields cannot be NULL
        required_fields = [
            "leave_type_id",
            "employment_category",
            "entitlement_days",
            "effective_from",
            "is_active"
        ]
        
        for field in required_fields:
            if field in update_data and update_data[field] is None:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"{field} cannot be null"                    
                )
        
            # Determine the final values after applying PATCH
            leave_type_id = update_data.get(
                "leave_type_id",
                rule.leave_type_id
            )
        
            employment_category = update_data.get(
                "employment_category",
                rule.employment_category
            )
        
            effective_from = update_data.get(
                "effective_from",
                rule.effective_from
            )
        
            effective_to = update_data.get(
                "effective_to",
                rule.effective_to
            )
        
            is_active = update_data.get(
                "is_active",
                rule.is_active
            )
        
        # Validate date range
        if (
            effective_to is not None
            and effective_to < effective_from # type: ignore
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Effective to date cannot be earlier than effective from date"
            )
        
        # Validate leave type
        leave_type = get_leave_type_by_id(
            db,
            leave_type_id
        )
        
        if leave_type is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Leave type not found"
            )
        
        if is_active and not leave_type.is_active: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot activate an entitlement rule for an inactive leave type"
            )
        
         # Check overlapping rules when the resulting rule is active
        if is_active:
            existing_rule = get_overlapping_entitlement_rule(
                db,
                leave_type_id,
                employment_category,
                effective_from,
                effective_to,
                exclude_rule_id=entitlement_rule_id
            )
        
            if existing_rule:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Another active entitlement rule overlaps with this rule"
                )
                
        return update_entitlement_rule_record(
            db,
            rule,
            update_data
        )
        
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Entitlement rule update conflicts with existing records: {e}"
        )

def get_leave_balance_by_employee_service(db: Session, employee_id: int, current_user: Users, balance_year: int| None = None):
    try:

        employee = get_employee_by_id(
            db,
            employee_id            
        )
                
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,                    
                detail="Employee not found"
            )

        # Allow to view user's own balance
        if employee_id == current_user.employee_id:
            return get_balances_by_employee(
                db,
                employee_id,
                balance_year=balance_year
            )
        
        
        
        permissions = get_user_permissions(
            db,
            current_user.user_id # type: ignore
        )
        
        permission_codes = {
            permission.permission_code
            for permission in permissions            
        }

        if "leave.balance.read_all" in permission_codes:
            return get_balances_by_employee(
                db,
                employee_id,
                balance_year=balance_year
            )

        if "leave.balance.read_team" in permission_codes:
            if employee.manager_employee_id != current_user.employee_id: # type: ignore
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You only have permission to view leave balances for your direct team members."
                )
        
            return get_balances_by_employee(
                db,
                employee_id,
                balance_year=balance_year
            )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view other's leave balances.",
        )

    except HTTPException:
        raise

    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Error retrieving leave balances: {e}"
        )

def create_leave_balance_service(db: Session, balance_data: LeaveBalancesOut):
    try:
        employee = get_employee_by_id(db, balance_data.employee_id)
        if not employee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Employee not found"
            )

        leave_type = get_leave_type_by_code(db, balance_data.leave_type_code)
        if not leave_type:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Leave type not found"
            )

        entitlement_days_data = get_entitlement_days_by_leave_type(db, balance_data.leave_type_code)
        if not entitlement_days_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Entitlement for requested leave not found"
            )

        entitlement_days = entitlement_days_data.entitlement_days # type: ignore

        return create_leave_balance_record(db, balance_data, entitlement_days) # type: ignore
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Error creating leave balances: {e}"
        )

    
def update_leave_balance_service(db: Session, balance_id: int, adjustment_data: LeaveBalanceAdjustment, current_user: Users):
        try:
            # Find the balance record
            balance = get_balance_by_id(
                db,
                balance_id
            )
    
            if balance is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Leave balance not found"
                )
            
            updated_balance, transaction = adjust_leave_balance(
                db=db,
                balance=balance,
                transaction_type="MANUAL_ADJUSTMENT",
                days_delta=adjustment_data.days_delta,
                reason=adjustment_data.reason,
                actor_user_id=current_user.user_id # type: ignore
            )
    
            return {
                "balance": updated_balance,
                "transaction": transaction
            }
    
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    
        except IntegrityError as e:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Leave balance adjustment conflicts with existing records: {e}"
            )

def adjust_leave_balance_service(start_date: date, end_date: date, db: Session, employee_id: int, leave_type_code: str):
    
    balances_to_update = []
        
    first_year = start_date.year
    last_year = end_date.year
        
    for year in range(first_year, last_year + 1):
        
        period_start = max(
            start_date,
            date(year, 1, 1)
        )
        
        period_end = min(
            end_date,
            date(year, 12, 31)
        )
        
        days_for_year = get_working_days(
            db,
            period_start,
            period_end
        )
        
        if days_for_year == 0:
            continue
        
        # Lock the annual balance row.
        balance = get_leave_balance_for_year(
            db,
            employee_id, # type: ignore
            leave_type_code,
            year,
            for_update=True
        )
        
        if balance is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No leave balance found for {year}"
            )
    
        available_days = (
            balance.entitlement_days - balance.used_days
        )
        
        pending_days = get_pending_leave_days(
            db,
            employee_id, # type: ignore
            leave_type_code,
            period_start,
            period_end
        )
        
        remaining_days = available_days - pending_days
        
        if days_for_year > remaining_days: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Insufficient leave balance for {year}. "
                    f"Available after pending requests: {remaining_days} days. "
                    f"Used: {days_for_year} days."
                )
            )
        
        balances_to_update.append(
            (balance, days_for_year)
        )
        
    return balances_to_update
	

def create_leave_request_service(db: Session, current_user: Users, request_data: LeaveRequestsCreate):
    try:

        employee_id = current_user.employee_id

        # check if employee record exists and active
        employee = get_employee_by_id(db, employee_id) # type: ignore
    
        if employee is None or not employee.is_active: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Employee profile is inactive or unavailable"
            )
    
        # validate leave type and if it is active
        leave_type = get_leave_type_by_code(
            db,
            request_data.leave_type_code
        )
    
        if leave_type is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Leave type not found"
            )
    
        if not leave_type.is_active: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This leave type is inactive"
            )
    
        # calculate requested days
    
        calendar_days = (
            request_data.end_date - request_data.start_date
        ).days + 1
    
        days_requested = get_working_days(
            db,
            request_data.start_date,
            request_data.end_date
        )
    
        if days_requested == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The selected period contains no working days"
            )
    
        # validate notice period
    
        earliest_allowed_date = (
            date.today()
            + timedelta(
                days=leave_type.min_notice_calender_days # type: ignore
            )
        )
    
        if request_data.start_date < earliest_allowed_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Leave request does not meet the minimum notice period. "
                    f"Earliest allowed start date is {earliest_allowed_date}"
                )
            )
    
        # validate maximum consecutive days
    
        if (leave_type.max_consecutive_days is not None and calendar_days > leave_type.max_consecutive_days): # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Requested period exceeds the maximum consecutive calendar days"
            )
    
        # check overlapping requests
    
        overlapping_request = get_overlapping_leave_request(
            db,
            employee_id, # type: ignore
            request_data.start_date,
            request_data.end_date
        )
    
        if overlapping_request:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An existing pending or approved leave request overlaps these dates"
            )
        
        # validate annual leave balances
        if leave_type.is_paid: # type: ignore

            balances_to_update = adjust_leave_balance_service(request_data.start_date, request_data.end_date, db, employee_id, request_data.leave_type_code) # type: ignore
    
        # determine initial request status
    
        if leave_type.requires_approval: # type: ignore
            initial_status = "Pending"
        else:
            initial_status = "Approved"
    
        # create request and process auto-approval
        request = {
            "employee_id": employee_id,
            "leave_type_code": request_data.leave_type_code,
            "start_date": request_data.start_date,
            "end_date": request_data.end_date,
            "days_requested": days_requested,
            "reason": request_data.reason,
            "status": initial_status
        }

        new_request = create_leave_request_record(db, request)
        
    
        # Paid leave with automatic approval:
        # update balances and create transaction records.
        if (not leave_type.requires_approval and leave_type.is_paid): # type: ignore
    
            for balance, days_for_year in balances_to_update:

                balance.used_days += days_for_year
                adjust_leave_balance(db, balance, "ADJUSTMENT", days_for_year, "Auto approved", current_user.user_id, new_request.leave_request_id ) # type: ignore

            create_leave_approval_record(db=db, leave_request_id=new_request.leave_request_id, approver_id=current_user.employee_id, decision="Approved", remarks="Auto Approved") # type: ignore
    
        return new_request

    except IntegrityError as e:
        db.rollback()
    
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Leave request conflicts with existing records: {e}"
        )
    
    except Exception:
        db.rollback()
        raise
    

def get_leave_request_details_service(db: Session, request_id: int, current_user: Users):
    try:

        # check if leave request is existing
        leave_request = get_leave_request_by_id(
            db,
            request_id
        )
        
        if leave_request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Leave request not found"
            )
        
        # Owner can view their own request
        if current_user.employee_id == leave_request.employee_id: # type: ignore
            return leave_request
        
        # Retrieve permissions
        permissions = get_user_permissions(
            db,
            current_user.user_id # type: ignore
        )
        
        permission_codes = {
            permission.permission_code
            for permission in permissions
        }
        
        # HR can view all requests
        if "leave.request.read_all" in permission_codes:
            return leave_request
        
        # Manager can view requests from assigned direct reports
        if "leave.request.read_team" in permission_codes:
        
            employee = get_employee_by_id(
                db,
                leave_request.employee_id # type: ignore
            )
        
            if (
                employee is not None     
                and employee.manager_employee_id == current_user.employee_id 
            ): # type: ignore
                return leave_request
        
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this leave request"
        )
    
    except Exception as e:
        raise e


def get_pending_leave_requests_service(db: Session, current_user: Users, skip: int, limit: int):
    try:

        permissions = get_user_permissions(
                db,
                current_user.user_id # type: ignore
            )
    
        permission_codes = {
            permission.permission_code
            for permission in permissions
        }
    
        # HR can view all pending requests
        if "leave.approval.read_all" in permission_codes:
            all_requests = True
    
        # Manager can view only assigned direct reports
        elif "leave.approval.read_team" in permission_codes:
            all_requests = False
    
            if current_user.employee_id is None:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="User is not linked to an employee profile"
                )
    
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorised to view pending approvals"
            )
    
        return get_pending_leave_requests(
            db,
            approver_employee_id=current_user.employee_id, # type: ignore
            all_requests=all_requests,
            skip=skip,
            limit=limit
        )
    
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Error in getting pending leave requests"
            )

def decide_leave_request_service(
    db: Session,
    current_user,
    request_id: int,
    decision: str,
    remarks: str | None = None
):

    if decision not in ("Approved", "Rejected"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Decision must be Approved or Rejected"
        )
    
    # retrieve leave request

    leave_request = get_leave_request_for_update(
        db,
        request_id
    )

    if leave_request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leave request not found"
        )

    # prevent self-approval

    if current_user.employee_id == leave_request.employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot approve or reject your own leave request"
        )

    # only Pending requests can be decided

    if leave_request.status != "Pending": # type: ignore
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"This leave request has already been "
                f"{leave_request.status.lower()}"
            )
        )

    # validate approver permissions

    permissions = get_user_permissions(
        db,
        current_user.user_id
    )

    permission_codes = {
        permission.permission_code
        for permission in permissions
    }

    # check approval scope

    if "leave.approval.decide_all" in permission_codes:

        # HR-level approver
        pass

    elif "leave.approval.decide_team" in permission_codes:

        if current_user.employee_id is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="User is not linked to an employee profile"
            )

        employee = get_employee_by_id(
            db,
            leave_request.employee_id # type: ignore
        )

        if (
            employee is None
            or employee.manager_employee_id != current_user.employee_id
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not the assigned manager for this employee"
            )

    else:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorised to decide this leave request"
        )

    # retrieve leave type
    leave_type = get_leave_type_by_code(db, leave_request.leave_type_code) # type: ignore

    if leave_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Leave type not found"
        )

    try:

        if decision == "Approved" and leave_type.is_paid: # type: ignore

            updated_balance = adjust_leave_balance_service(leave_request.start_date, leave_request.end_date, db, leave_request.employee_id, leave_request.leave_type_code) # type: ignore

            # updating leave balance
            for balance, days_for_year in updated_balance:

                balance.used_days += days_for_year

                print(f"Days delta: {days_for_year}")

                adjust_leave_balance(db, balance, "LEAVE_USED", days_for_year, "Approved manually", current_user.user_id, leave_request.leave_request_id) # type: ignore

        # UPDATE REQUEST STATUS

        leave_request.status = decision # type: ignore

        # CREATE APPROVAL HISTORY
        return create_leave_approval_record(db, leave_request.leave_request_id, current_user.employee_id, decision, remarks) # type: ignore

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Leave approval conflicts with existing records"
        )

    except Exception:
        db.rollback()
        raise


def update_public_holiday_service(db: Session, holiday_id: int, holiday_data: PublicHolidaysUpdate):
    # Find existing holiday
    holiday = get_public_holiday_by_id(
        db,
        holiday_id
    )
    
    if holiday is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Public holiday not found"
        )
    
    # Get only fields supplied in the request
    update_data = holiday_data.model_dump(
        exclude_unset=True
    )
    
    if not update_data:
        raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields provided for update"
            )
    
    # Required fields cannot be NULL
    required_fields = [
        "holiday_date",
        "holiday_name",
        "country_code",
        "region",
        "is_active"
    ]
    
    for field in required_fields:
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{field} cannot be null"
            )
    
    # Determine the final values after the update
    final_date = update_data.get(
        "holiday_date",
        holiday.holiday_date
    )
    
    final_country = update_data.get(
        "country_code",
        holiday.country_code
    )
    
    final_region = update_data.get(
        "region",
        holiday.region
    )
    
    # Check duplicate date/country/region combination
    duplicate = get_duplicate_public_holiday(
        db,
        final_date,
        final_country,
        final_region,
        exclude_holiday_id=holiday_id
    )
    
    if duplicate:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another public holiday already exists for this date, country and region"
        )
    
    try:
        return update_public_holiday_record(
            db,
            holiday,
            update_data
        )
    
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Public holiday update conflicts with existing records"
        )

def decide_leave_request_from_ai(
    db: Session,
    current_user,
    request_id: int,
    decision: str,
    remarks: str | None = None
):
    decide_leave_request_service(
        db=db,
        current_user=current_user,
        request_id=request_id,
        decision=decision,
        remarks=remarks
    )

    return {
        "success": True,
        "message": f"Leave request #{request_id} has been {decision.lower()}",
        "request_id": request_id,
        "decision": decision,
        "remarks": remarks
    }
    
def get_my_leave_balance_tool(
    db: Session,
    current_user,
    balance_year: int | None = None
):
    employee_id = current_user.employee_id

    if not employee_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No employee profile is linked to this user."
        )

    balances = get_balances_by_employee(
        db=db,
        employee_id=employee_id,
        balance_year=balance_year
    )

    return [
        {
            "leave_type_code": balance.leave_type_code,
            "entitlement_days": balance.entitlement_days,
            "used_days": balance.used_days,
            "available_days": balance.available_days,
            "balance_year": balance.balance_year
        }
        for balance in balances
    ]