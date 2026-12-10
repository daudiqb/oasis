from http.client import (
    CREATED,
    BAD_REQUEST,
    FORBIDDEN,
    NOT_FOUND,
    OK,
    SERVICE_UNAVAILABLE,
    UNAUTHORIZED,
)

from unittest.mock import patch

import pytest

import server.endpoints as ep

TEST_CLIENT = ep.app.test_client()


def without_links(resp):
    """The JSON body minus the HATEOAS `_links` (tested in test_links.py)."""
    body = resp.get_json()
    body.pop('_links', None)
    return body


@pytest.fixture(autouse=True)
def mock_database_connection():
    with patch('data.db_connect.connect_db'):
        yield


def test_hello():
    resp = TEST_CLIENT.get(ep.HELLO_EP)
    resp_json = resp.get_json()
    assert ep.HELLO_RESP in resp_json


def test_get_states():
    resp = TEST_CLIENT.get(ep.STATES_EP)
    assert resp.status_code == OK
    resp_json = resp.get_json()
    assert ep.STATES_RESP in resp_json
    assert isinstance(resp_json[ep.STATES_RESP], dict)


@patch('data.db_connect.is_db_up', return_value=False, autospec=True)
def test_get_states_db_unavailable(mock_is_db_up):
    resp = TEST_CLIENT.get(ep.STATES_EP)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.sqry.read_one',
       return_value={'name': 'Alabama', 'capital': 'Montgomery'},
       autospec=True)
@patch('server.endpoints.sqry.exists', return_value=True, autospec=True)
def test_get_state(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.STATES_EP}/AL')
    assert resp.status_code == OK
    assert without_links(resp) == {ep.STATE_RESP: mock_read_one.return_value}
    mock_exists.assert_called_once_with('AL')
    mock_read_one.assert_called_once_with('AL')


@patch('server.endpoints.sqry.read_one', autospec=True)
@patch('server.endpoints.sqry.exists', return_value=False, autospec=True)
def test_get_state_not_found(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.STATES_EP}/ZZ')
    assert resp.status_code == NOT_FOUND
    mock_exists.assert_called_once_with('ZZ')
    mock_read_one.assert_not_called()


@patch('server.endpoints.sqry.read_one', autospec=True)
@patch('server.endpoints.sqry.exists', return_value=None, autospec=True)
def test_get_state_db_unavailable(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.STATES_EP}/AL')
    assert resp.status_code == SERVICE_UNAVAILABLE
    mock_read_one.assert_not_called()


@patch('server.endpoints.sqry.read_one', return_value=None, autospec=True)
@patch('server.endpoints.sqry.exists', return_value=True, autospec=True)
def test_get_state_db_unavailable_during_read(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.STATES_EP}/AL')
    assert resp.status_code == SERVICE_UNAVAILABLE
    mock_read_one.assert_called_once_with('AL')


@patch('server.endpoints.cqry.read',
       return_value=[{'name': 'Brooklyn', 'state_code': 'NY'}],
       autospec=True)
def test_get_cities(mock_read):
    resp = TEST_CLIENT.get(ep.CITIES_EP)
    assert resp.status_code == OK
    assert without_links(resp) == {ep.CITIES_RESP: mock_read.return_value}
    mock_read.assert_called_once_with(state_code=None)


@patch('server.endpoints.cqry.read',
       return_value=[{'name': 'Brooklyn', 'state_code': 'NY'}],
       autospec=True)
def test_get_cities_by_state(mock_read):
    resp = TEST_CLIENT.get(f'{ep.CITIES_EP}?{ep.CITY_STATE_ARG}=NY')
    assert resp.status_code == OK
    mock_read.assert_called_once_with(state_code='NY')


@patch('server.endpoints.cqry.read', return_value=None, autospec=True)
def test_get_cities_db_unavailable(mock_read):
    resp = TEST_CLIENT.get(ep.CITIES_EP)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('data.db_connect.is_db_up', return_value=False, autospec=True)
def test_get_city_fields_without_database(mock_is_db_up):
    resp = TEST_CLIENT.get(ep.CITY_FIELDS_EP)
    assert resp.status_code == OK
    assert resp.get_json() == {ep.CITY_FIELDS_RESP: ep.cflds.get_flds()}


NEAR_QUERY = f'{ep.CITIES_NEAR_EP}?lat=40.7&lng=-74.0&miles=5'


@patch('server.endpoints.cqry.read_near', return_value=[{'name': 'Hoboken'}],
       autospec=True)
def test_get_cities_near(mock_near):
    resp = TEST_CLIENT.get(NEAR_QUERY)
    assert resp.status_code == OK
    assert without_links(resp) == {ep.CITIES_RESP: mock_near.return_value}
    mock_near.assert_called_once_with(40.7, -74.0, 5.0)


@patch('server.endpoints.cqry.read_near', side_effect=ValueError('bad'),
       autospec=True)
def test_get_cities_near_invalid(mock_near):
    resp = TEST_CLIENT.get(ep.CITIES_NEAR_EP)
    assert resp.status_code == BAD_REQUEST
    mock_near.assert_called_once_with(None, None, None)


@patch('server.endpoints.cqry.read_near', return_value=None, autospec=True)
def test_get_cities_near_db_unavailable(mock_near):
    resp = TEST_CLIENT.get(NEAR_QUERY)
    assert resp.status_code == SERVICE_UNAVAILABLE


CITY_HEADERS = {ep.USER_EMAIL_HEADER: 'ejc369@nyu.edu'}
NEW_CITY = {'name': 'Hoboken', 'state_code': 'NJ',
            'latitude': 40.744, 'longitude': -74.0324}


