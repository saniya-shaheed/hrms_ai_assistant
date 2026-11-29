from pathlib import Path
import re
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
    chunks: list[dict]
):
    db_chunks = []

    for chunk in chunks:
        db_chunk = HRPolicyChunks(
            policy_version_id=chunk["policy_version_id"],
            chunk_number=chunk["chunk_number"],
            section_heading=chunk.get("section_heading"),
            chunk_text=chunk["chunk_text"],
            page_number=chunk.get("page_number"),
            source_reference=chunk.get("source_reference"),
        )

        db.add(db_chunk)
        db_chunks.append(db_chunk)

    db.commit()

    for db_chunk in db_chunks:
        db.refresh(db_chunk)

    return db_chunks

