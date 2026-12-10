"""Purchase requests are private: who may send, see and change them."""
from http.client import BAD_REQUEST, CREATED, FORBIDDEN, OK, UNAUTHORIZED
from unittest.mock import patch

import pytest

import server.endpoints as ep

TEST_CLIENT = ep.app.test_client()
URL = ep.PURCHASE_REQUESTS_EP

REQ = {'request_id': 'abc', 'listing_id': 'L1', 'buyer_id': 'buyer@nyu.edu',
       'seller_id': 'seller@nyu.edu', 'message': '', 'status': 'pending'}
OTHER = {**REQ, 'request_id': 'xyz', 'buyer_id': 'x@nyu.edu',
         'seller_id': 'y@nyu.edu'}
LISTING = {'listing_id': 'L1', 'seller_id': 'seller@nyu.edu'}


def as_user(email):
    return {'X-User-Email': email}


BUYER = as_user('buyer@nyu.edu')
SELLER = as_user('seller@nyu.edu')
STRANGER = as_user('stranger@nyu.edu')


@pytest.fixture(autouse=True)
def mock_database_connection():
    with patch('data.db_connect.connect_db'):
        yield


@pytest.fixture
def db():
    """A request in the DB that exists, and a listing for it."""
    with patch('server.endpoints.prqry.exists', return_value=True), \
            patch('server.endpoints.prqry.read_one', return_value=REQ), \
            patch('server.endpoints.prqry.read',
                  return_value=[REQ, OTHER]), \
            patch('server.endpoints.prqry.create', return_value=REQ) \
            as create, \
            patch('server.endpoints.prqry.update_status',
                  return_value={**REQ, 'status': 'accepted'}) as update, \
            patch('server.endpoints.lqry.exists', return_value=True), \
            patch('server.endpoints.lqry.read_one', return_value=LISTING), \
            patch('server.endpoints.lqry.update') as listing_update:
        yield {'create': create, 'update': update,
               'listing_update': listing_update}


CALLS = [
    ('get', URL, None),
    ('post', URL, {'listing_id': 'L1', 'buyer_id': 'buyer@nyu.edu',
                   'seller_id': 'seller@nyu.edu'}),
    ('get', f'{URL}/abc', None),
    ('patch', f'{URL}/abc', {'status': 'cancelled'}),
]


@pytest.mark.parametrize('method, url, body', CALLS)
def test_header_is_required(db, method, url, body):
    resp = getattr(TEST_CLIENT, method)(url, json=body)
    assert resp.status_code == UNAUTHORIZED
    resp = getattr(TEST_CLIENT, method)(url, json=body,
                                        headers={'X-User-Email': '  '})
    assert resp.status_code == UNAUTHORIZED
    db['create'].assert_not_called()
    db['update'].assert_not_called()


def test_data_dictionary_stays_public():
    assert TEST_CLIENT.get(f'{URL}/fields').status_code == OK


def test_list_shows_only_your_requests(db):
    resp = TEST_CLIENT.get(URL, headers=BUYER)
    assert resp.get_json()[ep.PURCHASE_REQUESTS_RESP] == [REQ]
    resp = TEST_CLIENT.get(URL, headers=SELLER)
    assert resp.get_json()[ep.PURCHASE_REQUESTS_RESP] == [REQ]
    resp = TEST_CLIENT.get(URL, headers=STRANGER)
    assert resp.get_json()[ep.PURCHASE_REQUESTS_RESP] == []
    resp = TEST_CLIENT.get(URL, headers=as_user('x@nyu.edu'))
    assert resp.get_json()[ep.PURCHASE_REQUESTS_RESP] == [OTHER]


def test_buyer_can_send_a_request(db):
    body = {'listing_id': 'L1', 'buyer_id': 'buyer@nyu.edu',
            'seller_id': 'seller@nyu.edu', 'message': 'Hi'}
    resp = TEST_CLIENT.post(URL, json=body, headers=BUYER)
    assert resp.status_code == CREATED
    db['create'].assert_called_once_with('L1', 'buyer@nyu.edu',
                                         'seller@nyu.edu', 'Hi')


def test_cannot_send_a_request_as_someone_else(db):
    body = {'listing_id': 'L1', 'buyer_id': 'buyer@nyu.edu',
            'seller_id': 'seller@nyu.edu'}
    resp = TEST_CLIENT.post(URL, json=body, headers=STRANGER)
    assert resp.status_code == FORBIDDEN
    db['create'].assert_not_called()


def test_seller_must_be_the_listings_seller(db):
    body = {'listing_id': 'L1', 'buyer_id': 'buyer@nyu.edu',
            'seller_id': 'accomplice@nyu.edu'}
    resp = TEST_CLIENT.post(URL, json=body, headers=BUYER)
    assert resp.status_code == BAD_REQUEST
    assert 'seller' in resp.get_json()['message']
    db['create'].assert_not_called()


@pytest.mark.parametrize('who, allowed', [(BUYER, True), (SELLER, True),
                                          (STRANGER, False)])
def test_only_the_parties_can_read_one(db, who, allowed):
    resp = TEST_CLIENT.get(f'{URL}/abc', headers=who)
    assert resp.status_code == (OK if allowed else FORBIDDEN)


@pytest.mark.parametrize('who, status, allowed', [
    (SELLER, 'accepted', True),
    (SELLER, 'rejected', True),
    (BUYER, 'cancelled', True),
    (BUYER, 'accepted', False),
    (BUYER, 'rejected', False),
    (SELLER, 'cancelled', False),
    (STRANGER, 'accepted', False),
    (STRANGER, 'rejected', False),
    (STRANGER, 'cancelled', False),
])
def test_who_can_change_a_status(db, who, status, allowed):
    resp = TEST_CLIENT.patch(f'{URL}/abc', json={'status': status},
                             headers=who)
    assert resp.status_code == (OK if allowed else FORBIDDEN)
    assert db['update'].called == allowed


def test_buyer_cannot_change_a_listing(db):
    TEST_CLIENT.patch(f'{URL}/abc', json={'status': 'accepted'},
                      headers=BUYER)
    db['listing_update'].assert_not_called()


def test_seller_accepting_puts_the_listing_on_hold(db):
    resp = TEST_CLIENT.patch(f'{URL}/abc', json={'status': 'accepted'},
                             headers=SELLER)
    assert resp.status_code == OK
    db['listing_update'].assert_called_once_with('L1', status='pending')


def test_bad_status_from_a_party_is_a_400(db):
    db['update'].side_effect = ValueError('Status must be one of: ...')
    resp = TEST_CLIENT.patch(f'{URL}/abc', json={'status': 'banana'},
                             headers=SELLER)
    assert resp.status_code == BAD_REQUEST