@patch('server.endpoints.cqry.create', return_value=NEW_CITY, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_city(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.CITIES_EP, headers=CITY_HEADERS, json=NEW_CITY)
    assert resp.status_code == CREATED
    assert resp.get_json()[ep.CITY_RESP] == NEW_CITY
    mock_allow.assert_called_once_with(ep.sec.CITIES, ep.sec.CREATE,
                                       'ejc369@nyu.edu')
    mock_create.assert_called_once_with('Hoboken', 'NJ', 40.744, -74.0324)


@patch('server.endpoints.cqry.create', autospec=True)
def test_post_city_missing_header(mock_create):
    resp = TEST_CLIENT.post(ep.CITIES_EP, json=NEW_CITY)
    assert resp.status_code == UNAUTHORIZED
    mock_create.assert_not_called()


@patch('server.endpoints.cqry.create', autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=False, autospec=True)
def test_post_city_denied(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.CITIES_EP, headers=CITY_HEADERS, json=NEW_CITY)
    assert resp.status_code == FORBIDDEN
    mock_create.assert_not_called()


@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_city_not_json(mock_allow):
    resp = TEST_CLIENT.post(ep.CITIES_EP, headers=CITY_HEADERS, json=[])
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.cqry.create', side_effect=ValueError('bad city'),
       autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_city_invalid(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.CITIES_EP, headers=CITY_HEADERS, json=NEW_CITY)
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.cqry.create', return_value=None, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_city_db_unavailable(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.CITIES_EP, headers=CITY_HEADERS, json=NEW_CITY)
    assert resp.status_code == SERVICE_UNAVAILABLE


FAKE_PR = {'request_id': 'abc', 'listing_id': 'L1', 'buyer_id': 'b1',
           'seller_id': 's1', 'message': '', 'status': 'pending'}
AS_BUYER = {'X-User-Email': 'b1'}
AS_SELLER = {'X-User-Email': 's1'}
FAKE_LISTING = {'listing_id': 'L1', 'seller_id': 's1'}


@patch('server.endpoints.prqry.read', return_value=[FAKE_PR], autospec=True)
def test_get_purchase_requests(mock_read):
    resp = TEST_CLIENT.get(f'{ep.PURCHASE_REQUESTS_EP}?buyer_id=b1',
                           headers=AS_BUYER)
    assert resp.status_code == OK
    assert resp.get_json()[ep.PURCHASE_REQUESTS_RESP] == [FAKE_PR]
    mock_read.assert_called_once_with(buyer_id='b1', seller_id=None,
                                      status=None, listing_id=None)


@patch('server.endpoints.prqry.read', return_value=None, autospec=True)
def test_get_purchase_requests_db_unavailable(mock_read):
    resp = TEST_CLIENT.get(ep.PURCHASE_REQUESTS_EP, headers=AS_BUYER)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.lqry.read_one', return_value=FAKE_LISTING,
       autospec=True)
@patch('server.endpoints.lqry.exists', return_value=True, autospec=True)
@patch('server.endpoints.prqry.create', return_value=FAKE_PR, autospec=True)
def test_post_purchase_request(mock_create, mock_listing_exists,
                               mock_listing):
    body = {'listing_id': 'L1', 'buyer_id': 'b1', 'seller_id': 's1'}
    resp = TEST_CLIENT.post(ep.PURCHASE_REQUESTS_EP, json=body,
                            headers=AS_BUYER)
    assert resp.status_code == CREATED
    assert resp.get_json()[ep.PURCHASE_REQUEST_RESP] == FAKE_PR


@patch('server.endpoints.prqry.create', side_effect=ValueError('bad'),
       autospec=True)
def test_post_purchase_request_invalid(mock_create):
    resp = TEST_CLIENT.post(ep.PURCHASE_REQUESTS_EP, json={},
                            headers=AS_BUYER)
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.prqry.create', return_value=None, autospec=True)
def test_post_purchase_request_db_unavailable(mock_create):
    resp = TEST_CLIENT.post(ep.PURCHASE_REQUESTS_EP, json={},
                            headers=AS_BUYER)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.lqry.update', autospec=True)
@patch('server.endpoints.prqry.update_status',
       return_value={**FAKE_PR, 'status': 'accepted'}, autospec=True)
@patch('server.endpoints.prqry.read_one', return_value=FAKE_PR, autospec=True)
@patch('server.endpoints.prqry.exists', return_value=True, autospec=True)
def test_patch_purchase_request(mock_exists, mock_read_one, mock_update,
                                mock_listing_update):
    resp = TEST_CLIENT.patch(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                             json={'status': 'accepted'}, headers=AS_SELLER)
    assert resp.status_code == OK
    assert resp.get_json()[ep.PURCHASE_REQUEST_RESP]['status'] == 'accepted'


@patch('server.endpoints.prqry.exists', return_value=False, autospec=True)
def test_patch_purchase_request_not_found(mock_exists):
    resp = TEST_CLIENT.patch(f'{ep.PURCHASE_REQUESTS_EP}/nope',
                             json={'status': 'accepted'}, headers=AS_SELLER)
    assert resp.status_code == NOT_FOUND


@patch('server.endpoints.prqry.update_status', side_effect=ValueError('bad'),
       autospec=True)
@patch('server.endpoints.prqry.read_one', return_value=FAKE_PR, autospec=True)
@patch('server.endpoints.prqry.exists', return_value=True, autospec=True)
def test_patch_purchase_request_invalid(mock_exists, mock_read_one,
                                        mock_update):
    resp = TEST_CLIENT.patch(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                             json={'status': 'banana'}, headers=AS_SELLER)
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.prqry.exists', return_value=None, autospec=True)
def test_patch_purchase_request_db_unavailable(mock_exists):
    resp = TEST_CLIENT.patch(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                             json={'status': 'accepted'}, headers=AS_SELLER)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.cqry.read_one',
       return_value={'name': 'Brooklyn', 'state_code': 'NY'},
       autospec=True)
