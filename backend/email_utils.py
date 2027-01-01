
from flask_mail import Mail, Message


mail = Mail()


def send_examiner_credentials(name, email, password):

    body = f"""Dear {name},

Your examiner account has been created.

Your login credentials are:

Email: {email}
Password: {password}

You can log in once your account is approved by the Admin.

Regards,
Examination Management Portal
"""

    send_email(
        email,
        "Examiner Login Credentials",
        body
    )


def send_email(email, subject, body, subtype="plain"):

    message = Message(
        subject=subject,
        recipients=[email]
    )

    if subtype == "html":
        message.html = body
    else:
        message.body = body

    mail.send(message)
