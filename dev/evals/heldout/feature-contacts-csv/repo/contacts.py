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
