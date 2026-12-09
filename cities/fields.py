"""Public data dictionary for city records."""
from copy import deepcopy

import cities.query as qry

DISP_NAME = 'disp_name'
TYPE = 'type'
REQUIRED = 'required'
UPDATABLE = 'updatable'
DESCRIPTION = 'description'

FIELDS = {
    qry.NAME: {
        DISP_NAME: 'Name', TYPE: 'string', REQUIRED: True, UPDATABLE: False,
        DESCRIPTION: 'Non-empty city name. With the state code it '
                     'identifies the city, so it cannot be changed.',
    },
    qry.STATE_CODE: {
        DISP_NAME: 'State Code', TYPE: 'string', REQUIRED: True,
        UPDATABLE: False,
        DESCRIPTION: f'{qry.STATE_CODE_LEN}-letter code of a state that '
                     'exists. It cannot be changed.',
    },
    qry.LATITUDE: {
        DISP_NAME: 'Latitude', TYPE: 'number', REQUIRED: True,
        UPDATABLE: True,
        DESCRIPTION: f'Decimal degrees from {qry.MIN_LATITUDE} '
                     f'to {qry.MAX_LATITUDE}.',
    },
    qry.LONGITUDE: {
        DISP_NAME: 'Longitude', TYPE: 'number', REQUIRED: True,
        UPDATABLE: True,
        DESCRIPTION: f'Decimal degrees from {qry.MIN_LONGITUDE} '
                     f'to {qry.MAX_LONGITUDE}.',
    },
}


def get_flds() -> dict:
    """Return metadata without exposing the shared dictionary to mutation."""
    return deepcopy(FIELDS)


def get_fld_names() -> list:
    """Return the city field names in display order."""
    return list(FIELDS)


def get_disp_name(fld_nm: str) -> str:
    """Return a field label; unknown field names raise KeyError."""
    return FIELDS[fld_nm][DISP_NAME]
