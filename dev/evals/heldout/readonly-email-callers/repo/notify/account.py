from .mailer import send_email


def reset_password(email):
    token = "reset-" + email.split("@")[0]
    send_email(email, f"Your reset code: {token}")
    return token


def delete_account(email):
    return f"deleted {email}"
