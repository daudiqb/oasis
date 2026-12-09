"""HATEOAS: the `_links` object on successful responses."""
from http.client import CREATED, NOT_FOUND, OK
from unittest.mock import patch

import pytest

import server.endpoints as ep
import server.links as links

TEST_CLIENT = ep.app.test_client()
ADAPTER = ep.app.url_map.bind('localhost')

STATE = {'state_code': 'NY', 'name': 'New York'}
CITY = {'name': 'Jersey City', 'state_code': 'NJ'}
LISTING = {'listing_id': 'L1', 'title': 'Desk', 'city': 'Brooklyn',
           'state_code': 'NY', 'seller_id': 'seller@nyu.edu'}
REQ = {'request_id': 'R1', 'listing_id': 'L1', 'status': 'pending',
       'buyer_id': 'buyer@nyu.edu', 'seller_id': 'seller@nyu.edu'}
BUYER = {'X-User-Email': 'buyer@nyu.edu'}
SELLER = {'X-User-Email': 'seller@nyu.edu'}


@pytest.fixture(autouse=True)
def mock_database_connection():
    with patch('data.db_connect.connect_db'):
        yield


def get_links(url, **kwargs):
    resp = TEST_CLIENT.get(url, **kwargs)
    assert resp.status_code == OK
    return resp.get_json()


def hrefs(links_obj):
    """Every href in a _links object, with its method."""
    found = []
    for val in links_obj.values():
        for one in (val if isinstance(val, list) else [val]):
            found.append((one['href'], one.get('method', 'GET')))
    return found


def assert_routes_exist(links_obj):
    for href, method in hrefs(links_obj):
        path = href.split('?')[0]
        ADAPTER.match(path, method=method)


def test_body_keys_match_the_endpoints():
    assert (links.STATES, links.STATE) == (ep.STATES_RESP, ep.STATE_RESP)
    assert (links.CITIES, links.CITY) == (ep.CITIES_RESP, ep.CITY_RESP)
    assert (links.LISTINGS, links.LISTING) == (ep.LISTINGS_RESP,
                                               ep.LISTING_RESP)
    assert (links.REQUESTS, links.REQUEST) == (
        ep.PURCHASE_REQUESTS_RESP, ep.PURCHASE_REQUEST_RESP)
    assert links.ENDPOINTS == ep.ENDPOINT_RESP
    assert links.USER_EMAIL_HEADER == ep.USER_EMAIL_HEADER


@patch('server.endpoints.sqry.read', return_value={'NY': STATE, 'NJ': {}})
def test_states_collection(mock_read):
    body = get_links(ep.STATES_EP)
    assert body[links.LINKS]['self'] == {'href': '/states'}
    assert body[links.LINKS]['create'] == {'href': '/states',
                                           'method': 'POST'}
    assert body[links.LINKS]['item'] == [{'href': '/states/NY'},
                                         {'href': '/states/NJ'}]
    assert body[ep.STATES_RESP] == mock_read.return_value
    assert_routes_exist(body[links.LINKS])


@patch('server.endpoints.sqry.read_one', return_value=STATE)
@patch('server.endpoints.sqry.exists', return_value=True)
def test_state_links(mock_exists, mock_read_one):
    body = get_links('/states/NY')
    assert body[ep.STATE_RESP] == STATE
    assert body[links.LINKS] == {
        'self': {'href': '/states/NY'},
        'collection': {'href': '/states'},
        'cities': {'href': '/cities?state=NY'},
        'update': {'href': '/states/NY', 'method': 'PUT'},
        'delete': {'href': '/states/NY', 'method': 'DELETE'}}
    assert_routes_exist(body[links.LINKS])


@patch('server.endpoints.cqry.read', return_value=[CITY])
def test_cities_collection_keeps_the_query_string(mock_read):
    body = get_links('/cities?state=NJ')
    assert body[links.LINKS]['self'] == {'href': '/cities?state=NJ'}
    assert body[links.LINKS]['item'] == [
        {'href': '/cities/NJ/Jersey%20City'}]
    assert_routes_exist(body[links.LINKS])


@patch('server.endpoints.cqry.read_one', return_value=CITY)
@patch('server.endpoints.cqry.exists', return_value=True)
def test_city_links_encode_the_name(mock_exists, mock_read_one):
    body = get_links('/cities/NJ/Jersey City')
    assert body[links.LINKS]['self'] == {'href': '/cities/NJ/Jersey%20City'}
    assert body[links.LINKS]['state'] == {'href': '/states/NJ'}
    assert body[links.LINKS]['listings'] == {
        'href': '/listings?city=Jersey+City&state=NJ'}
    assert body[links.LINKS]['delete']['method'] == 'DELETE'
    assert_routes_exist(body[links.LINKS])


@patch('server.endpoints.lqry.read', return_value=[LISTING])
def test_listings_collection(mock_read):
    body = get_links('/listings')
    assert body[links.LINKS]['item'] == [{'href': '/listings/L1'}]
    assert body[links.LINKS]['fields'] == {'href': '/listings/fields'}
    assert_routes_exist(body[links.LINKS])


@patch('server.endpoints.lqry.read_one', return_value=LISTING)
@patch('server.endpoints.lqry.exists', return_value=True)
def test_listing_links(mock_exists, mock_read_one):
    body = get_links('/listings/L1')
    assert body[links.LINKS] == {
        'self': {'href': '/listings/L1'},
        'collection': {'href': '/listings'},
        'city': {'href': '/cities/NY/Brooklyn'},
        'state': {'href': '/states/NY'},
        'requests': {'href': '/purchase-requests?listing_id=L1'},
        'update': {'href': '/listings/L1', 'method': 'PATCH'},
        'delete': {'href': '/listings/L1', 'method': 'DELETE'}}
    assert_routes_exist(body[links.LINKS])


