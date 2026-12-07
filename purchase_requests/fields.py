"""Public data dictionary for purchase request records."""
from copy import deepcopy

import purchase_requests.query as qry

DISP_NAME = 'disp_name'
TYPE = 'type'
REQUIRED = 'required'
DEFAULT = 'default'
READ_ONLY = 'read_only'
ALLOWED = 'allowed_values'
DESCRIPTION = 'description'

FIELDS = {
    qry.REQUEST_ID: {
        DISP_NAME: 'Request ID', TYPE: 'string', REQUIRED: False,
        READ_ONLY: True,
        DESCRIPTION: 'Unique ID the server makes when the request is sent.',
    },
    qry.LISTING_ID: {
        DISP_NAME: 'Listing ID', TYPE: 'string', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'ID of the listing the buyer wants. It must exist.',
    },
    qry.BUYER_ID: {
        DISP_NAME: 'Buyer ID', TYPE: 'string', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'ID of the person asking to buy. It cannot be the '
                     'seller.',
    },
    qry.SELLER_ID: {
        DISP_NAME: 'Seller ID', TYPE: 'string', REQUIRED: True,
        READ_ONLY: False,
        DESCRIPTION: 'ID of the listing\'s seller.',
    },
    qry.MESSAGE: {
        DISP_NAME: 'Message', TYPE: 'string', REQUIRED: False, DEFAULT: '',
        READ_ONLY: False,
        DESCRIPTION: 'Optional note from the buyer to the seller.',
    },
    qry.STATUS: {
        DISP_NAME: 'Status', TYPE: 'string', REQUIRED: False,
        DEFAULT: qry.PENDING, READ_ONLY: True,
        ALLOWED: [qry.PENDING, qry.ACCEPTED, qry.REJECTED, qry.CANCELLED],
        DESCRIPTION: 'Starts as pending. A pending request can later be '
                     'accepted, rejected or cancelled, through PATCH only.',
    },
}


def get_flds() -> dict:
    """Return metadata without exposing the shared dictionary to mutation."""
    return deepcopy(FIELDS)


def get_fld_names() -> list:
    """Return the purchase request field names in display order."""
    return list(FIELDS)


def get_disp_name(fld_nm: str) -> str:
    """Return a field label; unknown field names raise KeyError."""
    return FIELDS[fld_nm][DISP_NAME]
