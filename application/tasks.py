from application.extensions import celery, mail
import os
import csv
import uuid
from application.models import db, Booking, Trek, TrekSlot, User
from application.reminder import send_email_reminder, send_monthly_report as send_report_email_to
from datetime import date, timedelta, datetime
from calendar import monthrange
from sqlalchemy import func, extract
from flask_mail import Message
from flask import render_template


@celery.task(name='application.tasks.send_daily_reminders')
def send_daily_reminders():
    tomorrow = date.today() + timedelta(days=1)
    upcoming = (
        db.session.query(Booking, Trek, TrekSlot, User)
        .join(Trek, Booking.trek_id == Trek.trek_id)
        .join(TrekSlot, db.and_(
            TrekSlot.trek_id == Booking.trek_id,
            TrekSlot.slot_name == Booking.slot
        ))
        .join(User, Booking.user_id == User.id)
        .filter(TrekSlot.start_date == tomorrow)
        .filter(Booking.booking_status == 'Completed')
        .all()
    )

    for booking, trek, slot, user in upcoming:
        message = build_reminder_message(trek, slot)
        send_email_reminder(user.email, message)


def build_reminder_message(trek, slot):
    return (f"Reminder: your trek '{trek.Trek_name}' at {trek.location} "
            f"starts tomorrow ({slot.start_date}) - slot: {slot.slot_name}. ")


@celery.task(name='application.tasks.send_monthly_report')
def send_monthly_report():
    today = datetime.utcnow()
    year = today.year if today.month > 1 else today.year - 1
    month = today.month - 1 if today.month > 1 else 12

    start_date = datetime(year, month, 1)
    end_date = datetime(year, month, monthrange(year, month)[1], 23, 59, 59)

    treks_conducted = TrekSlot.query.filter(
        TrekSlot.start_date >= start_date,
        TrekSlot.start_date <= end_date,
        TrekSlot.status == 'Completed'
    ).count()

    users_participated = db.session.query(func.count(func.distinct(Booking.user_id))).filter(
        Booking.booking_date >= start_date,
        Booking.booking_date <= end_date,
        Booking.booking_status == 'Completed'
    ).scalar()

    popular_treks = db.session.query(
        Trek.Trek_name,
        func.count(Booking.bid).label('booking_count')
    ).join(
        TrekSlot, TrekSlot.trek_id == Trek.trek_id
    ).join(
        Booking, Booking.slot == TrekSlot.slot_name
    ).filter(
        Booking.booking_date >= start_date,
        Booking.booking_date <= end_date
    ).group_by(
        Trek.trek_id, Trek.Trek_name
    ).order_by(func.count(Booking.bid).desc()
    ).limit(5).all()

    report_data = {
        'month_name': start_date.strftime('%B %Y'),
        'treks_conducted': treks_conducted,
        'users_participated': users_participated or 0,
        'popular_treks': popular_treks,
    }

    send_report_email_to(report_data)

EXPORT_FOLDER = os.path.join('static','exports')

@celery.task(name='application.tasks.export_booking_hist_csv', bind=True)
def export_booking_hist_csv(self, user_id):
    bookings = (
        db.session.query(Booking, Trek, TrekSlot)
        .join(Trek, Booking.trek_id == Trek.trek_id)
        .join(TrekSlot, TrekSlot.slot_name == Booking.slot)
        .filter(Booking.user_id == user_id)
        .all()
    )

    os.makedirs(EXPORT_FOLDER, exist_ok=True)
    filename = f"booking_history_{user_id}_{uuid.uuid4().hex[:8]}.csv"
    filepath = os.path.join(EXPORT_FOLDER, filename)

    with open(filepath, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['User ID','Trek Name','Location','Booking Status','Booking Date','Start Date','End Date'])
        for booking, trek, trekslot in bookings:
                    writer.writerow([
                    booking.user_id,
                    trek.Trek_name,
                    trek.location,
                    booking.booking_status,
                    booking.booking_date,
                    trekslot.start_date,
                    trekslot.end_date
                ])


    return {'filename': filename}