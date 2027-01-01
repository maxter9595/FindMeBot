"""Integration tests against a real PostgreSQL (skipped when unavailable)."""
import pytest
from sqlalchemy import create_engine, text

from app.config import build_database_url
from infra.db.session import session_scope

pytestmark = pytest.mark.integration


def _postgres_available() -> bool:
    try:
        engine = create_engine(build_database_url(), connect_args={"connect_timeout": 2})
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


_AVAILABLE = _postgres_available()


@pytest.mark.skipif(not _AVAILABLE, reason="PostgreSQL not available")
def test_session_scope_rollback_does_not_persist():
    from infra.db.models import Genders

    with pytest.raises(RuntimeError):
        with session_scope() as session:
            session.add(Genders(id=999999, gender="rollback-test"))
            raise RuntimeError("boom")

    with session_scope() as session:
        row = session.query(Genders).filter_by(id=999999).first()

    assert row is None
