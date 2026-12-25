from pathlib import Path
import shutil

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.repositories.hr_policy_chunks import get_hr_policy_chunk_by_version
from app.repositories.hr_policy_versions import get_hr_policy_version_by_id
from app.services.gemini_service import GeminiService
from app.services.hr_policies_service import extract_policy_text, split_policy_into_chunks, store_policy_chunks


def process_hr_policy_document_service(db: Session, policy_version_id: int, file: UploadFile):

    try:
    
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