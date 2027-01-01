
from celery import Celery
from celery.schedules import crontab

celery_app = Celery(
    "emp_v2",
    broker="redis://127.0.0.1:6379/0",
    backend="redis://127.0.0.1:6379/1",
    include=["tasks"]
)

celery_app.conf.timezone = "Asia/Kolkata"

celery_app.conf.beat_schedule = {

    "daily-examination-reminder": {
        "task": "tasks.daily_exam_reminder",
        "schedule": crontab(hour=8, minute=0)
    },

    "monthly-examination-report": {
        "task": "tasks.monthly_exam_report",
        "schedule": crontab(
            day_of_month=1,
            hour=8,
            minute=0
        )
    }
}
