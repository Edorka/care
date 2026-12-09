import os
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def run_alembic(database_path: Path, *arguments: str) -> None:
    environment = {
        **os.environ,
        "DATABASE_URL": f"sqlite:///{database_path}",
        "PYTHONPATH": str(ROOT / "backend"),
        "CARE_JWT_SECRET": "test-only-signing-key-with-at-least-32-bytes",
    }
    result = subprocess.run(
        [str(ROOT / ".venv" / "bin" / "alembic"), *arguments],
        cwd=ROOT,
        env=environment,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_migration_backfills_slugs_with_collisions_and_fallback(tmp_path):
    database_path = tmp_path / "care.sqlite3"
    run_alembic(database_path, "upgrade", "0004")

    with sqlite3.connect(database_path) as connection:
        connection.execute("INSERT INTO clinics (id, name, brand_color) VALUES ('c1', 'Sonrisas', '#0f8b8d'), ('c2', 'Otra', '#111111')")
        connection.execute(
            "INSERT INTO clinic_locals (id, clinic_id, name, telephone) VALUES "
            "('l1', 'c1', 'Clínica Niños del Sur', '910000000'), "
            "('l2', 'c1', 'Clínica Niños del Sur', '910000001'), "
            "('l3', 'c1', '!!!', '910000002'), "
            "('l4', 'c2', 'Clínica Niños del Sur', '910000003')"
        )
        connection.commit()

    run_alembic(database_path, "upgrade", "head")

    with sqlite3.connect(database_path) as connection:
        slugs = dict(connection.execute("SELECT id, url_name FROM clinic_locals").fetchall())
        assert slugs == {
            "l1": "clinica-ninos-del-sur",
            "l2": "clinica-ninos-del-sur-2",
            "l3": "local",
            "l4": "clinica-ninos-del-sur",
        }
        columns = [row[1] for row in connection.execute("PRAGMA table_info(clinic_locals)")]
        assert "url_name" in columns
        unique_indexes = [row[1] for row in connection.execute("PRAGMA index_list(clinic_locals)") if row[2] == 1]
        assert len(unique_indexes) >= 1

    run_alembic(database_path, "downgrade", "0004")

    with sqlite3.connect(database_path) as connection:
        columns = [row[1] for row in connection.execute("PRAGMA table_info(clinic_locals)")]
        assert "url_name" not in columns
