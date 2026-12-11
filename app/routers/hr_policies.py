from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.authorization import require_permission
from app.crud.hr_policies import create_hr_policy, get_hr_policy_by_id
from app.schema.hr_policies import HRPoliciesCreate, HRPoliciesOut
from app.schema.hr_policy_versions import HRPolicyVersionStatusUpdate, HRPolicyVersionsOut, HRPolicyVersionsCreate
from app.crud.hr_policy_versions import create_hr_policy_version
from app.crud.hr_policy_chunks import get_hr_policy_chunk_by_version
from fastapi import UploadFile, File
from pathlib import Path
import shutil

from app.services.gemini_service import GeminiService
from app.services.hr_policies_service import (
    change_policy_version_status,
    extract_policy_text,
    split_policy_into_chunks,
    store_policy_chunks
)

from app.crud.hr_policy_versions import get_hr_policy_version_by_id


hr_policies_router = APIRouter(
    prefix="/hr-policies",
    tags=["HR Policies"]
)


@hr_policies_router.post(
    "",
    response_model=HRPoliciesOut,
    status_code=status.HTTP_201_CREATED
)
def create_hr_policy_endpoint(
    policy_data: HRPoliciesCreate,
    current_user=Depends(
        require_permission("policy.create")
    ),
    db: Session = Depends(get_db)
):
    policy_data.owner_user_id = current_user.user_id

    return create_hr_policy(
        db=db,
        policy_data=policy_data
    )

@hr_policies_router.post(
    "/{policy_id}/versions",
    response_model=HRPolicyVersionsOut,
    status_code=status.HTTP_201_CREATED
)
def create_hr_policy_version_endpoint(
    policy_id: int,
    version_data: HRPolicyVersionsCreate,
    current_user=Depends(
        require_permission("policy.create")
    ),
    db: Session = Depends(get_db)
):
    policy = get_hr_policy_by_id(db, policy_id)

    if not policy:
        raise HTTPException(
            status_code=404,
            detail="HR policy not found"
        )

    return create_hr_policy_version(
        db=db,
        policy_id=policy_id,
        version_data=version_data, # type: ignore
        current_user=current_user
    )

@hr_policies_router.post(
    "/versions/{policy_version_id}/process",
    status_code=status.HTTP_200_OK
)
def process_hr_policy_document(
    policy_version_id: int,
    file: UploadFile = File(...),
    current_user=Depends(
        require_permission("policy.process")
    ),
    db: Session = Depends(get_db)
):
    version = get_hr_policy_version_by_id(
        db=db,
        policy_version_id=policy_version_id
    )

    if not version:
        raise HTTPException(
            status_code=404,
            detail="Policy version not found"
        )

    if str(version.status) != "draft":
        raise HTTPException(
            status_code=400,
            detail="Only draft policy versions can be processed"
        )

    existing_chunks = get_hr_policy_chunk_by_version(
        db=db,
        policy_version_id=policy_version_id
    )
    
    if existing_chunks:
        raise HTTPException(
            status_code=400,
            detail="This policy version has already been processed."
        )

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    

    upload_dir = Path("uploads/hr_policies")
    upload_dir.mkdir(parents=True, exist_ok=True)

    file_path = upload_dir / f"policy_version_{policy_version_id}.pdf"

    try:
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        pages = extract_policy_text(str(file_path))

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No readable text found in the PDF"
            )

        chunks = split_policy_into_chunks(
            pages=pages,
            policy_version_id=policy_version_id
        )

        gemini_service = GeminiService()

        stored_chunks = store_policy_chunks(
            db=db,
            chunks=chunks,
            gemini_service = gemini_service
        )

        version.source_file_name = file.filename # type: ignore
        db.commit()

        return {
            "message": "Policy document processed successfully",
            "policy_version_id": policy_version_id,
            "file_name": file.filename,
            "total_pages": len(pages),
            "total_chunks": len(stored_chunks)
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Policy processing failed: {str(e)}"
        )

    finally:
        file.file.close()

@hr_policies_router.patch(
    "/versions/{policy_version_id}/status"
)
def change_policy_version_status_endpoint(
    policy_version_id: int,
    status_data: HRPolicyVersionStatusUpdate,
    current_user=Depends(require_permission("policy.process")),
    db: Session = Depends(get_db)
):
    return change_policy_version_status(
        db=db,
        policy_version_id=policy_version_id,
        status=status_data.status
    )
