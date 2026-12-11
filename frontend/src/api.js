const API_BASE = "/api";

// The Flask endpoints wrap their payload in these keys.
const LISTINGS_KEY = "Listings";
const LISTING_KEY = "Listing";

async function handleResponse(res) {
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      // flask-restx reports the reason in `message`
      if (body.message) message = body.message;
    } catch {
      // response had no JSON body
    }
    throw new Error(message);
  }
  return res.json();
}

export function getListings() {
  return fetch(`${API_BASE}/listings`)
    .then(handleResponse)
    .then((body) => body[LISTINGS_KEY]);
}

// Write endpoints check this header against the security records.
const USER_EMAIL_HEADER = "X-User-Email";

export function createListing(data, userEmail) {
  return fetch(`${API_BASE}/listings`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      [USER_EMAIL_HEADER]: userEmail,
    },
    body: JSON.stringify(data),
  })
    .then(handleResponse)
    .then((body) => body[LISTING_KEY]);
}

// The Flask key really ends in a colon.
const STATES_KEY = "States:";
const CITIES_KEY = "Cities";

// States come back keyed by code; turn them into a sorted list.
export function getStates() {
  return fetch(`${API_BASE}/states`)
    .then(handleResponse)
    .then((body) =>
      Object.entries(body[STATES_KEY])
        .map(([code, state]) => ({ code, name: state.name }))
        .sort((a, b) => a.name.localeCompare(b.name)),
    );
}

export function getCities() {
  return fetch(`${API_BASE}/cities`)
    .then(handleResponse)
    .then((body) => body[CITIES_KEY]);
}

const PURCHASE_REQUEST_KEY = "Purchase request";

// The server checks that buyer_id is the acting user and that seller_id
// is really the listing's seller, so both come from the listing itself.
export function sendPurchaseRequest(listing, buyerEmail, message) {
  return fetch(`${API_BASE}/purchase-requests`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      [USER_EMAIL_HEADER]: buyerEmail,
    },
    body: JSON.stringify({
      listing_id: listing.listing_id,
      buyer_id: buyerEmail,
      seller_id: listing.seller_id,
      message,
    }),
  })
    .then(handleResponse)
    .then((body) => body[PURCHASE_REQUEST_KEY]);
}

const PURCHASE_REQUESTS_KEY = "Purchase requests";

// Requests sent to this seller. The server only returns requests the
// acting user is a party to, so the header must be the seller.
export function getIncomingRequests(sellerEmail) {
  const query = new URLSearchParams({ seller_id: sellerEmail });
  return fetch(`${API_BASE}/purchase-requests?${query}`, {
    headers: { [USER_EMAIL_HEADER]: sellerEmail },
  })
    .then(handleResponse)
    .then((body) => body[PURCHASE_REQUESTS_KEY]);
}

export function updatePurchaseRequest(requestId, status, userEmail) {
  return fetch(`${API_BASE}/purchase-requests/${encodeURIComponent(requestId)}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      [USER_EMAIL_HEADER]: userEmail,
    },
    body: JSON.stringify({ status }),
  })
    .then(handleResponse)
    .then((body) => body[PURCHASE_REQUEST_KEY]);
}

export function getListingsNear(lat, lng, miles) {
  const query = new URLSearchParams({ lat, lng, miles });
  return fetch(`${API_BASE}/listings/near?${query}`)
    .then(handleResponse)
    .then((body) => body[LISTINGS_KEY]);
}
