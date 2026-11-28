from pathlib import Path
import re

from app.models.hr_policy_chunks import HRPolicyChunks


def extract_policy_text(file_path: str):
    """
    Read and extract text from a policy text file.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Policy file not found: {file_path}"
        )

    text = path.read_text(encoding="utf-8")

    # Remove unnecessary blank spaces
    text = re.sub(r'\n{3,}', '\n\n', text)

    return text.strip()

def split_policy_into_chunks(
    text: str,
    policy_version_id: int
):
    """
    Split policy text into meaningful sections.
    """

    chunks = []

    # Split content based on numbered section headings
    sections = re.split(
        r'\n(?=\d+\.\s+)',
        text
    )

    chunk_number = 1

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
            "page_number": None,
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