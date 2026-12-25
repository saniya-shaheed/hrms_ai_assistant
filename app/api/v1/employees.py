from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.repositories.users import get_user_permissions
from app.database import get_db
from app.repositories.employees import get_all_employees, get_employee_by_id
from app.core.dependencies.authorization import get_current_user
from app.schema.employees import EmployeesCreate, EmployeesOut, EmployeesUpdate
from app.core.dependencies.authorization import require_permission
from app.services.employee_service import create_employee_service, update_employee_service


router = APIRouter(
    prefix="/employees",
    tags=["Employees"]
)

# --------------------------------------------------
# 1. Create a new employee
# POST /employees
# --------------------------------------------------

@router.post(
    "/",
    response_model=EmployeesOut,
    status_code=status.HTTP_201_CREATED
)
def create_employee(
    employee_data: EmployeesCreate,
    current_user=Depends(
        require_permission("employee.create") # Accessible by HR and Admin only
    ),
    db: Session = Depends(get_db)
):
    return create_employee_service(db, employee_data)

# --------------------------------------------------
# 2. Get all employees
# GET /employees
# --------------------------------------------------
@router.get("/", response_model=list[EmployeesOut])
def list_employees(
    current_user=Depends(require_permission(
        {"employee.read", "employee.read_team"} # Accessible by HR, Admin and for manager their direct reports
        )),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):
    permissions = get_user_permissions(
        db,
        current_user.user_id
    )

    permission_codes = {
        permission.permission_code
        for permission in permissions
    }

    # # HR and Administrator: View all employees
    if "employee.read" in permission_codes:
        return get_all_employees(
            db,
            skip=skip,
            limit=limit
        )

    # Manager: View assigned direct reports
    if "employee.read_team" in permission_codes:

        return get_all_employees(
            db,
            skip=skip,
            limit=limit,
            manager_employee_id=current_user.employee_id
        )

# --------------------------------------------------
# 3. Get my profile
# GET /employees/me
# --------------------------------------------------
@router.get("/me", response_model=EmployeesOut)
def get_my_profile(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    employee = get_employee_by_id(
        db,
        current_user.employee_id
    )

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee profile not found"
        )

    return employee

# --------------------------------------------------
# 4. Get an employee's profile by employee_id
# GET /employees/{employee_id}
# --------------------------------------------------
@router.get("/{employee_id}", response_model=EmployeesOut)
def get_employee_details(
    employee_id: int,
    current_user= Depends(get_current_user),
    db: Session = Depends(get_db)
):
    employee = get_employee_by_id(db, employee_id)

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Employee not found"
        )

    # Allow employees to view their own profile
    if current_user.employee_id == employee.employee_id:
        return employee

    # Retrieve current user's permissions
    permissions = get_user_permissions(
        db,
        current_user.user_id
    )

    permission_codes = {
        permission.permission_code
        for permission in permissions
    }

    # HR and Administrator can view all employee profiles
    if "employee.read" in permission_codes:
        return employee

    # Managers can view their assigned employees
    if (
        "employee.read_team" in permission_codes
        and employee.manager_employee_id == current_user.employee_id
    ):
        return employee

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to view this employee"
    )


# --------------------------------------------------
# 5. Update an employee's profile
# PATCH /employees/{employee_id}
# --------------------------------------------------
@router.patch(
    "/{employee_id}",
    response_model=EmployeesOut
)
def update_employee(
    employee_id: int,
    employee_data: EmployeesUpdate,
    current_user=Depends(
        require_permission("employee.update")
    ),
    db: Session = Depends(get_db)
):
    updated_employee = update_employee_service(
        db,
        employee_id,
        employee_data
    )

    return updated_employee

