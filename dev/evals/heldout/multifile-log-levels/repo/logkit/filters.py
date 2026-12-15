from .levels import severity


def filter_records(records, minimum):
    """Keep records whose level is at least as severe as minimum."""
    floor = severity(minimum)
    return [record for record in records if severity(record["level"]) >= floor]
