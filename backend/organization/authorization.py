from sqlalchemy import select
from sqlalchemy.orm import Session

from database.orm.organization_membership import OrganizationMembership

MEMBERSHIP_PERMISSIONS = {
    "view_members": {"OWNER", "ADMIN"},
    "add_member": {"OWNER", "ADMIN"},
    "remove_member": {"OWNER", "ADMIN"},
    "add_admin": {"OWNER"},
    "remove_admin": {"OWNER"},
    "update_role": {"OWNER"},
}
def get_active_membership(
    session: Session,
    user_id: int,
    organization_id: int,
) -> OrganizationMembership | None:
    return session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.is_active.is_(True),
        ).with_for_update()
    )
def require_role(
    membership: OrganizationMembership | None,
    allowed_roles: set[str],
) -> bool:
    return (
        membership is not None
        and membership.is_active
        and membership.role in allowed_roles
    )
def get_target_membership(
    session: Session,
    user_id: int,
    organization_id: int,
) -> OrganizationMembership | None:
    return session.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.organization_id == organization_id,
        ).with_for_update()
    )
def can_remove_member(
    actor: OrganizationMembership | None,
    target: OrganizationMembership | None,
) -> bool:
    if actor is None or target is None:
        return False

    if not actor.is_active or not target.is_active:
        return False

    if actor.organization_id != target.organization_id:
        return False

    if actor.user_id == target.user_id:
        return False

    if target.role == "OWNER":
        return False

    if actor.role == "OWNER":
        return True

    return actor.role == "ADMIN" and target.role == "MEMBER"
def can_add_member(
    actor: OrganizationMembership | None,
    target_role: str,
) -> bool:
    if actor is None or not actor.is_active:
        return False

    if target_role == "MEMBER":
        return actor.role in {"OWNER", "ADMIN"}

    if target_role == "ADMIN":
        return actor.role == "OWNER"

    return False
def can_update_role(
    actor: OrganizationMembership | None,
    target: OrganizationMembership | None,
    new_role: str,
) -> bool:
    if actor is None or target is None:
        return False

    if not actor.is_active or not target.is_active:
        return False

    if actor.organization_id != target.organization_id:
        return False

    if actor.user_id == target.user_id:
        return False

    if target.role == "OWNER":
        return False

    if new_role not in {"ADMIN", "MEMBER"}:
        return False

    return actor.role == "OWNER"