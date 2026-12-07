"""GET /purchase-requests/fields: the data dictionary endpoint."""
from http.client import OK
from unittest.mock import patch

import purchase_requests.fields as pflds
import server.endpoints as ep

TEST_CLIENT = ep.app.test_client()


def test_get_purchase_request_fields():
    resp = TEST_CLIENT.get(ep.PURCHASE_REQUEST_FIELDS_EP)
    assert resp.status_code == OK
    assert resp.get_json() == {ep.PURCHASE_REQUEST_FIELDS_RESP:
                               pflds.get_flds()}


def test_fields_route_is_not_mistaken_for_a_request_id():
    with patch('server.endpoints.prqry.exists') as exists:
        resp = TEST_CLIENT.get('/purchase-requests/fields')
    assert resp.status_code == OK
    exists.assert_not_called()


def test_fields_work_without_the_database():
    with patch('server.endpoints.prqry.read') as read, \
            patch('data.db_connect.is_db_up', return_value=False), \
            patch('data.db_connect.connect_db') as connect:
        resp = TEST_CLIENT.get(ep.PURCHASE_REQUEST_FIELDS_EP)
    assert resp.status_code == OK
    read.assert_not_called()
    connect.assert_not_called()


def test_fields_route_is_documented():
    spec = TEST_CLIENT.get('/swagger.json').get_json()
    assert 'get' in spec['paths'][ep.PURCHASE_REQUEST_FIELDS_EP]
