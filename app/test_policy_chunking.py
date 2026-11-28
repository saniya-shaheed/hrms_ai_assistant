# from app.services.hr_policies_service import (
#     extract_policy_text,
#     split_policy_into_chunks
# )

from app.schema.hr_policies import HRPoliciesCreate
from app.crud.hr_policies import create_hr_policy
from app.schema.hr_policy_versions import HRPolicyVersionsCreate
from app.crud.hr_policy_versions import create_hr_policy_version

from sqlalchemy.orm import Session

from app.database import SessionLocal


# file_path = "app/sample_hr_policy.txt"

# policy_text = extract_policy_text(file_path)

# print("\n========== EXTRACTED POLICY TEXT ==========")
# print(policy_text)


# chunks = split_policy_into_chunks(
#     text=policy_text,
#     policy_version_id=1
# )

# print("\n========== GENERATED CHUNKS ==========")

# for chunk in chunks:
#     print("\n----------------------------")
#     print(f"Chunk Number: {chunk['chunk_number']}")
#     print(f"Heading: {chunk['section_heading']}")
#     print(f"Content: {chunk['chunk_text']}")

db : Session = SessionLocal()

try:

    policy_data = HRPoliciesCreate(
        policy_code="LEAVE_POLICY",
        policy_title="Employee Leave Policy",
        policy_category="Leave",
        description="Test policy used for HR policy document processing and RAG testing.",
        status="active"
    )

    policy = create_hr_policy(db, policy_data)

    print("Policy ID:", policy.policy_id)

    version_data = HRPolicyVersionsCreate(
        policy_id=policy.policy_id,
        version_number=1,
        version_label="Version 1",
        status="draft",
        source_file_name="sample_hr_policy.txt",
        source_reference="Test policy document",
        change_summary="Initial version",
        created_by_user_id=2
    )

    policy_version = create_hr_policy_version(
        db,
        version_data
    )

    print("Policy Version ID:", policy_version.policy_version_id)

finally:
    db.close()

