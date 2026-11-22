from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crud.employees import get_employee_by_id
from app.crud.hr_document_requests import create_document_request_with_history
from app.crud.hr_document_types import get_document_type_by_code
from app.crud.users import get_user_permissions
from app.schema.hr_document_requests import HRDocumentRequestCreate


def check_document_request_permission(
    db: Session,
    current_user
):
    permissions = get_user_permissions(
        db,
        current_user.user_id
    )

    permission_codes = {
        permission.permission_code
        for permission in permissions
    }
    print("got permission for doc request")

    if "document.request" in permission_codes:
        pass
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to submit a document request."
    )

def create_document_request(
    db: Session,
    current_user,
    document_type_code: str,
    purpose: str | None = None
):
    employee_id = current_user.employee_id
    employee = get_employee_by_id(
            db,
            employee_id
        )
    
    if employee is None or not employee.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Employee profile is inactive or unavailable"
        )
    
    # Find the requested document type.
    document_type = get_document_type_by_code(
            db,
            document_type_code
        )
    
    if document_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document type not found"
        )
    
    if not document_type.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This document type is inactive"
        )
    
    # Determine initial status.
    if document_type.requires_hr_approval:
        initial_status = "Pending"
        history_comments = "Document request submitted; HR approval required."
    else:
        initial_status = "Processing"
        history_comments = (
                "Document request submitted; HR approval is not required. "
                "Awaiting document fulfilment."
            )

    request_record = {
        "employee_id": employee_id,
        "document_type_code": document_type_code,
        "purpose": purpose,
        "status": initial_status
    }
    
    try:
        print(f"new request record created with {document_type_code} by {employee_id}")
        return create_document_request_with_history(
            db,
            request_record,
            current_user.user_id,
            history_comments
        )
    
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Document request conflicts with existing records"
        )

def create_document_request_from_ai(
    db: Session,
    current_user,
    document_type_code: str,
    purpose: str | None = None
):
    check_document_request_permission(
        db=db,
        current_user=current_user
    )

    new_request = create_document_request(
        db=db,
        current_user=current_user,
        document_type_code=document_type_code,
        purpose=purpose
    )

    return {
        "success": True,
        "message": "Document request created successfully.",
        "document_request_id": new_request.document_request_id,
        "document_type_code": new_request.document_type_code,
        "purpose": new_request.purpose,
        "status": new_request.status,
        "submitted_at": (
            new_request.requested_at.isoformat()
            if new_request.requested_at
            else None
        )
    }