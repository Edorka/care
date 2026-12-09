"""clinic local url name

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-09

"""
import re
import unicodedata

import sqlalchemy as sa
from alembic import op


revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

MAX_URL_NAME_LENGTH = 120
NON_SLUG_CHARACTERS = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value.strip()).encode("ascii", "ignore").decode("ascii")
    slug = NON_SLUG_CHARACTERS.sub("-", folded.lower()).strip("-") or "local"
    if len(slug) > MAX_URL_NAME_LENGTH:
        boundary = slug.rfind("-", 0, MAX_URL_NAME_LENGTH + 1)
        slug = slug[:boundary if boundary > 0 else MAX_URL_NAME_LENGTH].strip("-")
    return slug


def upgrade() -> None:
    op.add_column("clinic_locals", sa.Column("url_name", sa.String(length=120), nullable=True))
    connection = op.get_bind()
    rows = connection.execute(sa.text("SELECT id, clinic_id, name FROM clinic_locals ORDER BY name, id")).all()
    taken: dict[str, set[str]] = {}
    for row in rows:
        clinic_id = row.clinic_id
        base = slugify(row.name)
        candidate = base
        suffix = 2
        used = taken.setdefault(clinic_id, set())
        while candidate in used:
            candidate = f"{base}-{suffix}"
            suffix += 1
        used.add(candidate)
        connection.execute(
            sa.text("UPDATE clinic_locals SET url_name = :url_name WHERE id = :id"),
            {"url_name": candidate, "id": row.id},
        )
    with op.batch_alter_table("clinic_locals") as batch:
        batch.alter_column("url_name", nullable=False, existing_type=sa.String(length=120))
        batch.create_unique_constraint("uq_clinic_locals_url_name", ["clinic_id", "url_name"])


def downgrade() -> None:
    with op.batch_alter_table("clinic_locals") as batch:
        batch.drop_constraint("uq_clinic_locals_url_name", type_="unique")
        batch.drop_column("url_name")