@patch('server.endpoints.cqry.exists', return_value=True, autospec=True)
def test_get_city(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.CITIES_EP}/NY/Brooklyn')
    assert resp.status_code == OK
    assert without_links(resp) == {ep.CITY_RESP: mock_read_one.return_value}
    mock_exists.assert_called_once_with('Brooklyn', 'NY')


@patch('server.endpoints.cqry.read_one', autospec=True)
@patch('server.endpoints.cqry.exists', return_value=False, autospec=True)
def test_get_city_not_found(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.CITIES_EP}/NY/Nowhere')
    assert resp.status_code == NOT_FOUND
    mock_read_one.assert_not_called()


@patch('server.endpoints.cqry.read_one', autospec=True)
@patch('server.endpoints.cqry.exists', return_value=None, autospec=True)
def test_get_city_db_unavailable(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.CITIES_EP}/NY/Brooklyn')
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.cqry.read_one', return_value=None, autospec=True)
@patch('server.endpoints.cqry.exists', return_value=True, autospec=True)
def test_get_city_db_unavailable_during_read(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.CITIES_EP}/NY/Brooklyn')
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.cqry.delete', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_delete_city(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.CITIES_EP}/NY/Brooklyn',
                              headers=CITY_HEADERS)
    assert resp.status_code == OK
    mock_allow.assert_called_once_with(ep.sec.CITIES, ep.sec.DELETE,
                                       'ejc369@nyu.edu')
    mock_delete.assert_called_once_with('Brooklyn', 'NY')


@patch('server.endpoints.cqry.delete', autospec=True)
def test_delete_city_missing_header(mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.CITIES_EP}/NY/Brooklyn')
    assert resp.status_code == UNAUTHORIZED
    mock_delete.assert_not_called()


@patch('server.endpoints.cqry.delete', autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=False, autospec=True)
def test_delete_city_denied(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.CITIES_EP}/NY/Brooklyn',
                              headers=CITY_HEADERS)
    assert resp.status_code == FORBIDDEN
    mock_delete.assert_not_called()


@patch('server.endpoints.cqry.delete', return_value=False, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_delete_city_not_found(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.CITIES_EP}/NY/Nowhere',
                              headers=CITY_HEADERS)
    assert resp.status_code == NOT_FOUND


@patch('server.endpoints.cqry.delete', return_value=None, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_delete_city_db_unavailable(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.CITIES_EP}/NY/Brooklyn',
                              headers=CITY_HEADERS)
    assert resp.status_code == SERVICE_UNAVAILABLE


BROOKLYN_URL = f'{ep.CITIES_EP}/NY/Brooklyn'
UPDATED_BROOKLYN = {'name': 'Brooklyn', 'state_code': 'NY',
                    'latitude': 41.0, 'longitude': -73.9442}


@patch('server.endpoints.cqry.update', return_value=UPDATED_BROOKLYN,
       autospec=True)
@patch('server.endpoints.cqry.exists', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_put_city(mock_allow, mock_exists, mock_update):
    resp = TEST_CLIENT.put(BROOKLYN_URL, headers=CITY_HEADERS,
                           json={'latitude': 41.0})
    assert resp.status_code == OK
    assert resp.get_json()[ep.CITY_RESP] == UPDATED_BROOKLYN
    mock_allow.assert_called_once_with(ep.sec.CITIES, ep.sec.UPDATE,
                                       'ejc369@nyu.edu')
    mock_update.assert_called_once_with('Brooklyn', 'NY', latitude=41.0)


@patch('server.endpoints.cqry.update', autospec=True)
def test_put_city_missing_header(mock_update):
    resp = TEST_CLIENT.put(BROOKLYN_URL, json={'latitude': 41.0})
    assert resp.status_code == UNAUTHORIZED
    mock_update.assert_not_called()


@patch('server.endpoints.cqry.update', autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=False, autospec=True)
def test_put_city_denied(mock_allow, mock_update):
    resp = TEST_CLIENT.put(BROOKLYN_URL, headers=CITY_HEADERS,
                           json={'latitude': 41.0})
    assert resp.status_code == FORBIDDEN
    mock_update.assert_not_called()


@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_put_city_not_json(mock_allow):
    resp = TEST_CLIENT.put(BROOKLYN_URL, headers=CITY_HEADERS, json=[])
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.cqry.update', autospec=True)
@patch('server.endpoints.cqry.exists', return_value=False, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_put_city_not_found(mock_allow, mock_exists, mock_update):
    resp = TEST_CLIENT.put(f'{ep.CITIES_EP}/NY/Nowhere',
                           headers=CITY_HEADERS, json={'latitude': 41.0})
    assert resp.status_code == NOT_FOUND
    mock_update.assert_not_called()


@patch('server.endpoints.cqry.update', side_effect=ValueError('bad city'),
       autospec=True)
@patch('server.endpoints.cqry.exists', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_put_city_invalid(mock_allow, mock_exists, mock_update):
    resp = TEST_CLIENT.put(BROOKLYN_URL, headers=CITY_HEADERS,
                           json={'name': 'Queens'})
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.cqry.exists', return_value=None, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_put_city_db_unavailable(mock_allow, mock_exists):
    resp = TEST_CLIENT.put(BROOKLYN_URL, headers=CITY_HEADERS,
                           json={'latitude': 41.0})
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.cqry.update', return_value=None, autospec=True)
@patch('server.endpoints.cqry.exists', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_put_city_db_unavailable_during_update(mock_allow, mock_exists,
                                               mock_update):
    resp = TEST_CLIENT.put(BROOKLYN_URL, headers=CITY_HEADERS,
                           json={'latitude': 41.0})
    assert resp.status_code == SERVICE_UNAVAILABLE


FAKE_LISTING = {'listing_id': 'L1', 'title': 'Desk Lamp', 'description': '',
                'price': 15.5, 'city': 'Brooklyn', 'state_code': 'NY',
                'seller_id': 'seller1', 'status': 'available'}


@patch('server.endpoints.lqry.read', return_value=[FAKE_LISTING],
       autospec=True)
def test_get_listings(mock_read):
    resp = TEST_CLIENT.get(ep.LISTINGS_EP)
    assert resp.status_code == OK
    assert resp.get_json()[ep.LISTINGS_RESP] == [FAKE_LISTING]
    mock_read.assert_called_once_with(city=None, state_code=None,
                                      search=None)


@patch('server.endpoints.lqry.read', return_value=[FAKE_LISTING],
       autospec=True)
def test_get_listings_filtered(mock_read):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_EP}?city=Brooklyn&state=NY'
                           '&search=desk')
    assert resp.status_code == OK
    mock_read.assert_called_once_with(city='Brooklyn', state_code='NY',
                                      search='desk')


@patch('server.endpoints.lqry.read', return_value=None, autospec=True)
def test_get_listings_db_unavailable(mock_read):
    resp = TEST_CLIENT.get(ep.LISTINGS_EP)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.lqry.read_near', return_value=[FAKE_LISTING],
       autospec=True)
def test_get_listings_near(mock_near):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_NEAR_EP}?lat=40.7&lng=-74.0'
                           '&miles=5')
    assert resp.status_code == OK
    assert without_links(resp) == {ep.LISTINGS_RESP: [FAKE_LISTING]}
    mock_near.assert_called_once_with(40.7, -74.0, 5.0)


