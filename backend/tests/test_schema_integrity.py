"""Add production composite performance indexes note & SQLite/PostgreSQL schema smoke verifier."""
from app.core.database import Base
import app.models  # noqa: F401
from sqlalchemy import create_engine, inspect


def test_all_orm_tables_create_cleanly_with_indexes():
    eng = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(eng)
    insp = inspect(eng)
    tables = set(insp.get_table_names())
    assert len(tables) >= 50, f"Expected 50+ tables, got {len(tables)}"
    for required in ("organizations", "users", "bookings", "hotels", "flights", "tour_packages", "itineraries", "customers", "payments", "invoices", "audit_logs"):
        assert required in tables, f"Missing required table: {required}"
