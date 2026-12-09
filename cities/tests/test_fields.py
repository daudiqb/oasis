"""The city data dictionary must match the real records."""
from inspect import signature

import pytest

import cities.fields as flds
import cities.query as qry


def test_dictionary_matches_a_city_record():
    assert set(flds.get_fld_names()) == set(qry.TEST_CITY)


def test_required_fields_are_the_ones_create_takes():
    required = {name for name, info in flds.get_flds().items()
                if info[flds.REQUIRED]}
    assert required == set(signature(qry.create).parameters)


def test_updatable_fields_match_update():
    updatable = {name for name, info in flds.get_flds().items()
                 if info[flds.UPDATABLE]}
    assert updatable == qry.UPDATABLE_FIELDS


def test_every_field_is_described():
    for name, info in flds.get_flds().items():
        assert flds.get_disp_name(name) == info[flds.DISP_NAME]
        assert info[flds.TYPE] in ('string', 'number')
        assert info[flds.DESCRIPTION]


def test_unknown_field_label():
    with pytest.raises(KeyError):
        flds.get_disp_name('not_a_field')


def test_returned_metadata_is_independent():
    metadata = flds.get_flds()
    metadata[qry.NAME][flds.DISP_NAME] = 'Changed'
    names = flds.get_fld_names()
    names.clear()
    assert flds.get_disp_name(qry.NAME) == 'Name'
    assert flds.get_fld_names()
