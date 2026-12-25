from fastapi import (
    APIRouter,
    Depends,
    Query,
    status
)

from sqlalchemy.orm import Session
from app.database import get_db
from app.core.dependencies.authorization import get_current_user
from app.core.dependencies.authorization import require_permission
from app.repositories.hr_document_types import (
    get_active_document_types
)
from app.repositories.hr_document_requests import (
    get_employee_document_requests
)

from app.schema.hr_document_types import (
    HRDocumentTypesOut
)

from app.schema.hr_document_requests import (
    HRDocumentRequestCreate,
    HRDocumentRequestUpdate,
    HRDocumentRequestOut
)
from app.services.hr_document_service import create_document_request_service, get_document_request_details_service, update_document_request_service


document_types_router = APIRouter(
    prefix="/documents/types",
    tags=["HR Document Types"]
)

document_requests_router = APIRouter(
    prefix="/document-requests",
    tags=["HR Document Requests"]
)


# --------------------------------------------------
# 1. GET DOCUMENT TYPES
# GET /documents/types
# --------------------------------------------------

@document_types_router.get(
    "",
    response_model=list[HRDocumentTypesOut]
)
def list_document_types(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):
    return get_active_document_types(
        db,
        skip=skip,
        limit=limit
    )


# --------------------------------------------------
# 2. CREATE DOCUMENT REQUEST
# POST /document-requests
# --------------------------------------------------

@document_requests_router.post(
    "",
    response_model=HRDocumentRequestOut,
    status_code=status.HTTP_201_CREATED
)
def create_document_request(
    request_data: HRDocumentRequestCreate,
    current_user=Depends(
        require_permission("document.request") # Employee can create request
    ),
    db: Session = Depends(get_db)
):
    return create_document_request_service(
            db=db,
            current_user=current_user,
            document_type_code=request_data.document_type_code,
            purpose=request_data.purpose
        )

# --------------------------------------------------
# 3. GET OWN DOCUMENT REQUESTS
# GET /document-requests/me
# --------------------------------------------------

@document_requests_router.get(
    "/me",
    response_model=list[HRDocumentRequestOut]
)
def get_my_document_requests(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
    status: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100)
):

    return get_employee_document_requests(
        db,
        current_user.employee_id,
        status=status,
        skip=skip,
        limit=limit
    )


# --------------------------------------------------
# 4. GET DOCUMENT REQUEST BY ID
# GET /document-requests/{request_id}
# --------------------------------------------------

@document_requests_router.get(
    "/{request_id}",
    response_model=HRDocumentRequestOut
)
def get_document_request_details(
    document_request_id: int,
    current_user=Depends(get_current_user), 
    db: Session = Depends(get_db)
):
    details = get_document_request_details_service(
        document_request_id,
        current_user,
        db
    )
    return details


# --------------------------------------------------
# 5. PROCESS DOCUMENT REQUEST
# PATCH /document-requests/{request_id}
# --------------------------------------------------

@document_requests_router.patch(
    "/{request_id}",
    response_model=HRDocumentRequestOut
)
def process_document_request(
    request_id: int,
    update_data: HRDocumentRequestUpdate,
    current_user=Depends(
        require_permission("document.process")
    ),
    db: Session = Depends(get_db)
):
    return update_document_request_service(db, request_id, current_user, update_data)