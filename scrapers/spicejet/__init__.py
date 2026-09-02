from datetime import date

from ..core.quote import RawQuote
from .client import fetch
from .parse import SOURCE_ID, SOURCE_TYPE, parse


def search(origin: str, destination: str, travel_date: date, cabin: str = "economy") -> list[RawQuote]:
    return parse(fetch(origin, destination, travel_date, cabin), origin, destination, travel_date, cabin)
