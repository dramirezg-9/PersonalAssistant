"""add classification to emails and create processes table

Revision ID: 0002
Revises: 0001
Create Date: 2026-04-10

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("emails", sa.Column("classification", sa.String(), nullable=True))

    op.create_table(
        "processes",
        sa.Column("id", sa.UUID(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False, unique=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    op.execute(
        "INSERT INTO processes (id, name, enabled) VALUES (gen_random_uuid(), 'email_classification', false)"
    )


def downgrade() -> None:
    op.drop_table("processes")
    op.drop_column("emails", "classification")
