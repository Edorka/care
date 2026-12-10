import argparse
import json
from pathlib import Path
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from care.domain.clinic_catalog import ProcedureType
from care.infrastructure.persistence.clinic_catalog_repository_sql import SqlProcedureTypeRepository
from care.infrastructure.persistence.database import build_engine, build_session_factory, database_url_from_env
from care.infrastructure.persistence.models import ClinicLocalModel

DEFAULT_DURATION_MINUTES = 30
CATALOG_PATH = Path(__file__).with_name("nomenclator.json")


class SeedResult(NamedTuple):
    created: int
    updated: int
    total: int


def catalog() -> list[dict[str, str]]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def local_id_for(session_factory: sessionmaker, url_name: str) -> UUID:
    with session_factory() as session:
        matches = session.scalars(select(ClinicLocalModel.id).where(ClinicLocalModel.url_name == url_name)).all()
    if not matches:
        raise SystemExit(f"no local found with url_name {url_name!r}")
    if len(matches) > 1:
        raise SystemExit(f"url_name {url_name!r} matches {len(matches)} locals; pass --local-id to disambiguate")
    return UUID(matches[0])


def seed(session_factory: sessionmaker, url_name: str | None = None, local_id: UUID | None = None) -> SeedResult:
    if local_id is None:
        if url_name is None:
            raise SystemExit("pass a url_name or --local-id")
        local_id = local_id_for(session_factory, url_name)
    entries = catalog()
    with session_factory() as session:
        procedures = SqlProcedureTypeRepository(session)
        existing = {procedure.code: procedure for procedure in procedures.list_for_local(local_id)}
        created = 0
        updated = 0
        for entry in entries:
            known = existing.get(entry["code"])
            if known is None:
                procedures.add(ProcedureType.register(local_id, entry["code"], entry["name"], DEFAULT_DURATION_MINUTES))
                created += 1
                continue
            if known.name == entry["name"]:
                continue
            known.rename(entry["name"])
            procedures.save(known)
            updated += 1
    return SeedResult(created=created, updated=updated, total=len(entries))


def main() -> None:
    parser = argparse.ArgumentParser(description="Load the dental nomenclator into a local")
    parser.add_argument("url_name", nargs="?", help="url_name of the target local")
    parser.add_argument("--local-id", type=UUID, help="exact local UUID, use when url_name is ambiguous")
    args = parser.parse_args()
    if args.url_name is None and args.local_id is None:
        parser.error("pass a url_name or --local-id")
    session_factory = build_session_factory(build_engine(database_url_from_env()))
    result = seed(session_factory, args.url_name, args.local_id)
    print(f"created={result.created} updated={result.updated} total={result.total}")


if __name__ == "__main__":
    main()
