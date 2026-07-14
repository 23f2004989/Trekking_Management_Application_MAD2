from flask_mail import Mail
from celery import Celery
from redis import Redis

mail = Mail()
redis_client = Redis(host='localhost', port=6379, db=1)
celery = Celery(__name__)
