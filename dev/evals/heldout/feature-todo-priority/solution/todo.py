PRIORITIES = {"high": 0, "normal": 1, "low": 2}


class TodoList:
    def __init__(self):
        self._items = []

    def add(self, title, priority="normal"):
        if not title.strip():
            raise ValueError("title is required")
        if priority not in PRIORITIES:
            raise ValueError(f"unknown priority: {priority!r}")
        self._items.append({"title": title, "done": False, "priority": priority})

    def complete(self, title):
        for item in self._items:
            if item["title"] == title and not item["done"]:
                item["done"] = True
                return
        raise KeyError(title)

    def open_titles(self):
        return [item["title"] for item in self._items if not item["done"]]

    def by_priority(self):
        open_items = [item for item in self._items if not item["done"]]
        return [item["title"] for item in sorted(open_items, key=lambda item: PRIORITIES[item["priority"]])]
