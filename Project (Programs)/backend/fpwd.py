from email.message import EmailMessage
import os
import random
import smtplib

sender = os.environ.get("SMTP_EMAIL", "")
pwd = os.environ.get("SMTP_PASSWORD", "")
receiver = ""
otp_code = ""


def sendmail(email, subject="Ishara Account Notice", body_text=""):
    global receiver
    if not sender or not pwd:
        return False
    receiver = email
    message = EmailMessage()
    message["From"] = f"Ishara <{sender}>"
    message["To"] = receiver
    message["Subject"] = subject
    message.set_content(body_text or "Hello,\n\nThank you for using Ishara.\n")

    server = None
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.ehlo()
        server.starttls()
        server.login(sender, pwd)
        server.sendmail(sender, receiver, message.as_string())
        return True
    except Exception as e:
        print("Error: unable to send email:", e)
        return False
    finally:
        if server is not None:
            server.quit()


def generate_otp(email):
    global receiver, otp_code
    receiver = email
    otp_code = str(random.randint(100000, 999999))
    return otp_code
