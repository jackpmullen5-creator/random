"""Small self-contained helpers (no third-party dependencies)."""

import calendar
from datetime import date


def add_months(start: date, months: int) -> date:
    """Return ``start`` advanced by ``months`` calendar months.

    Clamps the day to the last valid day of the target month so that, e.g.,
    Jan 31 + 1 month -> Feb 28/29. Avoids needing python-dateutil.
    """
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day))
