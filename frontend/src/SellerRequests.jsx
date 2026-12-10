import { useEffect, useState } from 'react'
import { getIncomingRequests, updatePurchaseRequest } from './api'

function RequestRow({ request, listing, userEmail, onUpdated }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function decide(status) {
    setError(null)
    setBusy(true)
    try {
      onUpdated(await updatePurchaseRequest(request.request_id, status, userEmail))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const pending = request.status === 'pending'
  // Once one buyer is accepted the item is on hold, so only rejecting is left.
  const canAccept = pending && !['pending', 'sold'].includes(listing?.status)

  return (
    <li className="request-row">
      <div className="request-main">
        <h3>{listing ? listing.title : request.listing_id}</h3>
        <span className={`status-badge request-${request.status}`}>{request.status}</span>
      </div>
      <p className="request-from">From {request.buyer_id}</p>
      {request.message && <p className="request-message">“{request.message}”</p>}
      {pending && (
        <div className="buy-actions">
          {canAccept && (
            <button
              type="button"
              className="buy-button"
              disabled={busy}
              onClick={() => decide('accepted')}
            >
              Accept
            </button>
          )}
          <button
            type="button"
            className="buy-cancel"
            disabled={busy}
            onClick={() => decide('rejected')}
          >
            Reject
          </button>
        </div>
      )}
      {error && <p className="state-error buy-note">{error}</p>}
    </li>
  )
}

function SellerRequests({ userEmail, listings, onListingSold }) {
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(Boolean(userEmail))
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!userEmail) return
    let active = true
    getIncomingRequests(userEmail)
      .then((data) => {
        if (active) setRequests(data)
      })
      .catch((err) => {
        if (active) setError(err.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [userEmail])

  if (!userEmail) {
    return <p className="state-message">Enter your email above to see requests for your listings.</p>
  }
  if (loading) return <p className="state-message">Loading requests…</p>
  if (error) return <p className="state-message state-error">Couldn't load requests: {error}</p>
  if (requests.length === 0) {
    return <p className="state-message">Nobody has asked to buy your listings yet.</p>
  }

  const byId = new Map(listings.map((listing) => [listing.listing_id, listing]))
  const sorted = [...requests].sort(
    (a, b) => (a.status === 'pending' ? 0 : 1) - (b.status === 'pending' ? 0 : 1),
  )

  function handleUpdated(updated) {
    setRequests((prev) =>
      prev.map((req) => (req.request_id === updated.request_id ? updated : req)),
    )
    if (updated.status === 'accepted') onListingSold(updated.listing_id)
  }

  return (
    <ul className="requests-list">
      {sorted.map((request) => (
        <RequestRow
          key={request.request_id}
          request={request}
          listing={byId.get(request.listing_id)}
          userEmail={userEmail}
          onUpdated={handleUpdated}
        />
      ))}
    </ul>
  )
}

export default SellerRequests