@patch('server.endpoints.prqry.read', return_value=[REQ])
def test_purchase_requests_collection(mock_read):
    body = get_links('/purchase-requests', headers=BUYER)
    assert body[links.LINKS]['item'] == [{'href': '/purchase-requests/R1'}]
    assert_routes_exist(body[links.LINKS])


@pytest.mark.parametrize('who, expected', [
    (SELLER, {'accept': 'accepted', 'reject': 'rejected'}),
    (BUYER, {'cancel': 'cancelled'}),
])
@patch('server.endpoints.prqry.read_one', return_value=REQ)
@patch('server.endpoints.prqry.exists', return_value=True)
def test_pending_request_offers_only_your_actions(mock_exists, mock_read_one,
                                                  who, expected):
    body = get_links('/purchase-requests/R1', headers=who)
    actions = {rel: val['body']['status'] for rel, val in
               body[links.LINKS].items() if 'body' in val}
    assert actions == expected
    for rel in expected:
        assert body[links.LINKS][rel]['method'] == 'PATCH'
        assert body[links.LINKS][rel]['href'] == '/purchase-requests/R1'
    assert body[links.LINKS]['listing'] == {'href': '/listings/L1'}
    assert_routes_exist(body[links.LINKS])


@pytest.mark.parametrize('status', ['accepted', 'rejected', 'cancelled'])
@patch('server.endpoints.prqry.read_one')
@patch('server.endpoints.prqry.exists', return_value=True)
def test_finished_request_offers_no_actions(mock_exists, mock_read_one,
                                            status):
    mock_read_one.return_value = {**REQ, 'status': status}
    body = get_links('/purchase-requests/R1', headers=SELLER)
    assert not any('body' in val for val in body[links.LINKS].values())


def test_endpoints_lists_the_collections():
    body = get_links(ep.ENDPOINT_EP)
    assert {rel for rel in body[links.LINKS]} == {
        'self', 'states', 'cities', 'listings', 'purchase_requests'}
    assert_routes_exist(body[links.LINKS])


@patch('server.endpoints.cqry.exists', return_value=True)
@patch('server.endpoints.sqry.exists', return_value=True)
@patch('server.endpoints.sec.is_permitted', return_value=True)
@patch('server.endpoints.cqry.create', return_value=CITY)
def test_created_resource_has_links(mock_create, mock_allow, *unused):
    body = {'name': 'Jersey City', 'state_code': 'NJ', 'latitude': 40.7,
            'longitude': -74.0}
    resp = TEST_CLIENT.post(ep.CITIES_EP, json=body,
                            headers={'X-User-Email': 'a@nyu.edu'})
    assert resp.status_code == CREATED
    assert resp.get_json()[links.LINKS]['self'] == {
        'href': '/cities/NJ/Jersey%20City'}


@patch('server.endpoints.lqry.exists', return_value=False)
def test_errors_have_no_links(mock_exists):
    resp = TEST_CLIENT.get('/listings/nope')
    assert resp.status_code == NOT_FOUND
    assert links.LINKS not in resp.get_json()
    resp = TEST_CLIENT.post(ep.PURCHASE_REQUESTS_EP, json={})
    assert links.LINKS not in resp.get_json()
    assert resp.status_code != OK


def test_endpoints_without_records_have_no_links():
    for url in (ep.HELLO_EP, ep.STATE_FIELDS_EP, ep.CITY_FIELDS_EP,
                ep.LISTING_FIELDS_EP, ep.PURCHASE_REQUEST_FIELDS_EP,
                '/swagger.json'):
        resp = TEST_CLIENT.get(url)
        assert resp.status_code == OK
        assert links.LINKS not in resp.get_json(), url


def test_a_body_with_no_known_key_is_left_alone():
    with ep.app.test_request_context('/hello'):
        resp = ep.app.response_class('{"x": 1}', mimetype='application/json')
        assert links.add_links(resp).get_json() == {'x': 1}
        resp = ep.app.response_class('[1]', mimetype='application/json')
        assert links.add_links(resp).get_json() == [1]
        resp = ep.app.response_class('not json', mimetype='text/plain')
        assert links.add_links(resp).get_data(as_text=True) == 'not json'


def test_a_response_that_has_links_keeps_them():
    with ep.app.test_request_context('/hello'):
        text = '{"State": {}, "_links": {"mine": 1}}'
        resp = ep.app.response_class(text, mimetype='application/json')
        assert links.add_links(resp).get_json()['_links'] == {'mine': 1}


def test_missing_ids_do_not_make_broken_links():
    with ep.app.test_request_context('/cities/near'):
        body = {links.CITIES: [{'name': 'NoState'}, CITY]}
        assert links.cities_collection(body)['item'] == [
            {'href': '/cities/NJ/Jersey%20City'}]
    with ep.app.test_request_context('/nowhere'):
        assert links.state_links({links.STATE: {}}) == {
            'collection': {'href': '/states'}}
        assert links.city_links({links.CITY: {}}) == {
            'collection': {'href': '/cities'}}
        assert links.listing_links({links.LISTING: {}}) == {
            'collection': {'href': '/listings'}}
        assert links.request_links({links.REQUEST: {}}) == {
            'collection': {'href': '/purchase-requests'}}


def test_records_may_be_a_dict_or_a_list_or_empty():
    assert links.records({'a': 1, 'b': 2}) == [1, 2]
    assert links.records([1]) == [1]
    assert links.records(None) == []
