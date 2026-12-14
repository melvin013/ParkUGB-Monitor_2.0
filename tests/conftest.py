import pytest

from datos import db


@pytest.fixture
def bd(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "RUTA", tmp_path / "test.db")
    db.crear_tablas()
    return db

