"""room capabilities

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-10

"""
import sqlalchemy as sa
from alembic import op


revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "room_capabilities",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("local_id", sa.String(length=36), nullable=False),
        sa.Column("room_id", sa.String(length=36), nullable=False),
        sa.Column("procedure_type_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["local_id"], ["clinic_locals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["procedure_type_id"], ["procedure_types.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["room_id"], ["rooms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_id", "procedure_type_id", name="uq_room_capabilities_room_procedure"),
    )


def downgrade() -> None:
    op.drop_table("room_capabilities")
