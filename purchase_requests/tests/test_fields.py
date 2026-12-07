"""The purchase request data dictionary must match the real records."""
import pytest

import purchase_requests.fields as fields
import purchase_requests.query as qry
from purchase_requests.tests.test_query import fake_db  # noqa: F401


def test_dictionary_matches_a_stored_request(fake_db):  # noqa: F811
    req = qry.create('L1', 'buyer1', 'seller1', 'Hi')
    assert set(fields.get_fld_names()) == set(req)


def test_required_fields_are_the_ones_create_insists_on(fake_db):  # noqa: F811
    required = {name for name, info in fields.get_flds().items()
                if info[fields.REQUIRED]}
    assert required == {qry.LISTING_ID, qry.BUYER_ID, qry.SELLER_ID}
    for name in required:
        args = {qry.LISTING_ID: 'L1', qry.BUYER_ID: 'b', qry.SELLER_ID: 's'}
        args[name] = ''
        with pytest.raises(ValueError, match='required'):
            qry.create(args[qry.LISTING_ID], args[qry.BUYER_ID],
                       args[qry.SELLER_ID])


def test_defaults_match_creation(fake_db):  # noqa: F811
    req = qry.create('L1', 'buyer1', 'seller1')
    flds = fields.get_flds()
    assert flds[qry.MESSAGE][fields.DEFAULT] == req[qry.MESSAGE]
    assert flds[qry.STATUS][fields.DEFAULT] == req[qry.STATUS]


def test_status_values_match_the_query_module():
    allowed = fields.get_flds()[qry.STATUS][fields.ALLOWED]
    assert allowed[0] == qry.PENDING
    assert tuple(allowed[1:]) == qry.NEW_STATUSES


def test_every_field_is_described():
    for name, info in fields.get_flds().items():
        assert fields.get_disp_name(name) == info[fields.DISP_NAME]
        assert info[fields.TYPE] == 'string'
        assert info[fields.DESCRIPTION]
        assert isinstance(info[fields.READ_ONLY], bool)


def test_returned_metadata_is_independent():
    metadata = fields.get_flds()
    metadata[qry.STATUS][fields.DISP_NAME] = 'Changed'
    metadata.clear()
    names = fields.get_fld_names()
    names.clear()
    assert fields.get_disp_name(qry.STATUS) == 'Status'
    assert qry.STATUS in fields.get_fld_names()


def test_unknown_field_label():
    with pytest.raises(KeyError):
        fields.get_disp_name('unknown')
