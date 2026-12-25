from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.dependencies.authorization import require_permission
from app.database import get_db
from app.repositories.permissions import get_all_permissions
from app.schema.permissions import PermissionsOut

router = APIRouter(
    prefix="/permissions",
    tags=["Permissions"]
)

# --------------------------------------------------
# 1. GET ALL PERMISSIONS
# GET /permissions
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[PermissionsOut]
)
def list_permissions(
    current_user=Depends(require_permission("permissions.read")), # Accessible for Admin only
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):
    return get_all_permissions(
        db,
        skip=skip,
        limit=limit
    )

