from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.repositories.departments import get_department_by_id
from app.repositories.employees import create_employee_record, get_employee_by_code, get_employee_by_email, get_employee_by_id, update_employee_record
from app.schema.employees import EmployeesCreate, EmployeesUpdate

def create_employee_service(db: Session, employee_data: EmployeesCreate):
    # Check duplicate employee code
    existing_code = get_employee_by_code(
        db,
        employee_data.employee_code
    )
    
    if existing_code:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee code already exists"
        )
    
    # Check duplicate email
    existing_email = get_employee_by_email(
        db,
        employee_data.email
    )
    
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee email already exists"
        )
    
    # Validate department
    if employee_data.department_id is not None:
        department = get_department_by_id(db, employee_data.department_id)
    
        if department is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Department not found"
            )
    
    # Validate reporting manager
    if employee_data.manager_employee_id is not None:
        manager = get_employee_by_id(
            db,
            employee_data.manager_employee_id            
        )
    
        if manager is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reporting manager not found"
            )
    try:
        return create_employee_record(db, employee_data.model_dump())
    except IntegrityError as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Employee record conflicts with existing data: {str(e)} "
        )

def update_employee_service(
        db: Session,
        employee_id: int,
        employee_data: EmployeesUpdate
    ):
    # Find employee
    employee = get_employee_by_id(db, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    # Get only fields supplied in the request
    update_data = employee_data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update"
        )

    # Required database fields cannot be set to NULL
    required_fields = [
        "employee_code",
        "employee_name",
        "email"
    ]

    for field in required_fields:
        if field in update_data and update_data[field] is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{field} cannot be null"
            )

    # Check employee code uniqueness
    if update_data.get("employee_code") is not None:
        existing_code = get_employee_by_code(
            db,
            update_data["employee_code"]
        )

        if (
            existing_code is not None # type: ignore
            and existing_code.employee_id != employee_id
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Employee code already exists"
            )

    # Check email uniqueness
    if update_data.get("email") is not None:
        existing_email = get_employee_by_email(
            db,
            update_data["email"]
        )

        if (
            existing_email is not None # type: ignore
            and existing_email.employee_id != employee_id
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Employee email already exists"
            )

    # Validate department
    if update_data.get("department_id") is not None:
        department = get_department_by_id(
            db,
            update_data["department_id"]
        )

        if department is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Department not found"
            )

    # Validate reporting manager
    if "manager_employee_id" in update_data:
        manager_id = update_data["manager_employee_id"]

        if manager_id == employee_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="An employee cannot be their own manager"
            )

        if manager_id is not None:
            manager = get_employee_by_id(db, manager_id)

            if manager is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reporting manager not found"
                )

    try:
        updated_employee = update_employee_record(
            db,
            employee,
            update_data
        )

        return updated_employee
    except IntegrityError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Employee record conflicts with existing data: {str(e)} "
        )

def get_my_employee_details(db: Session, current_user):

    employee_id = current_user.employee_id

    if not employee_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No employee profile is linked to this user."
        )

    employee = get_employee_by_id(db, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee details not found."
        )

    return {
        "employee_code": employee.employee_code,
        "employee_name": employee.employee_name,
        "email": employee.email,
        "department_id": employee.department_id,
        "job_title": employee.job_title,
        "hire_date": (
            employee.hire_date.isoformat()
            if employee.hire_date else None # type: ignore
        )
    }

