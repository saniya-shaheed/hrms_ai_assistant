from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies.authorization import require_permission
from app.repositories.users import (
    get_user_by_id,
    get_all_users,
)


from app.schema.auth import PasswordOperationResponse, ResetPasswordRequest
from app.schema.users import (
    UserCreate,
    UserUpdate,
    UserStatusUpdate,
    UserOut
)
from app.services.auth_service import admin_reset_password
from app.services.user_service import create_user_service, update_user_service, update_user_status_service

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)



# --------------------------------------------------
# 1. CREATE USER
# POST /users
# --------------------------------------------------

@router.post(
    "/",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED
)
def create_user(
    user_data: UserCreate,
    current_user=Depends(
        require_permission("user.create")
    ),
    db: Session = Depends(get_db)
):

    return create_user_service(db=db, user_data=user_data)


# --------------------------------------------------
# 2. GET ALL USERS
# GET /users
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[UserOut]
)
def list_users(
    current_user=Depends(
        require_permission("user.read")
    ),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):

    return get_all_users(
        db,
        skip=skip,
        limit=limit
    )


# --------------------------------------------------
# 3. GET USER BY ID
# GET /users/{user_id}
# --------------------------------------------------

@router.get(
    "/{user_id}",
    response_model=UserOut
)
def get_user(
    user_id: int,
    current_user=Depends(
        require_permission("user.read")
    ),
    db: Session = Depends(get_db)
):

    user = get_user_by_id(db, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    return user


# --------------------------------------------------
# 4. UPDATE USER
# PATCH /users/{user_id}
# --------------------------------------------------

@router.patch(
    "/{user_id}",
    response_model=UserOut
)
def update_user(
    user_id: int,
    user_data: UserUpdate,
    current_user=Depends(
        require_permission("user.update")
    ),
    db: Session = Depends(get_db)
):

    return update_user_service(db=db, user_id=user_id, user_data=user_data)


# --------------------------------------------------
# 5. UPDATE USER STATUS
# PATCH /users/{user_id}/status
# --------------------------------------------------

@router.patch(
    "/{user_id}/status",
    response_model=UserOut
)
def update_user_status(
    user_id: int,
    status_data: UserStatusUpdate,
    current_user=Depends(
        require_permission("user.update.status")
    ),
    db: Session = Depends(get_db)
):

    return update_user_status_service(db=db, user_id=user_id, status_data=status_data, current_user=current_user)

# --------------------------------------------------
# 6. RESET USER PASSWORD
# POST /users/{user_id}/reset-password
# --------------------------------------------------

@router.post(
    "/{user_id}/reset-password",
    response_model=PasswordOperationResponse
)
def reset_password(
    user_id: int,
    data: ResetPasswordRequest,
    db: Session = Depends(get_db),
    current_user = Depends(require_permission("user.reset.password"))
):
    return admin_reset_password(
        db=db,
        user_id=user_id,
        new_password=data.new_password
    )