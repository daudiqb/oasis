"""
The database can go down between two calls in one request. These tests cover
the 503 answers for that case, so every line of endpoints.py is tested.
"""
from http.client import SERVICE_UNAVAILABLE
from unittest.mock import patch

import pytest

import server.endpoints as ep

TEST_CLIENT = ep.app.test_client()
PURCHASE_REQUESTS = ep.PURCHASE_REQUESTS_EP

REQ = {'request_id': 'R1', 'listing_id': 'L1', 'status': 'pending',
       'buyer_id': 'buyer@nyu.edu', 'seller_id': 'seller@nyu.edu'}
BUYER = {'X-User-Email': 'buyer@nyu.edu'}
SELLER = {'X-User-Email': 'seller@nyu.edu'}


@pytest.fixture(autouse=True)
def mock_database_connection():
    with patch('data.db_connect.connect_db'):
        yield


@patch('server.endpoints.lqry.update', return_value=None)
@patch('server.endpoints.lqry.exists', return_value=True)
@patch('server.endpoints.sec.is_permitted', return_value=True)
def test_patch_listing_db_down_during_update(mock_allow, mock_exists,
                                             mock_update):
    resp = TEST_CLIENT.patch(f'{ep.LISTINGS_EP}/L1', json={'title': 'New'},
                             headers={'X-User-Email': 'a@nyu.edu'})
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.prqry.read_one', return_value=None)
@patch('server.endpoints.prqry.exists', return_value=True)
def test_get_purchase_request_db_down_during_read(mock_exists, mock_read_one):
    resp = TEST_CLIENT.get(f'{PURCHASE_REQUESTS}/R1', headers=BUYER)
    assert resp.status_code == SERVICE_UNAVAILABLE


@patch('server.endpoints.prqry.create')
@patch('server.endpoints.lqry.read_one', return_value=None)
@patch('server.endpoints.lqry.exists', return_value=True)
def test_post_purchase_request_db_down_reading_the_listing(
        mock_exists, mock_read_one, mock_create):
    body = {'listing_id': 'L1', 'buyer_id': 'buyer@nyu.edu',
            'seller_id': 'seller@nyu.edu'}
    resp = TEST_CLIENT.post(PURCHASE_REQUESTS, json=body, headers=BUYER)
    assert resp.status_code == SERVICE_UNAVAILABLE
    mock_create.assert_not_called()


@patch('server.endpoints.prqry.update_status', return_value=None)
@patch('server.endpoints.prqry.read_one', return_value=REQ)
@patch('server.endpoints.prqry.exists', return_value=True)
def test_patch_purchase_request_db_down_during_update(
        mock_exists, mock_read_one, mock_update):
    resp = TEST_CLIENT.patch(f'{PURCHASE_REQUESTS}/R1',
                             json={'status': 'accepted'}, headers=SELLER)
    assert resp.status_code == SERVICE_UNAVAILABLE
