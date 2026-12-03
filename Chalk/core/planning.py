import calendar
from datetime import date

def add_months(d, n):
    """d plus n months; a 31st becomes the last day of shorter months."""
    m = d.month - 1 + n; y = d.year + m // 12; m = m % 12 + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))
