from celery import Celery
from celery.schedules import crontab
import tasks

celery = Celery(
    "hms",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

celery.conf.timezone = "UTC"

celery.conf.beat_schedule = {
    "daily-reminder-job": {
        "task": "tasks.daily_reminders",
        "schedule": crontab(hour=9, minute=0),
    },
    "monthly-report-job": {
        "task": "tasks.monthly_reports",
        "schedule": crontab(day_of_month=1, hour=0, minute=0),
    },
}
celery.autodiscover_tasks(["tasks"])