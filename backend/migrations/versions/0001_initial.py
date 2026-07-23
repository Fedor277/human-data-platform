"""Initial schema.

Revision ID: 0001
Revises:
Create Date: 2026-07-22
"""
from alembic import op
from app.db.base import Base
from app import models  # noqa: F401

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())
    op.execute("""
        ALTER TABLE documents
        ADD COLUMN IF NOT EXISTS search_vector tsvector
        GENERATED ALWAYS AS (
            to_tsvector('english', coalesce(extracted_text, '') || ' ' || coalesce(metadata::text, ''))
        ) STORED
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_documents_search_vector ON documents USING GIN (search_vector)")


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
