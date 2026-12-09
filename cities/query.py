"""
Query functions for the cities collection, stored in MongoDB
through data/db_connect.py.
"""
from copy import deepcopy
import data.db_connect as dbc
from data.db_connect import needs_db
from common.geo import distance_miles
import states.query as sqry

CITIES_COLLECT = 'cities'

NAME = 'name'
STATE_CODE = 'state_code'
LATITUDE = 'latitude'
LONGITUDE = 'longitude'

STATE_CODE_LEN = 2
MIN_LATITUDE = -90
MAX_LATITUDE = 90
MIN_LONGITUDE = -180
MAX_LONGITUDE = 180
UPDATABLE_FIELDS = {LATITUDE, LONGITUDE}

TEST_CITY = {
    NAME: 'Test City',
    STATE_CODE: 'NY',
    LATITUDE: 40.0,
    LONGITUDE: -74.0,
}

# Cities are read from MongoDB once, then kept here until a write.
_cities_cache = None


def clear_cache():
    """
    Forget the cached cities, so the next read loads them again.
    """
    global _cities_cache
    _cities_cache = None


def city_filter(name: str, state_code: str) -> dict:
    """
    Return the MongoDB filter that finds one city.
    """
    return {NAME: name, STATE_CODE: state_code}


@needs_db
def read(state_code: str = None):
    """
    Return a list of all cities, or only the cities in state_code.
    Returns None if the database is down.
    """
    global _cities_cache
    if _cities_cache is None:
        loaded = dbc.read(CITIES_COLLECT)
        if loaded is None:
            return None
        _cities_cache = loaded
    cities = deepcopy(_cities_cache)
    if state_code:
        cities = [city for city in cities if city[STATE_CODE] == state_code]
    return cities


def check_valid_city(name: str, state_code: str,
                     latitude: float, longitude: float):
    """
    Raise ValueError if any city field is invalid.
    Returns True if the city is valid.
    """
    if not isinstance(name, str) or not name:
        raise ValueError('City name must be a non-empty string.')
    if not isinstance(state_code, str) or len(state_code) != STATE_CODE_LEN:
        raise ValueError(f'State code must be {STATE_CODE_LEN} letters.')
    check_valid_point(latitude, longitude)
    return True


def check_valid_point(latitude: float, longitude: float):
    """
    Raise ValueError if latitude or longitude is out of range.
    """
    if not isinstance(latitude, (int, float)) \
            or not MIN_LATITUDE <= latitude <= MAX_LATITUDE:
        raise ValueError('Latitude must be between -90 and 90.')
    if not isinstance(longitude, (int, float)) \
            or not MIN_LONGITUDE <= longitude <= MAX_LONGITUDE:
        raise ValueError('Longitude must be between -180 and 180.')


def read_near(latitude: float, longitude: float, miles: float):
    """
    Return the cities within `miles` of a point, closest first.
    Returns None if the database is down.
    Raises ValueError for a bad point or a negative distance.
    """
    check_valid_point(latitude, longitude)
    if not isinstance(miles, (int, float)) or miles < 0:
        raise ValueError('Miles must be a number, 0 or more.')
    cities = read()
    if cities is None:
        return None
    nearby = []
    for city in cities:
        away = distance_miles(latitude, longitude,
                              city[LATITUDE], city[LONGITUDE])
        if away <= miles:
            nearby.append((away, city))
    nearby.sort(key=lambda pair: pair[0])
    return [city for away, city in nearby]


def create(name: str, state_code: str, latitude: float, longitude: float):
    """
    Add a new city to the database and return it.
    Returns None if the database is down.
    Raises ValueError for invalid fields, a state that does not exist,
    or a city that already exists.
    """
    check_valid_city(name, state_code, latitude, longitude)
    state_found = sqry.exists(state_code)
    if state_found is None:
        return None
    if not state_found:
        raise ValueError(f'State {state_code} does not exist.')
    already_there = exists(name, state_code)
    if already_there is None:
        return None
    if already_there:
        raise ValueError(f'City {name}, {state_code} already exists.')
    city = {
        NAME: name,
        STATE_CODE: state_code,
        LATITUDE: latitude,
        LONGITUDE: longitude,
    }
    if dbc.create(CITIES_COLLECT, dict(city)) is None:
        return None
    clear_cache()
    return city


@needs_db
def update(name: str, state_code: str, /, **changes):
    """
    Change a city's latitude and/or longitude; omitted fields stay the same.
    Name and state code identify the city, so they cannot be changed.
    Returns the updated city, or None if the database is down.
    Raises ValueError for a missing city or invalid fields.
    """
    if changes.keys() - UPDATABLE_FIELDS:
        raise ValueError('Only latitude and longitude can be updated.')
    current = read_one(name, state_code)
    if current is None:
        raise ValueError(f'City {name}, {state_code} not found.')
    updated = {**current, **changes}
    check_valid_city(**updated)
    if changes:
        dbc.update(CITIES_COLLECT, city_filter(name, state_code), changes)
        clear_cache()
    return updated


@needs_db
def delete(name: str, state_code: str):
    """
    Delete a city by name and state code.
    Returns True if deleted, False if not found, None if the DB is down.
    """
    deleted = dbc.delete(CITIES_COLLECT, city_filter(name, state_code)) > 0
    clear_cache()
    return deleted


@needs_db
def exists(name: str, state_code: str):
    """
    Check if a city exists.
    Returns None if the database is down.
    """
    return read_one(name, state_code) is not None


@needs_db
def read_one(name: str, state_code: str):
    """
    Return one city, or None if it is missing or the database is down.
    """
    city = dbc.read_one(CITIES_COLLECT, city_filter(name, state_code))
    if city is not None:
        del city[dbc.MONGO_ID]
    return city
