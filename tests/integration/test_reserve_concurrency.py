from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

from sqlalchemy import create_engine

from care.domain.clinic_catalog import ResourceCategory, Unit
from care.infrastructure.persistence.clinic_catalog_repository_sql import SqlResourceRepository
from care.infrastructure.persistence.database import build_session_factory
from care.infrastructure.persistence.models import Base, ClinicLocalModel, ClinicModel, ResourceModel


def test_concurrent_reserves_cannot_oversell(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'stock.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    factory = build_session_factory(engine)
    clinic_id, local_id, resource_id = uuid4(), uuid4(), uuid4()

    with factory() as session:
        session.add(ClinicModel(id=str(clinic_id), name="Clinic", brand_color="#000000"))
        session.flush()
        session.add(ClinicLocalModel(
            id=str(local_id),
            clinic_id=str(clinic_id),
            name="Centro",
            telephone="+34910000000",
            url_name="centro",
        ))
        session.flush()
        session.add(ResourceModel(
            id=str(resource_id),
            local_id=str(local_id),
            gtin="03453120000011",
            lot="L-CONCURRENT",
            category=ResourceCategory.CONSUMABLE.value,
            production_date=None,
            due_date=None,
            reception_date="2026-01-02",
            max_units=10,
            units_left=10,
            unit=Unit.PILLS.value,
        ))
        session.commit()

    barrier = Barrier(2)

    def reserve_once():
        barrier.wait()
        with factory() as session:
            return SqlResourceRepository(session).reserve(local_id, resource_id, 8)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: reserve_once(), range(2)))

    assert sorted(results) == [False, True]
    with factory() as session:
        assert session.get(ResourceModel, str(resource_id)).units_left == 2
