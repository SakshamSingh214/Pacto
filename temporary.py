from datetime import datetime, timedelta, timezone

from backend.organization.notifications import generate_deadline_notifications

test_now = datetime(2026, 11, 6, 16, 0, tzinfo=timezone.utc)

result = generate_deadline_notifications(now=test_now)

print(result)