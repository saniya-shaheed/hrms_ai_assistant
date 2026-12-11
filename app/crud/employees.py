from sqlalchemy.orm import Session

from app.models.employees import Employees


def get_employee_by_id(db: Session, employee_id: int):
    return (
        db.query(Employees)
        .filter(Employees.employee_id == employee_id)
        .first()
    )

def get_all_employees(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    manager_employee_id: int | None = None
):
    query = db.query(Employees)

    if manager_employee_id is not None:
        query = query.filter(
            Employees.manager_employee_id == manager_employee_id
        )

    return (
        query
        .order_by(Employees.employee_id)
        .offset(skip)
        .limit(limit)
        .all()
    )

def get_employee_by_email(db: Session, email: str):
    return (
        db.query(Employees)
        .filter(Employees.email == email)
        .first()
    )


def get_employee_by_code(db: Session, employee_code: str):
    return (
        db.query(Employees)
        .filter(Employees.employee_code == employee_code)
        .first()
    )


# def create_employee_record(db: Session, employee_data: dict):
#     employee = Employees(**employee_data)

#     try:
#         db.add(employee)
#         db.commit()
#         db.refresh(employee)
#         return employee

#     except Exception:
#         db.rollback()
#         raise

def create_employee_user_with_role(
    db: Session,
    employee_data: dict,
    password: str,
    role_name: str
):
    try:
        # 1. Create employee
        employee = Employees(**employee_data)

        db.add(employee)
        db.flush()

        # 2. Create user account
        user = Users(
            employee_id=employee.employee_id,
            password_hash=hash_password(password),
            is_active=True
        )

        db.add(user)
        db.flush()

        # 3. Find existing role
        role = (
            db.query(Roles)
            .filter(Roles.role_name == role_name)
            .first()
        )

        if not role:
            raise ValueError(
                f"Role '{role_name}' not found"
            )

        # 4. Assign role to user
        user_role = UserRoles(
            user_id=user.user_id,
            role_id=role.role_id
        )

        db.add(user_role)

        # 5. Commit everything together
        db.commit()

        # Refresh the objects
        db.refresh(employee)
        db.refresh(user)

        return employee, user, role

    except Exception:
        db.rollback()
        raise


def update_employee_record(
    db: Session,
    employee: Employees,
    update_data: dict
):
    try:
        for key, value in update_data.items():
            setattr(employee, key, value)

        db.commit()
        db.refresh(employee)
        return employee

    except Exception:
        db.rollback()
        raise