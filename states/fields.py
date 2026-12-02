"""Public data dictionary for state records."""
from copy import deepcopy

STATE_CODE = 'state_code'
NAME = 'name'
POPULATION = 'population'
CAPITAL = 'capital'
AREA_SQ_MILES = 'area_sq_miles'
LATITUDE = 'latitude'
LONGITUDE = 'longitude'
COORDINATE_LIMITS = {LATITUDE: 90, LONGITUDE: 180}

DISP_NAME = 'disp_name'
TYPE = 'type'
REQUIRED = 'required'
DEFAULT = 'default'

FIELDS = {
    STATE_CODE: {
        DISP_NAME: 'State Code', TYPE: 'string', REQUIRED: True,
        'description': 'Two-character state identifier; cannot be updated.',
    },
    NAME: {
        DISP_NAME: 'Name', TYPE: 'string', REQUIRED: True,
        'description': 'Non-empty state name.',
    },
    POPULATION: {
        DISP_NAME: 'Population', TYPE: 'integer', REQUIRED: False, DEFAULT: 0,
        'description': 'Non-negative population.',
    },
    CAPITAL: {
        DISP_NAME: 'Capital', TYPE: 'string', REQUIRED: False, DEFAULT: '',
        'description': 'State capital.',
    },
    AREA_SQ_MILES: {
        DISP_NAME: 'Area (sq miles)', TYPE: 'number', REQUIRED: False,
        DEFAULT: 0.0, 'description': 'State area in square miles.',
    },
}

for field, limit in COORDINATE_LIMITS.items():
    FIELDS[field] = {
        DISP_NAME: field.capitalize(), TYPE: 'number', REQUIRED: False,
        DEFAULT: None,
        'description': f'Decimal degrees from {-limit} to {limit}, '
                       'or null when unknown.',
    }


def validate_coordinate(field: str, value):
    """Validate an optional coordinate in decimal degrees."""
    limit = COORDINATE_LIMITS[field]
    if value is not None and (
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not -limit <= value <= limit):
        raise ValueError(f'{field.capitalize()} must be a number '
                         f'between {-limit} and {limit}.')


def get_flds() -> dict:
    """Return metadata without exposing the shared dictionary to mutation."""
    return deepcopy(FIELDS)


def get_fld_names() -> list:
    """Return the public state field names in display order."""
    return list(FIELDS)


def get_disp_name(fld_nm: str) -> str:
    """Return a field label; unknown field names raise KeyError."""
    return FIELDS[fld_nm][DISP_NAME]