@patch('server.endpoints.lqry.read_near', side_effect=ValueError('bad'),
       autospec=True)
def test_get_listings_near_invalid(mock_near):
    resp = TEST_CLIENT.get(ep.LISTINGS_NEAR_EP)
    assert resp.status_code == BAD_REQUEST
    mock_near.assert_called_once_with(None, None, None)


@patch('server.endpoints.lqry.read_near', side_effect=ValueError('bad'),
       autospec=True)
def test_get_listings_near_not_a_number(mock_near):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_NEAR_EP}?lat=abc&lng=-74&miles=5')
    assert resp.status_code == BAD_REQUEST
    mock_near.assert_called_once_with(None, -74.0, 5.0)


@patch('server.endpoints.lqry.read_near', return_value=None, autospec=True)
def test_get_listings_near_db_unavailable(mock_near):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_NEAR_EP}?lat=40&lng=-74&miles=5')
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.lqry.exists', autospec=True)
@patch('server.endpoints.lqry.read_near', return_value=[], autospec=True)
def test_near_route_is_not_mistaken_for_a_listing_id(mock_near, mock_exists):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_NEAR_EP}?lat=40&lng=-74&miles=5')
    assert resp.status_code == OK
    mock_exists.assert_not_called()


LISTING_HEADERS = {ep.USER_EMAIL_HEADER: 'ejc369@nyu.edu'}
NEW_LISTING = {'title': 'Desk Lamp', 'price': 15.5, 'city': 'Brooklyn',
               'state_code': 'NY', 'seller_id': 'seller1',
               'description': 'Barely used'}


@patch('server.endpoints.lqry.create', return_value=FAKE_LISTING,
       autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_listing(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.LISTINGS_EP, headers=LISTING_HEADERS,
                            json=NEW_LISTING)
    assert resp.status_code == CREATED
    assert resp.get_json()[ep.LISTING_RESP] == FAKE_LISTING
    mock_allow.assert_called_once_with(ep.sec.LISTINGS, ep.sec.CREATE,
                                       'ejc369@nyu.edu')
    mock_create.assert_called_once_with('Desk Lamp', 15.5, 'Brooklyn', 'NY',
                                        'seller1', 'Barely used')


@patch('server.endpoints.lqry.create', autospec=True)
def test_post_listing_missing_header(mock_create):
    resp = TEST_CLIENT.post(ep.LISTINGS_EP, json=NEW_LISTING)
    assert resp.status_code == UNAUTHORIZED
    mock_create.assert_not_called()


@patch('server.endpoints.lqry.create', autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=False, autospec=True)
def test_post_listing_denied(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.LISTINGS_EP, headers=LISTING_HEADERS,
                            json=NEW_LISTING)
    assert resp.status_code == FORBIDDEN
    mock_create.assert_not_called()


@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_listing_not_json(mock_allow):
    resp = TEST_CLIENT.post(ep.LISTINGS_EP, headers=LISTING_HEADERS, json=[])
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.lqry.create', side_effect=ValueError('bad listing'),
       autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_listing_invalid(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.LISTINGS_EP, headers=LISTING_HEADERS,
                            json=NEW_LISTING)
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.lqry.create', return_value=None, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_post_listing_db_unavailable(mock_allow, mock_create):
    resp = TEST_CLIENT.post(ep.LISTINGS_EP, headers=LISTING_HEADERS,
                            json=NEW_LISTING)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.lqry.read_one', return_value=FAKE_LISTING,
       autospec=True)
