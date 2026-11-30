from email.message import EmailMessage
import os
import random
import smtplib

smtp_sender = os.environ.get("SMTP_EMAIL", "")
smtp_password = os.environ.get("SMTP_PASSWORD", "")


def send_notification_email(recipient, subject="Real-Time Translator (Voice & Sign) Notice", body_text=""):
    if not smtp_sender or not smtp_password:
        return False
    message = EmailMessage()
    message["From"] = f"Real-Time Translator (Voice & Sign) <{smtp_sender}>"
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body_text or "Hello,\n\nThank you for using Real-Time Translator (Voice & Sign).\n")

    server = None
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.ehlo()
        server.starttls()
        server.login(smtp_sender, smtp_password)
        server.sendmail(smtp_sender, recipient, message.as_string())
        return True
    except Exception as exc:
        print("Error: unable to send email:", exc)
        return False
    finally:
        if server is not None:
            server.quit()


def generate_otp():
    return str(random.randint(100000, 999999))
