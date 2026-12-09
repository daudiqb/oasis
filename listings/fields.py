"""Public data dictionary for listing records."""
from copy import deepcopy

import listings.query as qry

DISP_NAME = 'disp_name'
TYPE = 'type'
REQUIRED = 'required'
DEFAULT = 'default'
READ_ONLY = 'read_only'
ALLOWED = 'allowed_values'
DESCRIPTION = 'description'

FIELDS = {
    qry.LISTING_ID: {
        DISP_NAME: 'Listing ID', TYPE: 'string', REQUIRED: False,
        READ_ONLY: True,
        DESCRIPTION: 'Unique ID the server makes when the listing is '
                     'created. It cannot be changed.',
    },
    qry.TITLE: {
        DISP_NAME: 'Title', TYPE: 'string', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'Non-empty name of the item for sale.',
    },
    qry.DESCRIPTION: {
        DISP_NAME: 'Description', TYPE: 'string', REQUIRED: False,
        DEFAULT: '', READ_ONLY: False,
        DESCRIPTION: 'Optional details about the item.',
    },
    qry.PRICE: {
        DISP_NAME: 'Price', TYPE: 'number', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'Asking price in dollars; it cannot be negative.',
    },
    qry.CITY: {
        DISP_NAME: 'City', TYPE: 'string', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'Name of the city the item is in. The city must exist '
                     'in that state.',
    },
    qry.STATE_CODE: {
        DISP_NAME: 'State Code', TYPE: 'string', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'Two-letter code of the state the city is in.',
    },
    qry.LATITUDE: {
        DISP_NAME: 'Latitude', TYPE: 'number', REQUIRED: False,
        READ_ONLY: True,
        DESCRIPTION: "Copied from the listing's city by the server; used "
                     'by GET /listings/near.',
    },
    qry.LONGITUDE: {
        DISP_NAME: 'Longitude', TYPE: 'number', REQUIRED: False,
        READ_ONLY: True,
        DESCRIPTION: "Copied from the listing's city by the server; used "
                     'by GET /listings/near.',
    },
    qry.SELLER_ID: {
        DISP_NAME: 'Seller ID', TYPE: 'string', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'Email of the user selling the item. It cannot be '
                     'changed after the listing is created.',
    },
    qry.STATUS: {
        DISP_NAME: 'Status', TYPE: 'string', REQUIRED: False,
        DEFAULT: qry.AVAILABLE, READ_ONLY: True,
        ALLOWED: list(qry.STATUSES),
        DESCRIPTION: 'Starts as available. It can be changed later, '
                     'through PATCH only.',
    },
}


def get_flds() -> dict:
    """Return metadata without exposing the shared dictionary to mutation."""
    return deepcopy(FIELDS)


def get_fld_names() -> list:
    """Return the listing field names in display order."""
    return list(FIELDS)


def get_disp_name(fld_nm: str) -> str:
    """Return a field label; unknown field names raise KeyError."""
    return FIELDS[fld_nm][DISP_NAME]
