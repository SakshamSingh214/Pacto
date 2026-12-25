
import uuid

import pytest
from sqlalchemy import select

from database.connection import SessionLocal
from database.orm.user import User
from database.orm.organization import Organization
from database.orm.organization_membership import OrganizationMembership

from backend.organization.membership import (
    add_organization_member,
    remove_organization_member,
    update_organization_member_role,
)


@pytest.fixture
def membership_setup():
    suffix = uuid.uuid4().hex[:12]

    with SessionLocal.begin() as session:
        owner = User(email=f"owner_{suffix}@test.com")
        admin = User(email=f"admin_{suffix}@test.com")
        member = User(email=f"member_{suffix}@test.com")
        organization = Organization(name=f"Test Org {suffix}")
        new_member = User(email=f"new_member_{suffix}@test.com")
        admin2 = User(email=f"admin2_{suffix}@test.com")
        session.add_all([owner, admin, member,new_member,organization,admin2])
        session.flush()

        session.add_all([
            OrganizationMembership(
                user_id=owner.id,
                organization_id=organization.id,
                role="OWNER",
            ),
            OrganizationMembership(
                user_id=admin.id,
                organization_id=organization.id,
                role="ADMIN",
            ),
            OrganizationMembership(
                user_id=member.id,
                organization_id=organization.id,
                role="MEMBER",
            ),
            OrganizationMembership(
                user_id=admin2.id,
                organization_id=organization.id,
                role="ADMIN",
            ),
        ])

        session.flush()

        ids = {
            "owner": owner.id,
            "admin": admin.id,
            "member": member.id,
            "organization": organization.id,
            "new_member":new_member.id,
            "admin2":admin2.id
        }

    yield ids

    with SessionLocal.begin() as session:
        session.execute(
            select(OrganizationMembership)
            .where(
                OrganizationMembership.organization_id
                == ids["organization"]
            )
        )
        organization = session.get(Organization, ids["organization"])
        if organization is not None:
            session.delete(organization)

        for user_id in ids.values():
            if user_id != ids["organization"]:
                user = session.get(User, user_id)
                if user is not None:
                    session.delete(user)
def test_owner_can_add_member(membership_setup):
    result = add_organization_member(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["member"],
        target_role="MEMBER",
    )

    assert result["status"] == "already_member"
def test_owner_can_add_new_member(membership_setup):
    result = add_organization_member(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["new_member"],
        target_role="MEMBER",
    )

    assert result["status"] == "created"
    assert "membership_id" in result
def test_admin_cannot_add_admin(membership_setup):
    result = add_organization_member(
        actor_user_id=membership_setup["admin"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["new_member"],
        target_role="ADMIN",
    )

    assert result["status"] == "forbidden"
def test_admin_can_add_member(membership_setup):
    result = add_organization_member(
        actor_user_id=membership_setup["admin"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["new_member"],
        target_role="MEMBER",
    )

    assert result["status"] == "created"
def test_admin_can_remove_member(membership_setup):
    result = remove_organization_member(
        actor_user_id=membership_setup["admin"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["member"],
    )

    assert result["status"] == "removed"
def test_admin_cannot_remove_admin(membership_setup):
    result = remove_organization_member(
        actor_user_id=membership_setup["admin"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["admin2"],
    )

    assert result["status"] == "forbidden"
def test_owner_can_reactivate_member(membership_setup):
    removed = remove_organization_member(
        actor_user_id=membership_setup["admin"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["member"],
    )
    assert removed["status"] == "removed"

    result = add_organization_member(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["member"],
        target_role="MEMBER",
    )

    assert result["status"] == "reactivated"
def test_admin_cannot_reactivate_admin(membership_setup):
    removed = remove_organization_member(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["admin2"],
    )
    assert removed["status"] == "removed"

    result = add_organization_member(
        actor_user_id=membership_setup["admin"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["admin2"],
        target_role="MEMBER",
    )

    assert result["status"] == "forbidden"
def test_owner_can_promote_member(membership_setup):
    result = update_organization_member_role(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["member"],
        new_role="ADMIN",
    )

    assert result["status"] == "updated"
def test_admin_cannot_update_member_role(membership_setup):
    result = update_organization_member_role(
        actor_user_id=membership_setup["admin"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["member"],
        new_role="ADMIN",
    )

    assert result["status"] == "forbidden"
def test_owner_can_demote_admin(membership_setup):
    result = update_organization_member_role(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["admin2"],
        new_role="MEMBER",
    )

    assert result["status"] == "updated"
def test_owner_cannot_update_own_role(membership_setup):
    result = update_organization_member_role(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["owner"],
        new_role="MEMBER",
    )

    assert result["status"] == "forbidden"
def test_invalid_role_rejected(membership_setup):
    result = update_organization_member_role(
        actor_user_id=membership_setup["owner"],
        organization_id=membership_setup["organization"],
        target_user_id=membership_setup["member"],
        new_role="SUPERADMIN",
    )

    assert result["status"] == "invalid_role"