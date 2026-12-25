import re

from fastapi import HTTPException
from app.repositories.hr_policies import search_hr_policy
from app.repositories.hr_policy_chunks import get_hr_policy_chunk_by_version
from app.repositories.hr_policy_versions import update_hr_policy_version_status
from app.database import Session

from app.models.hr_policy_chunks import HRPolicyChunks
from pypdf import PdfReader

def extract_policy_text(file_path: str):
    reader = PdfReader(file_path)

    extracted_pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""

        if page_text.strip():
            extracted_pages.append({
                "page_number": page_number,
                "text": page_text
            })

    return extracted_pages

def split_policy_into_chunks(
    pages: list[dict],
    policy_version_id: int
):
    chunks = []
    chunk_number = 1

    for page in pages:
        page_text = page["text"].strip()

        if not page_text:
            continue

        sections = re.split(
            r'\n(?=\d+\.\s+)',
            page_text
        )

        for section in sections:
            section = section.strip()

            if not section:
                continue

            lines = section.split("\n", 1)

            if len(lines) == 2:
                heading = lines[0].strip()
                content = lines[1].strip()
            else:
                heading = "General"
                content = section

            if not content:
                continue

            chunks.append({
                "policy_version_id": policy_version_id,
                "chunk_number": chunk_number,
                "section_heading": heading,
                "chunk_text": content,
                "page_number": page["page_number"],
                "source_reference": None
            })

            chunk_number += 1

    return chunks


def store_policy_chunks(
    db: Session,
    chunks: list[dict],
    gemini_service
):
    db_chunks = []

    for chunk in chunks:

        embedding = gemini_service.generate_embedding(
            chunk["chunk_text"]
        )

        db_chunk = HRPolicyChunks(
            policy_version_id=chunk["policy_version_id"],
            chunk_number=chunk["chunk_number"],
            section_heading=chunk.get("section_heading"),
            chunk_text=chunk["chunk_text"],
            page_number=chunk.get("page_number"),
            source_reference=chunk.get("source_reference"),
            embedding_model=gemini_service.embedding_model,
            embedding_dimension=len(embedding),
            embedding=embedding
        )

        db.add(db_chunk)
        db_chunks.append(db_chunk)

    db.commit()

    for db_chunk in db_chunks:
        db.refresh(db_chunk)

    return db_chunks

def search_hr_policy_tool(
    query: str,
    current_user,
    db: Session,
    embedding_function,
    policy_category: str | None = None
):
    if not query or not query.strip():
        return {
            "success": False,
            "error": "Search query cannot be empty."
        }

    query_embedding = embedding_function(query.strip())

    results = search_hr_policy(
        db=db,
        query_embedding=query_embedding,
        policy_category=policy_category,
        top_k=5
    )

    return {
        "success": True,
        "query": query,
        "results": results
    }

def change_policy_version_status(
    db: Session,
    policy_version_id: int,
    status: str,
    approved_by_user_id: int
):
    allowed_statuses = ["draft", "published", "expired"]

    if status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid status. Allowed values are draft, published and expired."
        )

    if status == "published":

        chunks = get_hr_policy_chunk_by_version(db, policy_version_id)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="Cannot publish this policy. PDF processing has not been completed."
            )

        if any(chunk.embedding is None for chunk in chunks):
            raise HTTPException(
                status_code=400,
                detail="Cannot publish this policy. Some chunks are missing embeddings."
            )
    
    policy_version = update_hr_policy_version_status(
        db=db,
        policy_version_id=policy_version_id,
        status=status,
        approved_by_user_id=approved_by_user_id
    )

    if not policy_version:
        raise HTTPException(
            status_code=404,
            detail="Policy version not found."
        )

    return policy_version

