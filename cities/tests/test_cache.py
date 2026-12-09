"""Cities are read from the database once, then served from RAM."""
from unittest.mock import patch

import cities.query as qry

TEST_CITY = qry.TEST_CITY


@patch('cities.query.dbc.read', return_value=[TEST_CITY], autospec=True)
def test_reads_share_one_database_load(mock_read):
    assert qry.read() == [TEST_CITY]
    assert qry.read() == [TEST_CITY]
    mock_read.assert_called_once()


@patch('cities.query.dbc.read', return_value=[TEST_CITY], autospec=True)
def test_returned_cities_cannot_change_cache(mock_read):
    qry.read()[0][qry.NAME] = 'Changed'
    assert qry.read()[0][qry.NAME] == TEST_CITY[qry.NAME]


@patch('cities.query.dbc.read', return_value=None, autospec=True)
def test_failed_load_is_not_cached(mock_read):
    assert qry.read() is None
    mock_read.return_value = [TEST_CITY]
    assert qry.read() == [TEST_CITY]


def test_writes_refresh_cache():
    qry.read()
    city = qry.create(**TEST_CITY)
    try:
        assert city in qry.read()
        moved = qry.update(city[qry.NAME], city[qry.STATE_CODE],
                           latitude=TEST_CITY[qry.LATITUDE] + 1)
        assert moved in qry.read()
    finally:
        qry.delete(city[qry.NAME], city[qry.STATE_CODE])
    assert moved not in qry.read()
