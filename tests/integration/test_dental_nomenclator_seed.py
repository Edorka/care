from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from care.infrastructure.persistence.clinic_catalog_repository_sql import SqlProcedureTypeRepository
from care.infrastructure.persistence.models import ClinicLocalModel, ClinicModel, ProcedureTypeModel
from care.infrastructure.seed.dental_nomenclator import DEFAULT_DURATION_MINUTES, catalog, seed
from tests.conftest import memory_session_factory


def add_local(session_factory, url_name: str) -> str:
    local_id = str(uuid4())
    clinic_id = str(uuid4())
    with session_factory() as session:
        session.add(ClinicModel(id=clinic_id, name="Clínica", brand_color="#0F8B8D"))
        session.add(
            ClinicLocalModel(
                id=local_id,
                clinic_id=clinic_id,
                name="Centro",
                telephone="+34910000000",
                url_name=url_name,
            )
        )
        session.commit()
    return local_id


def codes(session_factory, local_id: str) -> list[str]:
    with session_factory() as session:
        return list(session.scalars(select(ProcedureTypeModel.code).where(ProcedureTypeModel.local_id == local_id)).all())


def ids_by_code(session_factory, local_id: str) -> dict[str, str]:
    with session_factory() as session:
        return dict(session.execute(select(ProcedureTypeModel.code, ProcedureTypeModel.id).where(ProcedureTypeModel.local_id == local_id)).all())


@pytest.fixture
def session_factory():
    return memory_session_factory()


def test_seed_creates_every_catalog_entry(session_factory):
    local_id = add_local(session_factory, "centro")

    result = seed(session_factory, "centro")

    assert result.total == len(catalog()) == 301
    assert result.created == 301
    assert result.updated == 0
    assert len(codes(session_factory, local_id)) == 301
    with session_factory() as session:
        procedures = SqlProcedureTypeRepository(session).list_for_local(local_id)
    assert all(procedure.duration_minutes == DEFAULT_DURATION_MINUTES for procedure in procedures)
    assert all(
        procedure.required_specialties == []
        and procedure.required_resource_categories == []
        and procedure.required_equipment == []
        for procedure in procedures
    )


def test_seed_is_idempotent_and_preserves_ids(session_factory):
    local_id = add_local(session_factory, "centro")
    seed(session_factory, "centro")
    before = ids_by_code(session_factory, local_id)

    result = seed(session_factory, "centro")

    assert result.created == 0
    assert result.updated == 0
    assert ids_by_code(session_factory, local_id) == before


def test_seed_does_not_overwrite_operator_adjustments(session_factory):
    local_id = add_local(session_factory, "centro")
    seed(session_factory, "centro")
    with session_factory() as session:
        procedures = SqlProcedureTypeRepository(session)
        known = procedures.list_for_local(local_id)[0]
        known.change_duration(90)
        known.change_requirements(["dentist"], ["instrument"], ["fresa"])
        procedures.save(known)

    seed(session_factory, "centro")

    with session_factory() as session:
        preserved = SqlProcedureTypeRepository(session).list_for_local(local_id)[0]
    assert preserved.duration_minutes == 90
    assert [value.value for value in preserved.required_specialties] == ["dentist"]
    assert [value.value for value in preserved.required_resource_categories] == ["instrument"]
    assert preserved.required_equipment == ["fresa"]


def test_seed_updates_changed_names(session_factory):
    local_id = add_local(session_factory, "centro")
    seed(session_factory, "centro")
    with session_factory() as session:
        procedures = SqlProcedureTypeRepository(session)
        known = procedures.list_for_local(local_id)[0]
        known.rename("Nombre anterior")
        procedures.save(known)

    result = seed(session_factory, "centro")

    assert result.created == 0
    assert result.updated == 1
    with session_factory() as session:
        restored = SqlProcedureTypeRepository(session).list_for_local(local_id)[0]
    assert restored.name == catalog()[0]["name"]


def test_seed_is_scoped_per_local(session_factory):
    first = add_local(session_factory, "centro")
    second = add_local(session_factory, "norte")

    seed(session_factory, "centro")
    seed(session_factory, "norte")

    assert codes(session_factory, first) == codes(session_factory, second)
    assert set(ids_by_code(session_factory, first).values()).isdisjoint(ids_by_code(session_factory, second).values())


def test_seed_rejects_unknown_local(session_factory):
    with pytest.raises(SystemExit, match="no local found"):
        seed(session_factory, "inexistente")

    with session_factory() as session:
        assert session.scalar(select(ProcedureTypeModel.id)) is None


def test_seed_rejects_ambiguous_url_name(session_factory):
    add_local(session_factory, "centro")
    add_local(session_factory, "centro")

    with pytest.raises(SystemExit, match="matches 2 locals"):
        seed(session_factory, "centro")

    with session_factory() as session:
        assert session.scalar(select(ProcedureTypeModel.id)) is None


def test_seed_accepts_exact_local_id(session_factory):
    first = add_local(session_factory, "centro")
    second = add_local(session_factory, "centro")

    result = seed(session_factory, local_id=UUID(second))

    assert result.created == len(catalog())
    assert len(codes(session_factory, first)) == 0
    assert len(codes(session_factory, second)) == len(catalog())
