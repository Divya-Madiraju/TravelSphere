from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.core.audit import record_audit_event
from app.core.security import hash_password
from app.models import Agency, AuditLog, Base, Branch, Organization, Permission, Role, User


def test_org_auth_audit_models_relationships():
    eng = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(eng)
    with Session(eng) as db:
        org = Organization(name="Horizon Travels", slug="horizon-travels", currency="USD")
        db.add(org)
        db.flush()

        agency = Agency(organization_id=org.id, name="Horizon Main", code="HZN-01", commission_rate=12.5)
        db.add(agency)
        db.flush()

        branch = Branch(
            organization_id=org.id,
            agency_id=agency.id,
            name="HQ Branch",
            code="HQ",
            city="Singapore",
            country="Singapore",
            is_headquarters=True,
        )
        db.add(branch)

        perm = Permission(code="bookings:create", module="bookings", description="Create bookings")
        role = Role(name="agent", display_name="Travel Agent", permissions=[perm])
        user = User(
            organization_id=org.id,
            email="agent@horizon.example",
            full_name="Maya Lin",
            password_hash=hash_password("SecurePass9!"),
            roles=[role],
        )
        db.add_all([perm, role, user])
        db.flush()

        record_audit_event(
            db,
            action="user.created",
            resource_type="user",
            resource_id=user.id,
            actor_user_id=user.id,
            actor_email=user.email,
            organization_id=org.id,
            summary="Created initial travel agent",
        )
        db.commit()

        assert user.role_names == ["agent"]
        assert "bookings:create" in user.permission_codes
        assert len(org.agencies) == 1
        assert len(org.agencies[0].branches) == 1
        assert db.query(AuditLog).count() == 1
