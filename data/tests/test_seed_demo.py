"""Demo data checks and repeat-run behavior without a live database."""
from contextlib import ExitStack
from unittest.mock import patch

import pytest

import data.seed_demo as sd
import listings.query as lqry
import purchase_requests.query as prqry
import users.query as uqry


def fake_db(stored):
    def find(collection, filt):
        return next((rec for rec in stored.setdefault(collection, [])
                     if all(rec[key] == val for key, val in filt.items())),
                    None)

    def insert(collection, record):
        stored.setdefault(collection, []).append(record)
        return object()

    return (patch.object(sd.dbc, 'read_one', side_effect=find),
            patch.object(sd.dbc, 'create', side_effect=insert),
            patch.object(sd.dbc, 'is_db_up', return_value=True),
            patch.object(sd.dbc, 'connect_db'))


def test_seed_twice_adds_nothing_the_second_time():
    stored = {}
    with ExitStack() as stack:
        for ctx in fake_db(stored):
            stack.enter_context(ctx)
        first = sd.seed()
        second = sd.seed()
    assert first == {uqry.COLLECT: 3, lqry.COLLECT: 4, prqry.COLLECT: 5}
    assert second == {uqry.COLLECT: 0, lqry.COLLECT: 0, prqry.COLLECT: 0}
    assert len(stored[uqry.COLLECT]) == 3
    assert len(stored[lqry.COLLECT]) == 4
    assert len(stored[prqry.COLLECT]) == 5


def seeded(**kwargs):
    stored = {}
    with ExitStack() as stack:
        for ctx in fake_db(stored):
            stack.enter_context(ctx)
        sd.seed(**kwargs)
    return stored


def test_every_person_in_the_demo_has_an_account():
    emails = {email for email, _ in sd.DEMO_USERS}
    people = {item[lqry.SELLER_ID] for item in sd.DEMO_LISTINGS}
    people |= {req[prqry.BUYER_ID] for req in sd.DEMO_REQUESTS}
    assert people <= emails


def test_demo_users_can_log_in_with_the_issued_codes():
    issued = []
    stored = seeded(issued=issued)
    assert {email for email, _ in issued} == {e for e, _ in sd.DEMO_USERS}
    for email, code in issued:
        doc = next(u for u in stored[uqry.COLLECT] if u[uqry.EMAIL] == email)
        assert doc[uqry.AUTH_HASH] == uqry._hash(code)
        assert code not in str(stored)


def test_second_run_issues_no_new_codes():
    issued = []
    stored = {}
    with ExitStack() as stack:
        for ctx in fake_db(stored):
            stack.enter_context(ctx)
        sd.seed()
        sd.seed(issued=issued)
    assert issued == []


def test_main_prints_each_code_once(capsys):
    stored = {}
    with ExitStack() as stack:
        for ctx in fake_db(stored):
            stack.enter_context(ctx)
        sd.main()
        first = capsys.readouterr().out
        sd.main()
        second = capsys.readouterr().out
    assert 'Added 3 users, 4 listings and 5 purchase requests.' in first
    assert 'bob@example.com  auth code: ' in first
    assert 'auth code' not in second
    assert 'Added 0 users' in second


def test_demo_requests_match_their_listings():
    by_id = {item[lqry.LISTING_ID]: item for item in sd.DEMO_LISTINGS}
    for req in sd.DEMO_REQUESTS:
        listing = by_id[req[prqry.LISTING_ID]]
        assert req[prqry.SELLER_ID] == listing[lqry.SELLER_ID]
        assert req[prqry.BUYER_ID] != req[prqry.SELLER_ID]
        assert req[prqry.STATUS] in (prqry.PENDING,) + prqry.NEW_STATUSES
        if req[prqry.STATUS] == prqry.ACCEPTED:
            assert listing[lqry.STATUS] == lqry.PENDING


def test_demo_ids_are_unique():
    listing_ids = [item[lqry.LISTING_ID] for item in sd.DEMO_LISTINGS]
    request_ids = [req[prqry.REQUEST_ID] for req in sd.DEMO_REQUESTS]
    assert len(set(listing_ids)) == len(listing_ids)
    assert len(set(request_ids)) == len(request_ids)


def test_invalid_listing_never_writes():
    bad = [{**sd.LAMP, lqry.PRICE: -1}]
    with patch.object(sd.dbc, 'create') as insert:
        with pytest.raises(ValueError):
            sd.seed(listings=bad, requests=[])
    insert.assert_not_called()


def test_database_down_raises():
    with patch.object(sd.dbc, 'read_one', return_value=None), \
            patch.object(sd.dbc, 'create', return_value=None), \
            patch.object(sd.dbc, 'is_db_up', return_value=True), \
            patch.object(sd.dbc, 'connect_db'):
        with pytest.raises(RuntimeError):
            sd.seed()


def test_database_down_raises_before_any_listing_is_added():
    with patch.object(sd.dbc, 'is_db_up', return_value=False), \
            patch.object(sd.dbc, 'read_one', return_value=None), \
            patch.object(sd.dbc, 'create') as insert:
        with pytest.raises(RuntimeError):
            sd.seed()
    insert.assert_not_called()
