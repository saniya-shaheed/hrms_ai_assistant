from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.crud.employees import get_employee_by_id
from app.crud.hr_document_requests import create_document_request_with_history, get_employee_document_requests, get_document_request_by_id , update_document_request_with_history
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

    if "document.request" not in permission_codes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to submit a document request."
        )

    print("got permission for doc request")
    return True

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

def get_my_document_requests_tool(
    db: Session,
    current_user,
    status: str | None = None,
    page: int = 1,
    limit: int = 10
):
    try:
        if page is None:
            page = 1

        if limit is None:
            limit = 10

        if page < 1:
            return {
                "success": False,
                "message": "Page number must be 1 or greater."
            }

        if limit < 1 or limit > 100:
            return {
                "success": False,
                "message": "Limit must be between 1 and 100."
            }

        skip = (page - 1) * limit

        requests = get_employee_document_requests(
            db=db,
            employee_id=current_user.employee_id,
            status=status,
            skip=skip,
            limit=limit
        )

        return {
            "success": True,
            "page": page,
            "limit": limit,
            "count": len(requests),
            "requests": [
                {
                    "request_id": request.document_request_id,
                    "document_type_code": request.document_type_code,
                    "purpose": request.purpose,
                    "status": request.status,
                    "requested_at": (
                        request.requested_at.isoformat()
                        if request.requested_at
                        else None
                    ),
                    "processed_at": (
                        request.processed_at.isoformat()
                        if request.processed_at
                        else None
                    )
                }
                for request in requests
            ]
        }

    except Exception as e:
        import traceback
        traceback.print_exc()

        return {
            "success": False,
            "message": f"Unable to retrieve document requests: {str(e)}"
        }


def get_document_request_details_service(
    document_request_id: int,
    current_user,
    db: Session
):
    request = get_document_request_by_id(
        db=db,
        document_request_id=document_request_id
    )

    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document request not found"
        )

    # Employee can view their own request.
    if current_user.employee_id == request.employee_id:
        return request

    # HR users with document.process permission
    # can view authorized requests.
    permissions = get_user_permissions(
        db,
        current_user.user_id
    )

    permission_codes = {
        permission.permission_code
        for permission in permissions
    }

    if "document.process" in permission_codes:
        return request

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to view this document request"
    )

def get_document_request_status_tool(
    db: Session,
    current_user,
    document_request_id: int
):
    try:
        request = get_document_request_details_service(
            document_request_id=document_request_id,
            current_user=current_user,
            db=db
        )

        return {
            "success": True,
            "request_id": request.document_request_id,
            "document_type": request.document_type_code,
            "status": request.status,
            "purpose": request.purpose,
            "requested_at": (
                request.requested_at.isoformat()
                if request.requested_at
                else None
            ),
            "processed_at": (
                request.processed_at.isoformat()
                if request.processed_at
                else None
            ),
            "remarks": request.remarks,
            "document_reference": request.document_reference
        }

    except HTTPException as e:
        return {
            "success": False,
            "status_code": e.status_code,
            "message": e.detail
        }

    except Exception as e:
        print(
            f"GET DOCUMENT REQUEST STATUS ERROR: {repr(e)}"
        )

        return {
            "success": False,
            "message": "Unable to retrieve the document request."
        }

def check_document_process_permission(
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

    print("User permissions:", permission_codes)

    if "document.process" not in permission_codes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to process document requests."
        )

    print("got permission for document processing")
    return True

def process_document_request_from_ai(
    db: Session,
    current_user,
    request_id: int,
    new_status: str,
    remarks: str | None = None,
    document_reference: str | None = None
):
    # --------------------------------------------------
    # 1. Check permission
    # --------------------------------------------------
    print("========== PROCESS DOCUMENT REQUEST ==========")
    print("current_user.user_id:", current_user.user_id)
    print("current_user.employee_id:", current_user.employee_id)
    print("request_id:", request_id)
    print("new_status:", new_status)
    print("remarks:", remarks)
    print("document_reference:", document_reference)
    
    check_document_process_permission(
        db=db,
        current_user=current_user
    )

    # --------------------------------------------------
    # 2. Get document request
    # --------------------------------------------------
    request = get_document_request_by_id(
        db,
        request_id
    )

    print("Document request found:", request is not None)

    if request:
        print("Current request status:", request.status)
        print("Employee ID:", request.employee_id)
        print("Document type:", request.document_type_code)

    if request is None:
        return {
            "success": False,
            "message": "Document request not found."
        }

    # --------------------------------------------------
    # 3. Check processor employee profile
    # --------------------------------------------------
    if current_user.employee_id is None:
        return {
            "success": False,
            "message": "Processing user is not linked to an employee."
        }

    processor = get_employee_by_id(
        db,
        current_user.employee_id
    )

    if processor is None or not processor.is_active:
        return {
            "success": False,
            "message": (
                "HR processor employee profile is inactive or unavailable."
            )
        }

    # --------------------------------------------------
    # 4. Validate status transition
    # --------------------------------------------------
    allowed_transitions = {
        "Pending": {
            "Processing",
            "Rejected"
        },
        "Processing": {
            "Processing",
            "Completed",
            "Rejected"
        },
        "Completed": set(),
        "Rejected": set()
    }

    allowed_statuses = allowed_transitions.get(
        request.status,
        set()
    )

    if new_status not in allowed_statuses:
        return {
            "success": False,
            "message": (
                f"Cannot change document request status "
                f"from {request.status} to {new_status}."
            )
        }
    print("Requested new status:", new_status)
    print("Allowed statuses:", allowed_statuses)
    # --------------------------------------------------
    # 5. Prepare update data
    # --------------------------------------------------
    update_data = {
        "status": new_status
    }

    if remarks is not None:
        update_data["remarks"] = remarks

    if document_reference is not None:
        update_data["document_reference"] = document_reference

    # --------------------------------------------------
    # 6. Update request + history
    # --------------------------------------------------
    try:
        updated_request = update_document_request_with_history(
            db=db,
            request=request,
            update_data=update_data,
            actor_user_id=current_user.user_id,
            actor_employee_id=current_user.employee_id
        )

        return {
            "success": True,
            "message": "Document request processed successfully.",
            "request_id": updated_request.document_request_id,
            "document_type_code": updated_request.document_type_code,
            "status": updated_request.status,
            "remarks": updated_request.remarks,
            "document_reference": updated_request.document_reference,
            "processed_at": (
                updated_request.processed_at.isoformat()
                if updated_request.processed_at
                else None
            )
        }

    except IntegrityError:
        return {
            "success": False,
            "message": (
                "Document request processing conflicts "
                "with existing records."
            )
        }

    except Exception as e:
        db.rollback()

        import traceback
        traceback.print_exc()

        return {
            "success": False,
            "message": f"Unable to process the document request: {str(e)}"
        }  
