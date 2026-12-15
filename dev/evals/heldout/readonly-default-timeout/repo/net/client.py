from . import settings


def fetch(url, timeout=None, retries=None):
    """Pretend HTTP GET. Returns the request it would send."""
    timeout = settings.DEFAULT_TIMEOUT if timeout is None else timeout
    retries = settings.MAX_RETRIES if retries is None else retries
    return {"url": url, "timeout": timeout, "retries": retries, "agent": settings.USER_AGENT}


def slow_fetch(url):
    return fetch(url, timeout=60)
