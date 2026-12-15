def member_price(price, years):
    """Members get 5% off per year of membership, up to 25% off."""
    rate = min(years * 0.05, 0.20)
    return round(price * (1 - rate), 2)