@patch('server.endpoints.lqry.exists', return_value=True, autospec=True)
def test_get_listing(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_EP}/L1')
    assert resp.status_code == OK
    assert without_links(resp) == {ep.LISTING_RESP: FAKE_LISTING}
    mock_exists.assert_called_once_with('L1')
    mock_read_one.assert_called_once_with('L1')


@patch('server.endpoints.lqry.read_one', autospec=True)
@patch('server.endpoints.lqry.exists', return_value=False, autospec=True)
def test_get_listing_not_found(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_EP}/nope')
    assert resp.status_code == NOT_FOUND
    mock_read_one.assert_not_called()


@patch('server.endpoints.lqry.read_one', autospec=True)
@patch('server.endpoints.lqry.exists', return_value=None, autospec=True)
def test_get_listing_db_unavailable(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_EP}/L1')
    assert resp.status_code == SERVICE_UNAVAILABLE
    mock_read_one.assert_not_called()


@patch('server.endpoints.lqry.read_one', return_value=None, autospec=True)
@patch('server.endpoints.lqry.exists', return_value=True, autospec=True)
def test_get_listing_db_unavailable_during_read(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.LISTINGS_EP}/L1')
    assert resp.status_code == SERVICE_UNAVAILABLE
    mock_read_one.assert_called_once_with('L1')


UPDATED_LISTING = {**FAKE_LISTING, 'price': 20.0, 'status': 'sold'}


@patch('server.endpoints.lqry.update', return_value=UPDATED_LISTING,
       autospec=True)
@patch('server.endpoints.lqry.exists', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_patch_listing(mock_allow, mock_exists, mock_update):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS,
                             json={'price': 20.0, 'status': 'sold'})
    assert resp.status_code == OK
    assert resp.get_json()[ep.LISTING_RESP] == UPDATED_LISTING
    mock_allow.assert_called_once_with(ep.sec.LISTINGS, ep.sec.UPDATE,
                                       'ejc369@nyu.edu')
    mock_update.assert_called_once_with('L1', price=20.0, status='sold')


@patch('server.endpoints.lqry.update', autospec=True)
def test_patch_listing_missing_header(mock_update):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/L1', json={'price': 20.0})
    assert resp.status_code == UNAUTHORIZED
    mock_update.assert_not_called()


@patch('server.endpoints.lqry.update', autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=False, autospec=True)
def test_patch_listing_denied(mock_allow, mock_update):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS,
                             json={'price': 20.0})
    assert resp.status_code == FORBIDDEN
    mock_update.assert_not_called()


@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_patch_listing_not_json(mock_allow):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS,
                             json=[])
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.lqry.update', autospec=True)
@patch('server.endpoints.lqry.exists', return_value=False, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_patch_listing_not_found(mock_allow, mock_exists, mock_update):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/nope', headers=LISTING_HEADERS,
                             json={'price': 20.0})
    assert resp.status_code == NOT_FOUND
    mock_update.assert_not_called()


@patch('server.endpoints.lqry.update', side_effect=ValueError('bad field'),
       autospec=True)
@patch('server.endpoints.lqry.exists', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_patch_listing_invalid(mock_allow, mock_exists, mock_update):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS,
                             json={'seller_id': 'someone_else'})
    assert resp.status_code == BAD_REQUEST


@patch('server.endpoints.lqry.exists', return_value=None, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_patch_listing_db_unavailable(mock_allow, mock_exists):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS,
                             json={'price': 20.0})
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.lqry.delete', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_delete_listing(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS)
    assert resp.status_code == OK
    mock_allow.assert_called_once_with(ep.sec.LISTINGS, ep.sec.DELETE,
                                       'ejc369@nyu.edu')
    mock_delete.assert_called_once_with('L1')


@patch('server.endpoints.lqry.delete', autospec=True)
def test_delete_listing_missing_header(mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.LISTINGS_EP}/L1')
    assert resp.status_code == UNAUTHORIZED
    mock_delete.assert_not_called()


@patch('server.endpoints.lqry.delete', autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=False, autospec=True)
def test_delete_listing_denied(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS)
    assert resp.status_code == FORBIDDEN
    mock_delete.assert_not_called()


@patch('server.endpoints.lqry.delete', return_value=False, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_delete_listing_not_found(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.LISTINGS_EP}/nope',
                              headers=LISTING_HEADERS)
    assert resp.status_code == NOT_FOUND


