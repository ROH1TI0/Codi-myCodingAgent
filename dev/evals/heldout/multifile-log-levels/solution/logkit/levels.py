# Higher numbers are more severe.
SEVERITY = {
    "DEBUG": 10,
    "INFO": 20,
    "WARNING": 30,
    "ERROR": 40,
}


def severity(level):
    return SEVERITY[level.upper()]
