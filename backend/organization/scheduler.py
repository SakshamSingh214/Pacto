import logging
from datetime import datetime, timezone

from apscheduler.schedulers.blocking import BlockingScheduler

from backend.organization.notifications import (
    generate_deadline_notifications,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)

scheduler = BlockingScheduler(timezone="UTC")


def run_notification_job():
    try:
        result = generate_deadline_notifications()

        logger.info(
            "Notification generation completed: %s",
            result,
        )

    except Exception:
        logger.exception("Notification generation failed")


scheduler.add_job(
    run_notification_job,
    trigger="interval",
    minutes=5,
    id="deadline_notifications",
    replace_existing=True,
    max_instances=1,
    coalesce=True,
    misfire_grace_time=300,
    next_run_time=datetime.now(timezone.utc),
)


if __name__ == "__main__":
    logger.info("Starting Pacto notification scheduler...")
    scheduler.start()