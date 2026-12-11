from sqlalchemy.orm import Session

from app.models.user_roles import UserRoles

from app.models import Employees, Users, Roles, UserRoles
from app.core.security import hash_password


def get_user_role_assignment(
    db: Session,
    user_id: int,
    role_id: int
):
    return (
        db.query(UserRoles)
        .filter(
            UserRoles.user_id == user_id,
            UserRoles.role_id == role_id
        )
        .first()
    )


def create_user_role_assignment(
    db: Session,
    user_id: int,
    role_id: int
):
    assignment = UserRoles(
        user_id=user_id,
        role_id=role_id
    )

    try:
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
        return assignment

    except Exception:
        db.rollback()
        raise


# def create_employee_user_with_role(
#     db: Session,
#     employee_data: dict,
#     password: str,
#     role_name: str
# ):
#     try:
#         # 1. Create employee
#         employee = Employees(**employee_data)

#         db.add(employee)
#         db.flush()

#         # 2. Create user account
#         user = Users(
#             employee_id=employee.employee_id,
#             password_hash=hash_password(password),
#             is_active=True
#         )

#         db.add(user)
#         db.flush()

#         # 3. Find existing role
#         role = (
#             db.query(Roles)
#             .filter(Roles.role_name == role_name)
#             .first()
#         )

#         if not role:
#             raise ValueError(
#                 f"Role '{role_name}' not found"
#             )

#         # 4. Assign role to user
#         user_role = UserRoles(
#             user_id=user.user_id,
#             role_id=role.role_id
#         )

#         db.add(user_role)

#         # 5. Commit everything together
#         db.commit()

#         # Refresh the objects
#         db.refresh(employee)
#         db.refresh(user)

#         return employee, user, role

#     except Exception:
#         db.rollback()
#         raise