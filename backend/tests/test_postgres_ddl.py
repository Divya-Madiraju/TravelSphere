"""Verify PostgreSQL dialect DDL compiles cleanly for all 50+ SQLAlchemy ORM models."""
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable
from app.core.database import Base
import app.models  # noqa: F401


def test_postgresql_ddl_compiles_for_all_tables():
    dialect = postgresql.dialect()
    compiled = []
    for table in Base.metadata.sorted_tables:
        ddl = str(CreateTable(table).compile(dialect=dialect))
        assert "CREATE TABLE" in ddl
        compiled.append(table.name)
    assert len(compiled) >= 50
