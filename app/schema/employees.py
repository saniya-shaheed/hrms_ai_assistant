from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class EmployeesBase(BaseModel):
    employee_code: str
    employee_name: str
    email: str
    department_id: int | None = None
    job_title: str | None = None
    hire_date: date | None = None
    is_active: bool = True
    manager_employee_id: int | None = None


class EmployeesCreate(EmployeesBase):
    pass


class EmployeesUpdate(BaseModel):
    employee_code: str | None = None
    employee_name: str | None = None
    email: str | None = None
    department_id: int | None = None
    job_title: str | None = None
    hire_date: date | None = None
    is_active: bool | None = None
    manager_employee_id: int | None = None


class EmployeesOut(EmployeesBase):
    model_config = ConfigDict(from_attributes=True)

    employee_id: int
    created_at: datetime
    updated_at: datetime

class EmployeeSignupCreate(BaseModel):
    employee_code: str
    employee_name: str
    email: str
    department_id: int | None = None
    job_title: str | None = None
    hire_date: date | None = None
    manager_employee_id: int | None = None
    # is_active: bool = True
    password: str = Field(min_length=8)
    role: str