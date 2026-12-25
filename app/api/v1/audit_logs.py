from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies.authorization import require_permission
from app.database import get_db
from app.repositories.audit_logs import get_auditlog_records
from app.schema.auth import AuditLogsBase


router = APIRouter(
    prefix="/audit-logs",
    tags=["AuditLogs"]
)

# Get auditlogs
@router.get(
    "/",
    response_model=list[AuditLogsBase]
)
def list_audit_logs(
    current_user=Depends(
        require_permission("auditlog.read")
    ),
    db: Session = Depends(get_db)
):
    return get_auditlog_records(db=db)