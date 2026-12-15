from collections import deque


class RateLimiter:
    """Allow at most `limit` requests in any rolling window of `window` seconds."""

    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self.requests = deque()

    def _expire(self, now):
        while self.requests and self.requests[0] <= now - self.window:
            self.requests.popleft()

    def allow(self, now):
        self._expire(now)
        if len(self.requests) < self.limit:
            self.requests.append(now)
            return True
        return False

    def remaining(self, now):
        self._expire(now)
        return max(0, self.limit - len(self.requests))

    def reset(self):
        self.requests.clear()
