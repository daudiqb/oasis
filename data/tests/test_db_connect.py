from unittest.mock import patch

import certifi

import pytest

from pymongo.errors import ServerSelectionTimeoutError

import data.db_connect as dbc


@dbc.needs_db
def double(num):
    return num * 2


@patch('data.db_connect.connect_db', autospec=True)
@patch('data.db_connect.is_db_up', return_value=True, autospec=True)
def test_needs_db_runs_function_when_db_up(mock_is_db_up, mock_connect):
    assert double(21) == 42
    mock_connect.assert_called_once_with()


@patch('data.db_connect.connect_db', autospec=True)
@patch('data.db_connect.is_db_up', return_value=False, autospec=True)
def test_needs_db_returns_none_when_db_down(mock_is_db_up, mock_connect):
    assert double(21) is None
    mock_connect.assert_not_called()


def test_needs_db_keeps_function_name():
    assert double.__name__ == 'double'


@pytest.mark.parametrize('fn, args', [
    (dbc.create, ('cities', {})),
    (dbc.read_one, ('cities', {})),
    (dbc.delete, ('cities', {})),
    (dbc.update, ('cities', {}, {})),
    (dbc.read, ('cities',)),
    (dbc.fetch_all_as_dict, ('name', 'cities')),
])
@patch('data.db_connect.is_db_up', return_value=True, autospec=True)
@patch('data.db_connect.connect_db', autospec=True)
@patch('data.db_connect.client')
def test_db_calls_connect_first(mock_client, mock_connect, mock_is_db_up,
                                fn, args):
    mock_client[dbc.SE_DB]['cities'].find.return_value = []
    fn(*args)
    mock_connect.assert_called_once_with()


@patch('data.db_connect.connect_db', autospec=True)
@patch('data.db_connect.is_db_up', return_value=False, autospec=True)
def test_db_call_returns_none_when_db_down(mock_is_db_up, mock_connect):
    assert dbc.read('cities') is None
    mock_connect.assert_not_called()


@pytest.fixture
def no_client(monkeypatch):
    """
    Start each connect_db() test with no saved connection.
    """
    monkeypatch.setattr(dbc, 'client', None)


@patch('data.db_connect.pm.MongoClient', autospec=True)
def test_connect_db_local(mock_client, no_client, monkeypatch):
    monkeypatch.setenv('CLOUD_MONGO', dbc.LOCAL)
    dbc.connect_db()
    mock_client.assert_called_once_with()


@patch('data.db_connect.pm.MongoClient', autospec=True)
def test_connect_db_cloud(mock_client, no_client, monkeypatch):
    monkeypatch.setenv('CLOUD_MONGO', dbc.CLOUD)
    monkeypatch.setenv('MONGO_HOST', 'cluster.example.net')
    monkeypatch.setenv('MONGO_USER', 'some-user')
    monkeypatch.setenv('MONGO_PASSWD', 'test-password')
    dbc.connect_db()
    uri = mock_client.call_args.args[0]
    assert uri.startswith(dbc.CLOUD_PROTOCOL)
    assert 'some-user:test-password@cluster.example.net/?' in uri
    assert mock_client.call_args.kwargs['tlsCAFile'] == certifi.where()


@patch('data.db_connect.pm.MongoClient', autospec=True)
def test_connect_db_cloud_escapes_special_characters(mock_client, no_client,
                                                     monkeypatch):
    monkeypatch.setenv('CLOUD_MONGO', dbc.CLOUD)
    monkeypatch.setenv('MONGO_HOST', 'cluster.example.net/')
    monkeypatch.setenv('MONGO_USER', 'me@school')
    monkeypatch.setenv('MONGO_PASSWD', 'p@ss:w/rd')
    dbc.connect_db()
    uri = mock_client.call_args.args[0]
    assert 'me%40school:p%40ss%3Aw%2Frd@cluster.example.net/?' in uri


@pytest.mark.parametrize('missing', dbc.CLOUD_SETTINGS)
@patch('data.db_connect.pm.MongoClient', autospec=True)
def test_connect_db_cloud_needs_every_setting(mock_client, missing,
                                              no_client, monkeypatch):
    monkeypatch.setenv('CLOUD_MONGO', dbc.CLOUD)
    for name in dbc.CLOUD_SETTINGS:
        monkeypatch.setenv(name, 'value')
    monkeypatch.delenv(missing)
    with pytest.raises(ValueError, match=missing):
        dbc.connect_db()
    mock_client.assert_not_called()


def test_no_cluster_or_account_is_kept_in_the_code():
    assert not hasattr(dbc, 'CLOUD_USER')
    assert not hasattr(dbc, 'CLOUD_URL')
    source = open(dbc.__file__).read()
    assert 'mongodb.net' not in source


@patch('data.db_connect.connect_db', autospec=True)
def test_is_db_up(mock_connect):
    assert dbc.is_db_up() is True
    mock_connect.return_value.admin.command.assert_called_once_with('ping')


@patch('data.db_connect.connect_db', autospec=True)
def test_is_db_up_when_db_down(mock_connect):
    mock_connect.return_value.admin.command.side_effect = \
        ServerSelectionTimeoutError('no server')
    assert dbc.is_db_up() is False


TEMP_COLLECT = 'test_db_connect_temp'
KEY = 'code'
RECORDS = [{KEY: 'AA', 'name': 'First'}, {KEY: 'BB', 'name': 'Second'}]
MISSING_KEY = 'ZZ'


@pytest.fixture
def temp_collection():
    """
    Put a few records in a scratch collection, then remove them.
    """
    for rec in RECORDS:
        dbc.create(TEMP_COLLECT, dict(rec))
    yield TEMP_COLLECT
    for rec in RECORDS:
        dbc.delete(TEMP_COLLECT, {KEY: rec[KEY]})


def test_read_dict(temp_collection):
    recs = dbc.read_dict(temp_collection, KEY)
    for rec in RECORDS:
        assert recs[rec[KEY]] == rec


def test_fetch_all_as_dict(temp_collection):
    recs = dbc.fetch_all_as_dict(KEY, temp_collection)
    for rec in RECORDS:
        assert recs[rec[KEY]] == rec


def test_read_can_keep_ids_as_strings(temp_collection):
    recs = dbc.read(temp_collection, no_id=False)
    assert recs
    for rec in recs:
        assert isinstance(rec[dbc.MONGO_ID], str)


def test_read_one(temp_collection):
    first = RECORDS[0]
    found = dbc.read_one(temp_collection, {KEY: first[KEY]})
    assert found[KEY] == first[KEY]
    assert isinstance(found[dbc.MONGO_ID], str)


def test_read_one_missing(temp_collection):
    assert dbc.read_one(temp_collection, {KEY: MISSING_KEY}) is None


def test_convert_mongo_id_without_id():
    doc = dict(RECORDS[0])
    dbc.convert_mongo_id(doc)
    assert doc == RECORDS[0]


def test_connect_db_reuses_client(monkeypatch):
    existing = object()
    monkeypatch.setattr(dbc, 'client', existing)
    assert dbc.connect_db() is existing
