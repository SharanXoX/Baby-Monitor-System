
import logging
import os
import smtplib
from email.message import EmailMessage
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Alert Configurations
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
RECIPIENT_EMAIL = os.getenv("ALERT_RECIPIENT_EMAIL")

TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE = os.getenv("TWILIO_PHONE_NUMBER")
RECIPIENT_PHONE = os.getenv("ALERT_RECIPIENT_PHONE")

PUBLIC_URL = os.getenv("PUBLIC_ALERT_URL")

def send_alert(message: str, alert_type: str = "General"):
    """
    Dispatcher function to send alerts via available channels (Email or SMS).
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    full_message = f"[{alert_type}] {message} at {timestamp}"
    
    # Append Video Link if available
    if PUBLIC_URL:
        # Add a specific path (e.g. /monitor) if desired, or just the base
        full_message += f"\n\nWatch Live: {PUBLIC_URL}/monitor"
    
    # 1. Try SMS (Twilio)
    if TWILIO_SID and TWILIO_AUTH_TOKEN and TWILIO_PHONE and RECIPIENT_PHONE:
        send_sms_twilio(full_message)
    
    # 2. Try Email
    if SMTP_EMAIL and SMTP_PASSWORD and RECIPIENT_EMAIL:
        send_email_smtp(alert_type, full_message)
    
    # 3. Always log locally
    logger.info(f"🚨 [ALERT DISPATCHED] {full_message}")
    print(f"🚨 [ALERT DISPATCHED] {full_message}")


def send_sms_twilio(body: str):
    try:
        from twilio.rest import Client
        client = Client(TWILIO_SID, TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            body=body,
            from_=TWILIO_PHONE,
            to=RECIPIENT_PHONE
        )
        logger.info(f"SMS sent: {message.sid}")
    except Exception as e:
        logger.error(f"Failed to send Twilio SMS: {e}")

def send_email_smtp(subject_type: str, body: str):
    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg["Subject"] = f"Baby Monitor Alert: {subject_type}"
        msg["From"] = SMTP_EMAIL
        msg["To"] = RECIPIENT_EMAIL

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.send_message(msg)
        
        logger.info(f"Email sent to {RECIPIENT_EMAIL}")
    except Exception as e:
        logger.error(f"Failed to send Email: {e}")

# Backward compatibility alias
def send_sms_alert(message: str, to: str = "Parent"):
    return send_alert(message, alert_type="General")
