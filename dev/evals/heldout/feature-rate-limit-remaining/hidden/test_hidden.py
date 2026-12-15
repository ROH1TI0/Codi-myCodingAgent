from limiter import RateLimiter


def test_remaining_counts_down_and_recovers():
    limiter = RateLimiter(3, 10)
    assert limiter.remaining(0) == 3
    assert limiter.allow(0) and limiter.allow(1)
    assert limiter.remaining(2) == 1
    assert limiter.remaining(2) == 1  # checking does not use up a request
    assert limiter.allow(2) and not limiter.allow(3)
    assert limiter.remaining(3) == 0
    assert limiter.remaining(10) == 1  # the request at t=0 has expired
    assert limiter.remaining(12.5) == 3


def test_reset():
    limiter = RateLimiter(1, 60)
    assert limiter.allow(0) and not limiter.allow(1)
    limiter.reset()
    assert limiter.remaining(1) == 1 and limiter.allow(1)
