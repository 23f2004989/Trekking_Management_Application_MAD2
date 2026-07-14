import requests
import json
from flask_mail import Message
from twilio.rest import Client
from flask import render_template

def send_email_reminder(to_email, message):
    from application.extensions import mail
    msg = Message("Trek Reminder", recipients=[to_email], body=message)
    mail.send(msg)

def send_sms_reminder(to_phone, message, account_sid, auth_token, twilio_number):
    client = Client(account_sid, auth_token)
    client.messages.create(body=message, from_=twilio_number, to=to_phone)

def send_gchat_reminder(webhook_url, message):
    requests.post(webhook_url, json={"text": message})

def send_monthly_report(report_data):
    from application.extensions import mail
    admin_email = "evanambison1502@gmail.com"

    html_body = render_template('emails/monthly_report.html', **report_data)

    msg = Message(
        subject=f"Monthly Trekking Report - {report_data['month_name']}",
        recipients=[admin_email],
        html=html_body
    )

    mail.send(msg)

def get_cached(key):
    from application.extensions import redis_client
    data = redis_client.get(key)
    return json.loads(data) if data else None

def set_cached(key, value, ttl_seconds=300):
    from application.extensions import redis_client
    redis_client.setex(key, ttl_seconds, json.dumps(value))

def invalidate_cached(key):
    from application.extensions import redis_client
    redis_client.delete(key)