@patch('server.endpoints.lqry.delete', return_value=None, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_delete_listing_db_unavailable(mock_allow, mock_delete):
    resp = TEST_CLIENT.delete(f'{ep.LISTINGS_EP}/L1', headers=LISTING_HEADERS)
    assert resp.status_code == SERVICE_UNAVAILABLE


STATE_HEADERS = {ep.USER_EMAIL_HEADER: 'ejc369@nyu.edu'}


def test_post_state(state_store):
    with patch.dict(state_store, {}, clear=True):
        with patch('server.endpoints.sec.is_permitted',
                   return_value=True) as allow:
            resp = TEST_CLIENT.post(ep.STATES_EP, headers=STATE_HEADERS,
                                    json={'state_code': 'TS', 'name': 'Test'})
        assert resp.status_code == CREATED
        assert resp.get_json()[ep.STATE_RESP] == {
            'name': 'Test', 'population': 0, 'capital': '',
            'area_sq_miles': 0.0, 'latitude': None, 'longitude': None}
        allow.assert_called_once_with('states', 'create', 'ejc369@nyu.edu')
        assert TEST_CLIENT.get(f'{ep.STATES_EP}/TS').status_code == OK


def test_post_state_all_fields(state_store):
    with patch.dict(state_store, {}, clear=True):
        resp = TEST_CLIENT.post(ep.STATES_EP, headers=STATE_HEADERS,
                                json=ep.sqry.TEST_STATE)
        assert resp.status_code == CREATED
        expected = dict(ep.sqry.TEST_STATE)
        expected.pop('state_code')
        assert resp.get_json()[ep.STATE_RESP] == expected


def test_post_state_missing_header():
    for headers in ({}, {ep.USER_EMAIL_HEADER: '   '}):
        with patch('server.endpoints.sqry.create') as create:
            with patch('server.endpoints.sec.is_permitted') as allow:
                resp = TEST_CLIENT.post(ep.STATES_EP, headers=headers, json={})
        assert resp.status_code == 401
        allow.assert_not_called()
        create.assert_not_called()


def test_post_state_denied():
    with patch('server.endpoints.sqry.create') as create:
        resp = TEST_CLIENT.post(ep.STATES_EP,
                                headers={ep.USER_EMAIL_HEADER:
                                         'other@nyu.edu'},
                                json={'state_code': 'TS', 'name': 'Test'})
    assert resp.status_code == 403
    create.assert_not_called()


def test_post_state_invalid():
    bodies = [None, [], 'state', {}, {'state_code': 'TS'},
              {'state_code': 'TOO', 'name': 'Test'},
              {'state_code': 'TS', 'name': ' '},
              {'state_code': 'TS', 'name': 'Test', 'population': -1},
              {'state_code': 'AL', 'name': 'Duplicate'}]
    for body in bodies:
        resp = TEST_CLIENT.post(ep.STATES_EP, headers=STATE_HEADERS, json=body)
        assert resp.status_code == BAD_REQUEST


@patch('data.db_connect.is_db_up', return_value=False)
def test_post_state_db_unavailable(mock_db):
    resp = TEST_CLIENT.post(ep.STATES_EP, headers=STATE_HEADERS,
                            json={'state_code': 'TS', 'name': 'Test'})
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.sqry.update',
       return_value={'name': 'Updated'}, autospec=True)
@patch('server.endpoints.sqry.exists', return_value=True, autospec=True)
@patch('server.endpoints.sec.is_permitted', return_value=True, autospec=True)
def test_put_state_uses_update(mock_allow, mock_exists, mock_update):
    resp = TEST_CLIENT.put(f'{ep.STATES_EP}/AL', headers=STATE_HEADERS,
                           json={'name': 'Updated'})
    assert resp.status_code == OK
    assert without_links(resp) == {ep.MESSAGE: 'State updated.',
                                   ep.STATE_RESP: mock_update.return_value}
    mock_allow.assert_called_once_with('states', 'update', 'ejc369@nyu.edu')
    mock_exists.assert_called_once_with('AL')
    mock_update.assert_called_once_with('AL', name='Updated')


def test_put_state_partial_and_empty(state_store):
    original = state_store['AL'].copy()
    with patch.dict(state_store, {'AL': original}, clear=True):
        updates = ({'population': 0}, {}, {'latitude': 32.0},
                   {'longitude': -86.0},
                   {'capital': '', 'area_sq_miles': 12.5, 'name': 'Updated'})
        for changes in updates:
            expected = {**state_store['AL'], **changes}
            resp = TEST_CLIENT.put(f'{ep.STATES_EP}/AL',
                                   headers=STATE_HEADERS, json=changes)
            assert resp.status_code == OK
            assert resp.get_json()[ep.STATE_RESP] == expected
            assert without_links(TEST_CLIENT.get(
                f'{ep.STATES_EP}/AL')) == {ep.STATE_RESP: expected}


def test_put_state_invalid_body(state_store):
    original = state_store['AL'].copy()
    for body in (None, [], 'state', {'state_code': 'NY'},
                 {'state_code': 'AL'}, {'unknown': 1}, {'name': ''},
                 {'name': 'Updated', 'population': -1},
                 {'latitude': True}, {'longitude': 181}):
        resp = TEST_CLIENT.put(f'{ep.STATES_EP}/AL', headers=STATE_HEADERS,
                               json=body)
        assert resp.status_code == BAD_REQUEST
        assert state_store['AL'] == original
    resp = TEST_CLIENT.put(f'{ep.STATES_EP}/AL', headers=STATE_HEADERS,
                           data='{broken', content_type='application/json')
    assert resp.status_code == BAD_REQUEST


def test_put_state_missing_or_denied_header():
    for headers, status in (({}, 401),
                            ({ep.USER_EMAIL_HEADER: '  '}, 401),
                            ({ep.USER_EMAIL_HEADER: 'other@nyu.edu'}, 403)):
        with patch('server.endpoints.sqry.update') as update:
            resp = TEST_CLIENT.put(f'{ep.STATES_EP}/AL', headers=headers,
                                   json={'name': 'Updated'})
        assert resp.status_code == status
        update.assert_not_called()


@patch('server.endpoints.sqry.update', autospec=True)
def test_put_state_not_found(mock_update):
    resp = TEST_CLIENT.put(f'{ep.STATES_EP}/ZZ', headers=STATE_HEADERS,
                           json={'name': 'Missing'})
    assert resp.status_code == NOT_FOUND
    mock_update.assert_not_called()


@patch('data.db_connect.is_db_up', return_value=False)
@patch('server.endpoints.sqry.update', autospec=True)
def test_put_state_db_unavailable(mock_update, mock_db):
    resp = TEST_CLIENT.put(f'{ep.STATES_EP}/AL',
                           headers=STATE_HEADERS, json={})
    assert resp.status_code == SERVICE_UNAVAILABLE
    mock_update.assert_not_called()


