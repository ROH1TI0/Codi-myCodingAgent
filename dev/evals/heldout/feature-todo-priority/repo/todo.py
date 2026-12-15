class TodoList:
    def __init__(self):
        self._items = []

    def add(self, title):
        if not title.strip():
            raise ValueError("title is required")
        self._items.append({"title": title, "done": False})

    def complete(self, title):
        for item in self._items:
            if item["title"] == title and not item["done"]:
                item["done"] = True
                return
        raise KeyError(title)

    def open_titles(self):
        return [item["title"] for item in self._items if not item["done"]]
