from typing import Sequence, Union

from alembic import op


revision: str = "e9ace4059d85"
down_revision: Union[str, Sequence[str], None] = "77934e0c2f1c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE hr_policy_chunks
        ALTER COLUMN embedding
        TYPE vector(3072)
        USING array_to_json(embedding)::text::vector
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE hr_policy_chunks
        ALTER COLUMN embedding
        TYPE double precision[]
        USING string_to_array(
            trim(both '[]' from embedding::text),
            ','
        )::double precision[]
    """)