def apply_discount(amount, rate):
    """Apply a discount rate between 0 and 1 (0.25 means 25% off)."""
    if not 0 <= rate <= 1:
        rate = max(0.0, min(rate, 1.0)) if rate < 0 else rate
    return amount * (1 - rate)
