class ShoppingList:
    def __init__(self):
        self.items = {}  # display name -> quantity

    def _key(self, name):
        for existing in self.items:
            if existing.lower() == name.lower():
                return existing
        return None

    def add(self, name, quantity=1):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        key = self._key(name) or name
        self.items[key] = self.items.get(key, 0) + quantity

    def quantity(self, name):
        key = self._key(name)
        return self.items[key] if key else 0

    def merge(self, other):
        for name, quantity in other.items.items():
            self.add(name, quantity)
        return self
