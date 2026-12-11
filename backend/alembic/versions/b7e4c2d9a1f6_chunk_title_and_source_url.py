"""document_chunk: page title and official source URL (source chips link to the page)

Revision ID: b7e4c2d9a1f6
Revises: 9c1f2ab3d4e5
Create Date: 2026-12-11

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "b7e4c2d9a1f6"
down_revision: Union[str, None] = "9c1f2ab3d4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("document_chunk", sa.Column("title", sa.String(length=500), nullable=True))
    op.add_column("document_chunk", sa.Column("source_url", sa.String(length=1000), nullable=True))


def downgrade() -> None:
    op.drop_column("document_chunk", "source_url")
    op.drop_column("document_chunk", "title")
