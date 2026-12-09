"""clinic local address

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-09

"""
from alembic import op
import sqlalchemy as sa


revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("clinic_locals", sa.Column("address", sa.String(length=200), nullable=True))


def downgrade() -> None:
    op.drop_column("clinic_locals", "address")
