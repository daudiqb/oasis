"""The listing data dictionary must match the real records."""
import pytest

import listings.fields as fields
import listings.query as qry
from listings.tests.test_query import VALID, fake_db  # noqa: F401


def test_dictionary_matches_a_stored_listing(fake_db):  # noqa: F811
    listing = qry.create(*VALID)
    assert set(fields.get_fld_names()) == set(listing)


def test_required_fields_are_the_ones_create_insists_on(fake_db):  # noqa: F811
    required = {name for name, info in fields.get_flds().items()
                if info[fields.REQUIRED]}
    assert required == {qry.TITLE, qry.PRICE, qry.CITY, qry.STATE_CODE,
                        qry.SELLER_ID}
    order = (qry.TITLE, qry.PRICE, qry.CITY, qry.STATE_CODE, qry.SELLER_ID)
    for pos, name in enumerate(order):
        args = list(VALID)
        args[pos] = ''
        with pytest.raises(ValueError):
            qry.create(*args)
    assert fake_db == []


def test_defaults_match_creation(fake_db):  # noqa: F811
    listing = qry.create(*VALID)
    flds = fields.get_flds()
    assert flds[qry.DESCRIPTION][fields.DEFAULT] == listing[qry.DESCRIPTION]
    assert flds[qry.STATUS][fields.DEFAULT] == listing[qry.STATUS]


def test_status_values_match_the_query_module():
    allowed = fields.get_flds()[qry.STATUS][fields.ALLOWED]
    assert tuple(allowed) == qry.STATUSES


def test_read_only_fields_cannot_be_updated():
    for name, info in fields.get_flds().items():
        if info[fields.READ_ONLY] and name != qry.STATUS:
            assert name not in qry.UPDATABLE


def test_every_field_is_described():
    for name, info in fields.get_flds().items():
        assert fields.get_disp_name(name) == info[fields.DISP_NAME]
        assert info[fields.TYPE] in ('string', 'number')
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
