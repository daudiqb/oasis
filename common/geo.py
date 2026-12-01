"""
Shared geographic helpers, used by cities and listings.
"""
from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_MILES = 3958.8


def distance_miles(lat1: float, lng1: float,
                   lat2: float, lng2: float) -> float:
    """
    Return the distance in miles between two points on Earth,
    using the haversine formula.
    """
    lat1, lng1, lat2, lng2 = map(radians, (lat1, lng1, lat2, lng2))
    dlat = lat2 - lat1
    dlng = lng2 - lng1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlng / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * asin(sqrt(a))