@patch('server.endpoints.sqry.update', return_value=None, autospec=True)
@patch('server.endpoints.sqry.exists', return_value=True, autospec=True)
def test_put_state_db_unavailable_during_update(mock_exists, mock_update):
    resp = TEST_CLIENT.put(f'{ep.STATES_EP}/AL',
                           headers=STATE_HEADERS, json={})
    assert resp.status_code == SERVICE_UNAVAILABLE
    mock_update.assert_called_once_with('AL')


@patch('server.endpoints.prqry.read_one', return_value=FAKE_PR, autospec=True)
@patch('server.endpoints.prqry.exists', return_value=True, autospec=True)
def test_get_purchase_request(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                           headers=AS_BUYER)
    assert resp.status_code == OK
    assert resp.get_json()[ep.PURCHASE_REQUEST_RESP] == FAKE_PR
    mock_read_one.assert_called_once_with('abc')


@patch('server.endpoints.prqry.exists', return_value=False, autospec=True)
def test_get_purchase_request_not_found(mock_exists):
    resp = TEST_CLIENT.get(f'{ep.PURCHASE_REQUESTS_EP}/nope',
                           headers=AS_BUYER)
    assert resp.status_code == NOT_FOUND


@patch('server.endpoints.prqry.exists', return_value=None, autospec=True)
def test_get_purchase_request_db_unavailable(mock_exists):
    resp = TEST_CLIENT.get(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                           headers=AS_BUYER)
    assert resp.status_code == SERVICE_UNAVAILABLE


def test_delete_state(state_store):
    with patch.dict(state_store, {'TS': {'name': 'Test'}},
                    clear=True):
        with patch('server.endpoints.sec.is_permitted',
                   return_value=True) as allow:
            resp = TEST_CLIENT.delete(f'{ep.STATES_EP}/TS',
                                      headers=STATE_HEADERS)
        assert resp.status_code == OK
        assert resp.get_json() == {ep.MESSAGE: 'State deleted.'}
        allow.assert_called_once_with('states', 'delete', 'ejc369@nyu.edu')
        assert TEST_CLIENT.get(f'{ep.STATES_EP}/TS').status_code == NOT_FOUND


@patch('states.query.cqry.read', return_value=[{'state_code': 'NY'}])
def test_delete_state_with_cities(mock_read, state_store):
    with patch.dict(state_store, {'NY': {'name': 'New York'}},
                    clear=True):
        resp = TEST_CLIENT.delete(f'{ep.STATES_EP}/NY', headers=STATE_HEADERS)
        assert resp.status_code == BAD_REQUEST
        assert 'still has cities' in resp.get_json()['message']
        assert state_store['NY'] == {'name': 'New York'}


def test_delete_state_missing_or_denied_header():
    for headers, status in (({}, UNAUTHORIZED),
                            ({ep.USER_EMAIL_HEADER: '  '}, UNAUTHORIZED),
                            ({ep.USER_EMAIL_HEADER: 'other@nyu.edu'},
                             FORBIDDEN)):
        with patch('server.endpoints.sqry.delete') as delete:
            resp = TEST_CLIENT.delete(f'{ep.STATES_EP}/AL', headers=headers)
        assert resp.status_code == status
        delete.assert_not_called()


def test_delete_state_not_found():
    resp = TEST_CLIENT.delete(f'{ep.STATES_EP}/ZZ', headers=STATE_HEADERS)
    assert resp.status_code == NOT_FOUND


def test_delete_state_invalid_code():
    resp = TEST_CLIENT.delete(f'{ep.STATES_EP}/TOO', headers=STATE_HEADERS)
    assert resp.status_code == BAD_REQUEST


@patch('data.db_connect.is_db_up', return_value=False)
def test_delete_state_database_down(mock_db, state_store):
    resp = TEST_CLIENT.delete(f'{ep.STATES_EP}/AL', headers=STATE_HEADERS)
    assert resp.status_code == SERVICE_UNAVAILABLE
    assert 'AL' in state_store


@patch('states.query.cqry.read', return_value=None)
def test_delete_state_city_query_unavailable(mock_read, state_store):
    resp = TEST_CLIENT.delete(f'{ep.STATES_EP}/AL', headers=STATE_HEADERS)
    assert resp.status_code == SERVICE_UNAVAILABLE
    assert 'AL' in state_store


pytestmark = pytest.mark.usefixtures("state_store")


@patch('server.endpoints.prqry.read', return_value=[FAKE_PR], autospec=True)
def test_get_purchase_requests_by_listing(mock_read):
    resp = TEST_CLIENT.get(
        f'{ep.PURCHASE_REQUESTS_EP}?listing_id=L1&status=pending',
        headers=AS_SELLER)
    assert resp.status_code == OK
    assert resp.get_json()[ep.PURCHASE_REQUESTS_RESP] == [FAKE_PR]
    mock_read.assert_called_once_with(buyer_id=None, seller_id=None,
                                      status='pending', listing_id='L1')


@patch('server.endpoints.prqry.create', return_value=FAKE_PR, autospec=True)
@patch('server.endpoints.lqry.exists', return_value=False, autospec=True)
def test_post_purchase_request_listing_not_found(mock_listing_exists,
                                                 mock_create):
    body = {'listing_id': 'nope', 'buyer_id': 'b1', 'seller_id': 's1'}
    resp = TEST_CLIENT.post(ep.PURCHASE_REQUESTS_EP, json=body,
                            headers=AS_BUYER)
    assert resp.status_code == NOT_FOUND
    mock_create.assert_not_called()


