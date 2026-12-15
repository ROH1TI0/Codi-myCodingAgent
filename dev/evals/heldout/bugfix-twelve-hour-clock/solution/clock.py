def to_minutes(text):
    """Minutes since midnight for times like '9:05 AM' or '11:59 PM'."""
    clock, period = text.strip().split()
    hours, minutes = (int(part) for part in clock.split(":"))
    if not (1 <= hours <= 12 and 0 <= minutes < 60) or period.upper() not in {"AM", "PM"}:
        raise ValueError(f"invalid time: {text!r}")
    hours %= 12
    if period.upper() == "PM":
        hours += 12
    return hours * 60 + minutes
