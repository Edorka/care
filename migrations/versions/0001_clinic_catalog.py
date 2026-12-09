"""clinic catalog

Revision ID: 0001
Revises:
Create Date: 2026-12-09

"""
from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "clinics",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("brand_color", sa.String(length=7), nullable=False),
    )
    op.create_table(
        "clinic_locals",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("clinic_id", sa.String(length=36), sa.ForeignKey("clinics.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("telephone", sa.String(length=40), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("clinic_locals")
    op.drop_table("clinics")