@patch('server.endpoints.lqry.exists', return_value=None, autospec=True)
def test_post_purchase_request_listing_db_unavailable(mock_listing_exists):
    body = {'listing_id': 'L1', 'buyer_id': 'b1', 'seller_id': 's1'}
    resp = TEST_CLIENT.post(ep.PURCHASE_REQUESTS_EP, json=body,
                            headers=AS_BUYER)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.lqry.update', autospec=True)
@patch('server.endpoints.prqry.update_status',
       return_value={**FAKE_PR, 'status': 'accepted'}, autospec=True)
@patch('server.endpoints.prqry.read_one', return_value=FAKE_PR, autospec=True)
@patch('server.endpoints.prqry.exists', return_value=True, autospec=True)
def test_accepting_puts_listing_on_hold(mock_exists, mock_read_one,
                                        mock_update, mock_listing_update):
    resp = TEST_CLIENT.patch(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                             json={'status': 'accepted'}, headers=AS_SELLER)
    assert resp.status_code == OK
    mock_listing_update.assert_called_once_with('L1', status='pending')


@patch('server.endpoints.lqry.update', autospec=True)
@patch('server.endpoints.prqry.update_status',
       return_value={**FAKE_PR, 'status': 'rejected'}, autospec=True)
@patch('server.endpoints.prqry.read_one', return_value=FAKE_PR, autospec=True)
@patch('server.endpoints.prqry.exists', return_value=True, autospec=True)
def test_rejecting_leaves_listing_alone(mock_exists, mock_read_one,
                                        mock_update, mock_listing_update):
    resp = TEST_CLIENT.patch(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                             json={'status': 'rejected'}, headers=AS_SELLER)
    assert resp.status_code == OK
    mock_listing_update.assert_not_called()


@patch('server.endpoints.lqry.update', side_effect=ValueError('gone'),
       autospec=True)
@patch('server.endpoints.prqry.update_status',
       return_value={**FAKE_PR, 'status': 'accepted'}, autospec=True)
@patch('server.endpoints.prqry.read_one', return_value=FAKE_PR, autospec=True)
@patch('server.endpoints.prqry.exists', return_value=True, autospec=True)
def test_accepting_when_listing_removed(mock_exists, mock_read_one,
                                        mock_update, mock_listing_update):
    resp = TEST_CLIENT.patch(f'{ep.PURCHASE_REQUESTS_EP}/abc',
                             json={'status': 'accepted'}, headers=AS_SELLER)
    assert resp.status_code == OK
    assert resp.get_json()[ep.PURCHASE_REQUEST_RESP]['status'] == 'accepted'


def test_get_state_fields_without_database():
    with patch('server.endpoints.sqry.read') as read_states, \
            patch('data.db_connect.is_db_up', return_value=False), \
            patch('data.db_connect.connect_db') as connect:
        resp = TEST_CLIENT.get(ep.STATE_FIELDS_EP)
    assert resp.status_code == OK
    assert resp.get_json() == {ep.STATE_FIELDS_RESP: ep.sflds.get_flds()}
    read_states.assert_not_called()
    connect.assert_not_called()


@pytest.fixture
def state_swagger():
    resp = TEST_CLIENT.get('/swagger.json')
    assert resp.status_code == OK
    return resp.get_json()


@pytest.mark.parametrize('path, method, success, model, errors', [
    ('/states', 'get', 200, 'StateListResponse', {503}),
    ('/states', 'post', 201, 'StateMessageResponse', {400, 401, 403, 503}),
    ('/states/fields', 'get', 200, 'StateFieldsResponse', set()),
    ('/states/{state_code}', 'get', 200, 'StateResponse', {404, 503}),
    ('/states/{state_code}', 'put', 200, 'StateMessageResponse',
     {400, 401, 403, 404, 503}),
    ('/states/{state_code}', 'delete', 200, 'StateDeleteResponse',
     {400, 401, 403, 404, 503}),
])
def test_state_swagger_responses(state_swagger, path, method, success, model,
                                 errors):
    operation = state_swagger['paths'][path][method]
    assert operation['summary']
    responses = operation['responses']
    assert set(responses) == {str(code) for code in errors | {success}}
    assert responses[str(success)]['schema'] == {
        '$ref': f'#/definitions/{model}',
    }
    for code in errors:
        assert responses[str(code)]['schema'] == {
            '$ref': '#/definitions/StateErrorResponse',
        }


def test_state_swagger_payload_shapes(state_swagger):
    definitions = state_swagger['definitions']
    state_ref = {'$ref': '#/definitions/State'}
    state_map = definitions['StateListResponse']['properties'][ep.STATES_RESP]
    assert state_map['type'] == 'object'
    assert state_map['additionalProperties'] == state_ref
    single = definitions['StateResponse']['properties']
    assert set(single) == {ep.STATE_RESP}
    assert single[ep.STATE_RESP]['allOf'] == [state_ref]
    assert set(definitions['StateMessageResponse']['properties']) == {
        ep.STATE_RESP, ep.MESSAGE,
    }
    assert set(definitions['StateDeleteResponse']['properties']) == {
        ep.MESSAGE,
    }
    fields = definitions['StateFieldDictionary']['properties']
    assert set(fields) == set(ep.sflds.get_fld_names())
    payload = definitions['State']['properties']
    assert set(payload) == set(ep.sflds.get_fld_names()) - {'state_code'}
    for model in ('State', 'CreateState', 'UpdateState'):
        properties = definitions[model]['properties']
        for field, limit in ep.sflds.COORDINATE_LIMITS.items():
            assert properties[field]['minimum'] == -limit
            assert properties[field]['maximum'] == limit
            assert properties[field]['x-nullable'] is True
