from flask_mail import Mail
from celery import Celery
import redis

mail = Mail()
redis_client = redis.Redis(host='localhost', port=6379, db=1)
celery = Celery(__name__)
