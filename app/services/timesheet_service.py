from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.users import Users
from app.repositories.employees import get_employee_by_id
from app.repositories.timesheet_approvals import create_timesheet_approval_record
from app.repositories.timesheet_entries import create_timesheet_entry_record, get_hours_for_work_date, get_total_entry_hours
from app.repositories.timesheets import create_timesheet_record, get_overlapping_timesheet, get_timesheet_by_id, update_timesheet_record
from app.repositories.users import get_user_permissions
from app.schema.timesheet_approvals import TimesheetDecisionRequest
from app.schema.timesheet_entries import TimesheetEntryCreate
from app.schema.timesheets import TimesheetCreate


def create_timesheet_service(db: Session, current_user: Users, timesheet_data: TimesheetCreate):
        
    employee_id = current_user.employee_id

    # Check employee
    employee = get_employee_by_id(
        db,
        employee_id # type: ignore
    )

    if employee is None or not employee.is_active: # type: ignore
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employee profile is inactive or unavailable"
        )

    # Prevent overlapping timesheets for the same employee.
    existing_timesheet = get_overlapping_timesheet(
        db,
        employee_id, # type: ignore
        timesheet_data.period_start,
        timesheet_data.period_end
    )

    if existing_timesheet:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An overlapping timesheet already exists for this period"
        )

    timesheet_record = {
        "employee_id": employee_id,
        "period_start": timesheet_data.period_start,
        "period_end": timesheet_data.period_end,
        "status": "draft",
        "total_hours": 0,
        "employee_comments": timesheet_data.employee_comments
    }

    try:
        return create_timesheet_record(
            db,
            timesheet_record
        )

    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Timesheet conflicts with existing records: {e}"
        )

def get_timesheet_details_service(db: Session, timesheet_id: int, current_user: Users):

    try:
    
        timesheet = get_timesheet_by_id(
            db,
            timesheet_id
        )
    
        if timesheet is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Timesheet not found"
            )
    
        # Owner can view their own timesheet.
        if current_user.employee_id == timesheet.employee_id: # type: ignore
            return timesheet
    
        permissions = get_user_permissions(
            db,
            current_user.user_id # type: ignore
        )
    
        permission_codes = {
            permission.permission_code
            for permission in permissions
        }
    
        # HR can view all timesheets.
        if "timesheet.read_all" in permission_codes: 
            return timesheet
    
        # Manager can view direct reports' timesheets.
        if "timesheet.read_team" in permission_codes:
    
            employee = get_employee_by_id(
                db,
                timesheet.employee_id # type: ignore
            )
    
            if (
                employee is not None
                and employee.manager_employee_id == current_user.employee_id
            ): # type: ignore
                return timesheet
    
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to view this timesheet"
        )

    except Exception as e:
        raise e

def add_timesheet_entry_service(db: Session, timesheet_id: int, current_user: Users, entry_data: TimesheetEntryCreate):

    try:
        
        timesheet = get_timesheet_by_id(
            db,
            timesheet_id,
            for_update=True
        )
    
        if timesheet is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Timesheet not found"
            )
    
        # Verify ownership.
        if timesheet.employee_id != current_user.employee_id: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only add entries to your own timesheet"
            )
    
        # Entries can only be added while the sheet is a draft.
        if timesheet.status != "draft": # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Entries can only be added to a draft timesheet"
            )
    
        # Work date must fall within the timesheet period.
        if not (
            timesheet.period_start
            <= entry_data.work_date 
            <= timesheet.period_end
        ): # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Work date must fall within the timesheet period"
            )
    
        # Check daily total.
        existing_daily_hours = get_hours_for_work_date(
            db,
            timesheet_id,
            entry_data.work_date
        )
    
        if existing_daily_hours + entry_data.hours_worked > 24:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Total work hours for a day cannot exceed 24"
            )
    
        # Check weekly total.
        current_total_hours = get_total_entry_hours(
            db,
            timesheet_id
        )
    
        if current_total_hours + entry_data.hours_worked > 168:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Total weekly hours cannot exceed 168"
            )
    
        return create_timesheet_entry_record(
            db,
            timesheet,
            entry_data.model_dump()
        )
    
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Timesheet entry conflicts with existing records"
        )

def submit_timesheet_service(db: Session, timesheet_id: int, current_user: Users):

    try:
        timesheet = get_timesheet_by_id(
            db,
            timesheet_id,
            for_update=True
        )
    
        if timesheet is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Timesheet not found"
            )
    
        # Verify ownership.
        if timesheet.employee_id != current_user.employee_id: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only submit your own timesheet"
            )
    
        # Only draft timesheets can be submitted.
        if timesheet.status != "draft": # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only draft timesheets can be submitted"
            )
    
        # Recalculate from the actual entries.
        total_hours = get_total_entry_hours(
            db,
            timesheet_id
        )
    
        if total_hours <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot submit a timesheet without work entries"
            )
    
        return update_timesheet_record(db, timesheet, total_hours, "submitted", func.now() ) # type: ignore
    
    except Exception as e:          
        raise e

def decide_timesheet_service(db: Session, timesheet_id: int, current_user: Users, decision_data: TimesheetDecisionRequest):
    try:
        timesheet = get_timesheet_by_id(
            db,
            timesheet_id,
            for_update=True
        )
    
        if timesheet is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Timesheet not found"
            )
    
        # A timesheet cannot be approved by its owner.
        if timesheet.employee_id == current_user.employee_id: # type: ignore
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot approve your own timesheet"
            )
    
        # Only submitted timesheets can be decided.
        if timesheet.status != "submitted": # type: ignore
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only submitted timesheets can be approved or rejected"
            )
    
        # Check the actual reporting relationship.
        employee = get_employee_by_id(
            db,
            timesheet.employee_id # type:ignore
        )
    
        if (
            employee is None
            or employee.manager_employee_id != current_user.employee_id
        ): # type: ignore
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not the assigned manager for this employee"
            )
    
        return create_timesheet_approval_record(
            db,
            timesheet,
            current_user.employee_id, # type: ignore
            decision_data.decision, # type: ignore
            decision_data.comments
        )
    
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Timesheet decision conflicts with existing records"
        )