from sqlalchemy.orm import Session

from app.models.audit_logs import AuditLogs


def is_token_revoked(
    db: Session,
    jti: str
):
    return (
        db.query(AuditLogs)
        .filter(
            AuditLogs.action == "TOKEN_REVOKED",
            AuditLogs.entity_type == "JWT",
            AuditLogs.entity_id == jti
        )
        .first()
        is not None
    )


def revoke_token(
    db: Session,
    actor_user_id: int,
    jti: str,
    token_type: str,
    reason: str = "LOGOUT"
):
    # Avoid duplicate revocation entries
    if is_token_revoked(db, jti):
        return

    audit_log = AuditLogs(
        actor_user_id=actor_user_id,
        action="TOKEN_REVOKED",
        entity_type="JWT",
        entity_id=jti,
        details={
            "token_type": token_type,
            "reason": reason
        }
    )

    db.add(audit_log)
    db.flush()

    return audit_log

def get_auditlog_records(db: Session):
    return (
            db.query(AuditLogs)
            .order_by(AuditLogs.audit_log_id)
            .all()
        )
