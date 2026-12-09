"""
Query functions for the listings collection, stored in MongoDB
through data/db_connect.py.
"""
import uuid

import cities.query as cqry
from common.geo import distance_miles
import data.db_connect as dbc
from data.db_connect import needs_db

COLLECT = 'listings'

LISTING_ID = 'listing_id'
TITLE = 'title'
DESCRIPTION = 'description'
PRICE = 'price'
CITY = 'city'
STATE_CODE = 'state_code'
SELLER_ID = 'seller_id'
STATUS = 'status'
# Copied from the listing's city when it is saved:
LATITUDE = 'latitude'
LONGITUDE = 'longitude'

AVAILABLE = 'available'
PENDING = 'pending'
SOLD = 'sold'

STATE_CODE_LEN = 2

STATUSES = (AVAILABLE, PENDING, SOLD)
# The seller and the ID identify a listing, so they cannot be edited:
UPDATABLE = (TITLE, DESCRIPTION, PRICE, CITY, STATE_CODE, STATUS)


def check_valid_listing(title: str, price: float, city: str,
                        state_code: str, seller_id: str):
    """
    Raise ValueError if any listing field is invalid.
    Returns True if the listing is valid.
    """
    if not isinstance(title, str) or not title.strip():
        raise ValueError('Title must be a non-empty string.')
    if not isinstance(price, (int, float)) or isinstance(price, bool) \
            or price < 0:
        raise ValueError('Price must be a non-negative number.')
    if not isinstance(city, str) or not city.strip():
        raise ValueError('City must be a non-empty string.')
    if not isinstance(state_code, str) or len(state_code) != STATE_CODE_LEN:
        raise ValueError(f'State code must be {STATE_CODE_LEN} letters.')
    if not isinstance(seller_id, str) or not seller_id.strip():
        raise ValueError('Seller ID must be a non-empty string.')
    return True


def _city_location(city: str, state_code: str):
    """
    Return the city's (latitude, longitude), or None if the database is
    down. Raise ValueError if the city is not in the cities collection.
    """
    found = cqry.exists(city, state_code)
    if found is None:
        return None
    if not found:
        raise ValueError(f'City {city}, {state_code} not found.')
    record = cqry.read_one(city, state_code)
    if record is None:
        return None
    return record[cqry.LATITUDE], record[cqry.LONGITUDE]


def _clean(doc: dict) -> dict:
    """
    Return a copy of a listing without Mongo's internal ID.
    """
    return {key: val for key, val in doc.items() if key != dbc.MONGO_ID}


@needs_db
def create(title: str, price: float, city: str, state_code: str,
           seller_id: str, description: str = ''):
    """
    Create a new listing and return it. It starts out available.
    Raises ValueError if any field is invalid or the city does not exist.
    """
    check_valid_listing(title, price, city, state_code, seller_id)
    location = _city_location(city, state_code)
    if location is None:
        return None
    listing = {
        LISTING_ID: uuid.uuid4().hex,
        TITLE: title,
        DESCRIPTION: description,
        PRICE: price,
        CITY: city,
        STATE_CODE: state_code,
        SELLER_ID: seller_id,
        STATUS: AVAILABLE,
        LATITUDE: location[0],
        LONGITUDE: location[1],
    }
    # Mongo adds an _id to what it stores, so store a copy:
    dbc.create(COLLECT, dict(listing))
    return listing


@needs_db
def read(city: str = None, state_code: str = None, search: str = None):
    """
    Return listings, all of them when no filter is given.
    city and state_code keep exact matches; search keeps listings whose
    title or description contains it, ignoring case.
    """
    listings = dbc.read(COLLECT)
    if city:
        listings = [lst for lst in listings if lst.get(CITY) == city]
    if state_code:
        listings = [lst for lst in listings
                    if lst.get(STATE_CODE) == state_code]
    if search:
        term = search.strip().lower()
        listings = [lst for lst in listings
                    if term in lst.get(TITLE, '').lower()
                    or term in lst.get(DESCRIPTION, '').lower()]
    return listings


@needs_db
def exists(listing_id: str):
    """
    Check if a listing exists.
    """
    return dbc.read_one(COLLECT, {LISTING_ID: listing_id}) is not None


@needs_db
def read_one(listing_id: str):
    """
    Return the listing with this ID, or None if there is none.
    """
    listing = dbc.read_one(COLLECT, {LISTING_ID: listing_id})
    return None if listing is None else _clean(listing)


@needs_db
def update(listing_id: str, /, **changes):
    """
    Partially update a listing, keeping its ID and seller.
    Returns the updated listing, or None if the database is down.
    Raises ValueError for an unknown listing or an invalid field.
    Omitted fields stay as they are.
    """
    if changes.keys() - set(UPDATABLE):
        raise ValueError('Only ' + ', '.join(UPDATABLE)
                         + ' can be updated.')
    current = read_one(listing_id)
    if current is None:
        raise ValueError(f'Listing {listing_id} not found.')
    updated = {**current, **changes}
    check_valid_listing(updated[TITLE], updated[PRICE], updated[CITY],
                        updated[STATE_CODE], updated[SELLER_ID])
    if not isinstance(updated[DESCRIPTION], str):
        raise ValueError('Description must be a string.')
    if updated[STATUS] not in STATUSES:
        raise ValueError('Status must be one of: '
                         + ', '.join(STATUSES) + '.')
    to_write = dict(changes)
    if CITY in changes or STATE_CODE in changes:
        location = _city_location(updated[CITY], updated[STATE_CODE])
        if location is None:
            return None
        to_write[LATITUDE], to_write[LONGITUDE] = location
        updated.update(to_write)
    if to_write:
        dbc.update(COLLECT, {LISTING_ID: listing_id}, to_write)
    return updated


@needs_db
def delete(listing_id: str):
    """
    Delete a listing. Returns True if it was deleted, False if there
    was no such listing, or None if the database is down.
    """
    return bool(dbc.delete(COLLECT, {LISTING_ID: listing_id}))


def _point(listing: dict, city_points: dict):
    """
    Return a listing's (latitude, longitude). Listings saved before they
    had coordinates use their city's; None if neither is known.
    """
    if listing.get(LATITUDE) is not None \
            and listing.get(LONGITUDE) is not None:
        return listing[LATITUDE], listing[LONGITUDE]
    return city_points.get((listing.get(CITY), listing.get(STATE_CODE)))


def read_near(latitude: float, longitude: float, miles: float):
    """
    Return the listings within `miles` of a point, closest first.
    Returns None if the database is down.
    Raises ValueError for a bad point or a negative distance.
    """
    cqry.check_valid_point(latitude, longitude)
    if isinstance(miles, bool) or not isinstance(miles, (int, float)) \
            or miles < 0:
        raise ValueError('Miles must be a number, 0 or more.')
    listings = read()
    cities = cqry.read()
    if listings is None or cities is None:
        return None
    city_points = {(city[cqry.NAME], city[cqry.STATE_CODE]):
                   (city[cqry.LATITUDE], city[cqry.LONGITUDE])
                   for city in cities}
    nearby = []
    for listing in listings:
        point = _point(listing, city_points)
        if point is None:
            continue
        away = distance_miles(latitude, longitude, *point)
        if away <= miles:
            nearby.append((away, listing))
    nearby.sort(key=lambda pair: pair[0])
    return [listing for away, listing in nearby]
