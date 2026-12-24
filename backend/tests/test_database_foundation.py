from sqlalchemy import create_engine, text
from sqlalchemy.orm import Mapped, Session, mapped_column
from app.core.database import Base, _build_engine
from app.models.mixins import (
    SandboxDataMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class _DummyRecord(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, SandboxDataMixin, Base):
    __tablename__ = "_test_dummy_records"
    label: Mapped[str] = mapped_column(default="sample")


def test_sqlite_engine_enforces_foreign_keys():
    eng = _build_engine("sqlite:///:memory:")
    with eng.connect() as conn:
        fk = conn.execute(text("PRAGMA foreign_keys")).scalar()
        assert fk == 1


def test_mixins_generate_uuid_timestamps_and_soft_delete():
    eng = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(eng, tables=[_DummyRecord.__table__])
    with Session(eng) as session:
        rec = _DummyRecord(label="hotel-sandbox", is_sandbox=True)
        session.add(rec)
        session.commit()
        session.refresh(rec)
        assert len(rec.id) == 36
        assert rec.created_at is not None
        assert rec.updated_at is not None
        assert rec.is_deleted is False
        assert rec.is_sandbox is True
        rec.soft_delete()
        session.commit()
        assert rec.is_deleted is True
        assert rec.deleted_at is not None
