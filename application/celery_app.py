from celery import Celery
from celery.schedules import crontab

def make_celery(app):
    celery = Celery(
        app.import_name,
        broker=app.config['CELERY_BROKER_URL'],
        backend=app.config['CELERY_RESULT_BACKEND']
    )


    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask

    celery.conf.beat_schedule ={
        'send-daily-reminders': {
            'task': 'application.tasks.send_daily_reminders',
            'schedule': crontab(hour=8, minute=0), 
        },
        'send-monthly-activity-reminders':{
            'task': 'application.tasks.send_monthly_report',
            'schedule': crontab(day_of_month=1, hour=1, minute=0),
        },
    }
    
    return celery