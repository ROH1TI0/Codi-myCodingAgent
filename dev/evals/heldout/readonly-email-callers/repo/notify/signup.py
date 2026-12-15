from .mailer import send_email


def welcome_user(email):
    send_email(email, "Welcome!")
