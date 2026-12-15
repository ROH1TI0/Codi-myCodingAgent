SENT = []


def send_email(to, subject):
    SENT.append((to, subject))
