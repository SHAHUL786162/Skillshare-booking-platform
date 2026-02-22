from flask_mail import Message
from flask import current_app
from app import mail

def send_booking_email(to_email, trainer_name, date, time):
    subject = "SkillShare Booking Confirmed"
    body = f"""
    Hi there,

    Your booking with trainer {trainer_name} has been confirmed.

    📅 Date: {date}
    ⏰ Time: {time}

    Thank you for using SkillShare!
    """

    msg = Message(
        subject=subject,
        sender=current_app.config['MAIL_USERNAME'],
        recipients=[to_email],
        body=body
    )

    try:
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Email sending failed: {e}")
        return False
