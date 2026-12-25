
from database.connection import SessionLocal
from database.orm.user import User
from database.orm.organization_membership import OrganizationMembership
from backend.organization.authorization import (
    get_active_membership,
    get_target_membership,
    can_add_member,
    can_remove_member,
    can_update_role,
)
def add_organization_member(
    actor_user_id: int,
    organization_id: int,
    target_user_id: int,
    target_role: str,
) -> dict:
    if target_role not in {"ADMIN", "MEMBER"}:
        return {"status": "invalid_role"}

    with SessionLocal.begin() as session:
        if session.get(User, target_user_id) is None:
            return {"status": "user_not_found"}

        actor = get_active_membership(
            session, actor_user_id, organization_id
        )
        if not can_add_member(actor, target_role):
            return {"status": "forbidden"}

        target = get_target_membership(
            session, target_user_id, organization_id
        )

        if target is not None:
            if target.is_active:
                return {"status": "already_member"}

            # Never reactivate or alter an OWNER through this operation.
            if target.role == "OWNER":
                return {"status": "forbidden"}

            # Only an OWNER can manage a previously assigned ADMIN.
            if target.role == "ADMIN" and actor.role != "OWNER":
                return {"status": "forbidden"}

            target.role = target_role
            target.is_active = True
            session.flush()

            return {
                "status": "reactivated",
                "membership_id": target.id,
            }

        membership = OrganizationMembership(
            user_id=target_user_id,
            organization_id=organization_id,
            role=target_role,
            is_active=True,
        )
        session.add(membership)
        session.flush()

        return {
            "status": "created",
            "membership_id": membership.id,
        }


def remove_organization_member(
    actor_user_id: int,
    organization_id: int,
    target_user_id: int,
) -> dict:
    with SessionLocal.begin() as session:
        actor = get_active_membership(
            session, actor_user_id, organization_id
        )
        target = get_target_membership(
            session, target_user_id, organization_id
        )

        if target is None or not target.is_active:
            return {"status": "membership_not_found"}

        if not can_remove_member(actor, target):
            return {"status": "forbidden"}

        target.is_active = False
        session.flush()

        return {
            "status": "removed",
            "membership_id": target.id,
        }


def update_organization_member_role(
    actor_user_id: int,
    organization_id: int,
    target_user_id: int,
    new_role: str,
) -> dict:
    if new_role not in {"ADMIN", "MEMBER"}:
        return {"status": "invalid_role"}

    with SessionLocal.begin() as session:
        actor = get_active_membership(
            session, actor_user_id, organization_id
        )
        target = get_target_membership(
            session, target_user_id, organization_id
        )

        if target is None or not target.is_active:
            return {"status": "membership_not_found"}

        if not can_update_role(actor, target, new_role):
            return {"status": "forbidden"}

        target.role = new_role
        session.flush()

        return {
            "status": "updated",
            "membership_id": target.id,
        }
