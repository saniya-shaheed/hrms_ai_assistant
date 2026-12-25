from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.repositories.departments import get_all_departments
from app.schema.departments import DepartmentCreate, DepartmentOut, DepartmentUpdate
from app.core.dependencies.authorization import get_current_user, require_permission
from app.services.department_service import create_department_service, update_department_service
from app.repositories.departments import (
    get_all_departments,
    get_department_by_id,
    get_department_by_name,
    get_department_by_code,
    create_department_record,
    update_department_record
)

router = APIRouter(
    prefix="/departments",
    tags=["Departments"]
)

# --------------------------------------------------
# 1. Create a new department
# # POST /departments
# --------------------------------------------------
@router.post(
    "/",
    response_model=DepartmentOut,
    status_code=status.HTTP_201_CREATED
)
def create_department(
    department_data: DepartmentCreate,
    current_user=Depends(
        require_permission("department.create") # Accessible by HR and Admin only
    ),
    db: Session = Depends(get_db)
):
    department = create_department_service(
        department_data,
        db
    )
    return department

# --------------------------------------------------
# 2. Get all departments
# GET /departments
# --------------------------------------------------
@router.get(
    "/",
    response_model=list[DepartmentOut]
)
def list_departments(
    current_user=Depends(
        get_current_user
    ),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):
    departments = get_all_departments(
        db,
        skip=skip,
        limit=limit
    )

    return departments

# --------------------------------------------------
# 3. Get department by ID
# GET /departments/{department_id}
# --------------------------------------------------
@router.get(
    "/{department_id}",
    response_model=DepartmentOut
)
def get_department(
    department_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    department = get_department_by_id(
        db,
        department_id
    )

    if department is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found"
        )

    return department

# --------------------------------------------------
# 4. Update department
# PATCH /departments/{department_id}
# --------------------------------------------------
@router.patch(
    "/{department_id}",
    response_model=DepartmentOut
)
def update_department(
    department_id: int,
    department_data: DepartmentUpdate,
    current_user=Depends(
        require_permission("department.update")
    ),
    db: Session = Depends(get_db)
):
    updated_department = update_department_service(
        department_id,
        department_data,
        db
    )

    return updated_department
