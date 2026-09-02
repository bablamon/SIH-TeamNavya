from datetime import date

from ..core.quote import RawQuote
from .client import MAX_RANGE, fetch
from .parse import SOURCE_ID, SOURCE_TYPE, parse


def search_range(origin: str, destination: str, start: date, days: int = MAX_RANGE,
                 cabin: str = "economy") -> list[RawQuote]:
    """Every departure date from `start` in one call -- the efficient path."""
    return parse(fetch(origin, destination, start, days, cabin), origin, destination, cabin)


def search(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> list[RawQuote]:
    """Standard adapter contract. Prefer search_range(): one call covers many dates."""
    return [q for q in search_range(origin, destination, travel_date, 1, cabin)
            if q.travel_date == travel_date]
