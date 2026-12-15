import csv
import io
from dataclasses import dataclass


@dataclass
class Contact:
    name: str
    email: str
    phone: str | None = None


class AddressBook:
    def __init__(self):
        self.contacts = []

    def add(self, contact):
        if any(c.email == contact.email for c in self.contacts):
            raise ValueError(f"duplicate email: {contact.email}")
        self.contacts.append(contact)

    def find(self, text):
        text = text.lower()
        return [c for c in self.contacts if text in c.name.lower() or text in c.email.lower()]

    def to_csv(self):
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["name", "email", "phone"])
        for c in sorted(self.contacts, key=lambda c: c.name.lower()):
            writer.writerow([c.name, c.email, c.phone or ""])
        return buffer.getvalue()
