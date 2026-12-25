from sqlalchemy import select
from database.connection import SessionLocal
from database.orm.organization import Organization
from database.orm.organization_membership import OrganizationMembership
def create_organization(name: str,user_id:int):
    name = name.strip()

    if not name:
        raise ValueError("Organization name cannot be empty")

    with SessionLocal.begin() as session:
        existing = session.scalar(
            select(Organization).where(Organization.name == name)
        )

        if existing:
            return {
                "status": "existing",
                "organization_id": existing.id,
                "name": existing.name,
            }

        organization = Organization(name=name)
        session.add(organization)
        session.flush()
        session.add(
            OrganizationMembership(
                user_id=user_id,
                organization_id=organization.id,
                role="OWNER",
            )
        )
        return {
            "status": "created",
            "organization_id": organization.id,
            "name": organization.name,
        }