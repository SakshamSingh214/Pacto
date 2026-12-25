from sqlalchemy import select

from database.connection import SessionLocal
from database.orm.notification import Notification


def get_organization_notifications(
    organization_id: int,
    limit: int = 20,
    offset: int = 0,
    notification_type: str | None = None,
):
    if limit < 1 or limit > 100 or offset < 0:
        raise ValueError("Invalid pagination values")

    with SessionLocal() as session:
        query = select(Notification).where(
            Notification.organization_id == organization_id,
            Notification.recipient_type == "ORGANIZATION",
        )

        if notification_type:
            query = query.where(
                Notification.notification_type == notification_type
            )

        notifications = session.scalars(
            query
            .order_by(
                Notification.created_at.desc(),
                Notification.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()

        return [
            {
                "id": item.id,
                "request_id": item.request_id,
                "type": item.notification_type,
                "status": item.status,
                "is_read": item.is_read,
                "payload": item.payload,
                "created_at": item.created_at.isoformat(),
            }
            for item in notifications
        ]


def get_respondent_notifications(
    respondent_id: int,
    limit: int = 20,
    offset: int = 0,
    notification_type: str | None = None,
):
    if limit < 1 or limit > 100 or offset < 0:
        raise ValueError("Invalid pagination values")

    with SessionLocal() as session:
        query = select(Notification).where(
            Notification.respondent_id == respondent_id,
            Notification.recipient_type == "RESPONDENT",
        )

        if notification_type:
            query = query.where(
                Notification.notification_type == notification_type
            )

        notifications = session.scalars(
            query
            .order_by(
                Notification.created_at.desc(),
                Notification.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()

        return [
            {
                "id": item.id,
                "request_id": item.request_id,
                "type": item.notification_type,
                "status": item.status,
                "is_read": item.is_read,
                "payload": item.payload,
                "created_at": item.created_at.isoformat(),
            }
            for item in notifications
        ]


def mark_notification_read(
    notification_id: int,
    *,
    recipient_type: str,
    recipient_id: int,
):
    if recipient_type not in {"ORGANIZATION", "RESPONDENT"}:
        raise ValueError("Invalid recipient type")

    with SessionLocal.begin() as session:
        query = select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_type == recipient_type,
            Notification.is_read.is_(False),
        )

        if recipient_type == "ORGANIZATION":
            query = query.where(
                Notification.organization_id == recipient_id
            )
        else:
            query = query.where(
                Notification.respondent_id == recipient_id
            )

        notification = session.scalar(query)

        if notification is None:
            return False

        notification.is_read = True

    return True