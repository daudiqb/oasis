"""
HATEOAS: every successful JSON response from a data endpoint carries a
top-level `_links` object, so a client can follow links instead of building
URLs. The records themselves are not changed.

    {"Listing": {...}, "_links": {"self": {"href": "/listings/abc"},
                                  "city": {"href": "/cities/NY/Brooklyn"}}}

A link is {"href": ..., "method": ...}; `method` is left out for GET. Links
that change something may also carry `body`, the JSON to send. Links say what
exists, not what you are allowed to do: writes still need X-User-Email.
"""
import json
from urllib.parse import quote, urlencode

from flask import request

LINKS = '_links'

# Keys of the response bodies (kept in step with server/endpoints.py by
# tests/test_links.py):
STATES, STATE = 'States:', 'State'
CITIES, CITY = 'Cities', 'City'
LISTINGS, LISTING = 'Listings', 'Listing'
REQUESTS, REQUEST = 'Purchase requests', 'Purchase request'
ENDPOINTS = 'Available endpoints'

USER_EMAIL_HEADER = 'X-User-Email'
PENDING = 'pending'


def link(href: str, method: str = None, body: dict = None) -> dict:
    result = {'href': href}
    if method:
        result['method'] = method
    if body:
        result['body'] = body
    return result


def seg(value) -> str:
    """Make a value safe to use as one part of a path."""
    return quote(str(value), safe='')


def query(**params) -> str:
    params = {key: val for key, val in params.items() if val}
    return '?' + urlencode(params) if params else ''


def known(links: dict) -> dict:
    """Drop links that could not be built (an ID was missing)."""
    return {rel: val for rel, val in links.items() if val is not None}


def items(hrefs) -> list:
    return [link(href) for href in hrefs if href]


def state_href(code):
    return f'/states/{seg(code)}' if code else None


def city_href(state_code, name):
    return f'/cities/{seg(state_code)}/{seg(name)}' \
        if state_code and name else None


def listing_href(listing_id):
    return f'/listings/{seg(listing_id)}' if listing_id else None


def request_href(request_id):
    return f'/purchase-requests/{seg(request_id)}' if request_id else None


def optional(href, method: str = None, body: dict = None):
    """A link to href, or None when there is no href."""
    return link(href, method, body) if href else None


def from_url(name: str, record: dict, key: str = None):
    """An ID from the URL being served, else from the record itself."""
    view_args = request.view_args or {}
    return view_args.get(name) or record.get(key or name)


def records(collection):
    """The records of a collection body (a list, or a dict keyed by ID)."""
    if isinstance(collection, dict):
        return list(collection.values())
    return collection or []


def states_collection(body):
    return {'self': link('/states'), 'fields': link('/states/fields'),
            'create': link('/states', 'POST'),
            'item': items(state_href(code) for code in body[STATES])}


def state_links(body):
    code = from_url('state_code', body[STATE])
    return known({'self': optional(state_href(code)),
                  'collection': link('/states'),
                  'cities': optional(code and '/cities'
                                     + query(state=code)),
                  'update': optional(state_href(code), 'PUT'),
                  'delete': optional(state_href(code), 'DELETE')})


def cities_collection(body):
    return {'self': link(request.full_path.rstrip('?')),
            'fields': link('/cities/fields'),
            'create': link('/cities', 'POST'),
            'item': items(city_href(city.get('state_code'),
                                    city.get('name'))
                          for city in records(body[CITIES]))}


def city_links(body):
    city = body[CITY]
    state_code = from_url('state_code', city)
    name = from_url('name', city)
    here = city_href(state_code, name)
    return known({'self': optional(here), 'collection': link('/cities'),
                  'state': optional(state_href(state_code)),
                  'listings': optional(name and state_code and '/listings'
                                       + query(city=name,
                                               state=state_code)),
                  'update': optional(here, 'PUT'),
                  'delete': optional(here, 'DELETE')})


def listings_collection(body):
    return {'self': link(request.full_path.rstrip('?')),
            'fields': link('/listings/fields'),
            'create': link('/listings', 'POST'),
            'item': items(listing_href(item.get('listing_id'))
                          for item in records(body[LISTINGS]))}


def listing_links(body):
    listing = body[LISTING]
    listing_id = from_url('listing_id', listing)
    here = listing_href(listing_id)
    return known({
        'self': optional(here), 'collection': link('/listings'),
        'city': optional(city_href(listing.get('state_code'),
                                   listing.get('city'))),
        'state': optional(state_href(listing.get('state_code'))),
        'requests': optional(listing_id and '/purchase-requests'
                             + query(listing_id=listing_id)),
        'update': optional(here, 'PATCH'),
        'delete': optional(here, 'DELETE')})


def requests_collection(body):
    return {'self': link(request.full_path.rstrip('?')),
            'fields': link('/purchase-requests/fields'),
            'create': link('/purchase-requests', 'POST'),
            'item': items(request_href(item.get('request_id'))
                          for item in records(body[REQUESTS]))}


def request_links(body):
    """Actions depend on the request's status and on who is asking."""
    item = body[REQUEST]
    href = request_href(from_url('request_id', item))
    links = known({'self': optional(href),
                   'collection': link('/purchase-requests'),
                   'listing': optional(listing_href(item.get('listing_id')))})
    if href and item.get('status') == PENDING:
        user = request.headers.get(USER_EMAIL_HEADER, '').strip()
        if user and user == item.get('seller_id'):
            links['accept'] = link(href, 'PATCH', {'status': 'accepted'})
            links['reject'] = link(href, 'PATCH', {'status': 'rejected'})
        if user and user == item.get('buyer_id'):
            links['cancel'] = link(href, 'PATCH', {'status': 'cancelled'})
    return links


def endpoints_links(body):
    return {'self': link('/endpoints'), 'states': link('/states'),
            'cities': link('/cities'), 'listings': link('/listings'),
            'purchase_requests': link('/purchase-requests')}


# Which builder to use depends on the key the response body holds.
BUILDERS = {
    STATES: states_collection, STATE: state_links,
    CITIES: cities_collection, CITY: city_links,
    LISTINGS: listings_collection, LISTING: listing_links,
    REQUESTS: requests_collection, REQUEST: request_links,
    ENDPOINTS: endpoints_links,
}


def add_links(response):
    """Flask after_request hook: add `_links` to successful JSON bodies."""
    if not (200 <= response.status_code < 300) or not response.is_json:
        return response
    body = response.get_json(silent=True)
    if not isinstance(body, dict) or LINKS in body:
        return response
    for key, builder in BUILDERS.items():
        if key in body and body[key] is not None:
            body[LINKS] = builder(body)
            response.set_data(json.dumps(body))
            break
    return response


def init_app(app):
    app.after_request(add_links)
