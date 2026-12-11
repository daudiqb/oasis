import { useEffect, useMemo, useState } from 'react'
import './App.css'
import { getListings, sendPurchaseRequest } from './api'
import CreateListingForm from './CreateListingForm'
import SellerRequests from './SellerRequests'
import NearMe from './NearMe'

const STATUSES = ['available', 'pending', 'sold']
const EMAIL_KEY = 'oasis-user-email'

// Storage can be blocked (private windows); the page must still work.
function loadEmail() {
  try {
    return localStorage.getItem(EMAIL_KEY) || ''
  } catch {
    return ''
  }
}

function saveEmail(email) {
  try {
    localStorage.setItem(EMAIL_KEY, email)
  } catch {
    // nothing to do: the email just won't be remembered
  }
}

function formatPrice(price) {
  return `$${Number(price).toFixed(2)}`
}

function BuyButton({ listing, userEmail }) {
  const [open, setOpen] = useState(false)
  const [message, setMessage] = useState('')
  const [sending, setSending] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState(null)

  if (listing.status !== 'available') return null
  if (userEmail && userEmail === listing.seller_id) {
    return <p className="buy-note">This is your listing.</p>
  }
  if (sent) return <p className="buy-note request-sent">Request sent to the seller.</p>

  async function send(e) {
    e.preventDefault()
    setError(null)
    setSending(true)
    try {
      await sendPurchaseRequest(listing, userEmail, message.trim())
      setSent(true)
    } catch (err) {
      setError(err.message)
    } finally {
      setSending(false)
    }
  }

  if (!open) {
    return (
      <div className="buy-section">
        <button
          type="button"
          className="buy-button"
          disabled={!userEmail}
          onClick={() => setOpen(true)}
        >
          Request to buy
        </button>
        {!userEmail && <p className="buy-note">Enter your email above to request this item.</p>}
      </div>
    )
  }

  return (
    <form className="buy-section" onSubmit={send}>
      <textarea
        value={message}
        onChange={(e) => setMessage(e.target.value)}
        placeholder="Optional message to the seller"
        rows={2}
      />
      <div className="buy-actions">
        <button type="submit" className="buy-button" disabled={sending || !userEmail}>
          {sending ? 'Sending…' : 'Send request'}
        </button>
        <button type="button" className="buy-cancel" onClick={() => setOpen(false)}>
          Cancel
        </button>
      </div>
      {error && <p className="state-error buy-note">{error}</p>}
    </form>
  )
}

function ListingCard({ listing, userEmail }) {
  return (
    <li className="listing-card">
      <div className="listing-card-top">
        <h3>{listing.title}</h3>
        <span className={`status-badge status-${listing.status}`}>{listing.status}</span>
      </div>
      <p className="listing-price">{formatPrice(listing.price)}</p>
      {listing.description && <p className="listing-description">{listing.description}</p>}
      <div className="listing-meta">
        <span className="tag">
          {listing.city}, {listing.state_code}
        </span>
        <span className="tag">{listing.seller_id}</span>
      </div>
      {/* A new user gets a fresh button, not someone else's 'sent'. */}
      <BuyButton key={userEmail} listing={listing} userEmail={userEmail} />
    </li>
  )
}

function App() {
  const [listings, setListings] = useState([])
  const [search, setSearch] = useState('')
  const [stateCode, setStateCode] = useState('')
  const [status, setStatus] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [showForm, setShowForm] = useState(false)
  const [userEmail, setUserEmail] = useState(loadEmail)
  const [view, setView] = useState('browse')

  useEffect(() => {
    let active = true

    getListings()
      .then((data) => {
        if (active) setListings(data)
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
  }, [])

  const stateCodes = useMemo(
    () => [...new Set(listings.map((listing) => listing.state_code))].sort(),
    [listings],
  )

  // Filtering stays in the browser until GET /listings takes query params.
  const visible = listings.filter(
    (listing) =>
      listing.title.toLowerCase().includes(search.trim().toLowerCase()) &&
      (!stateCode || listing.state_code === stateCode) &&
      (!status || listing.status === status),
  )

  return (
    <>
      <header className="app-header">
        <h1>Campus Marketplace</h1>
        <p>Browse items other students are selling</p>
        <label className="user-email">
          Your email
          <input
            type="email"
            value={userEmail}
            onChange={(e) => {
              const email = e.target.value.trim()
              setUserEmail(email)
              saveEmail(email)
            }}
            placeholder="you@nyu.edu"
          />
        </label>
        <button
          type="button"
          className="toggle-form-button"
          onClick={() => setShowForm((prev) => !prev)}
        >
          {showForm ? 'Cancel' : '+ List an item'}
        </button>
      </header>

      <nav className="view-tabs">
        <button
          type="button"
          className={view === 'browse' ? 'tab tab-active' : 'tab'}
          onClick={() => setView('browse')}
        >
          Browse listings
        </button>
        <button
          type="button"
          className={view === 'requests' ? 'tab tab-active' : 'tab'}
          onClick={() => setView('requests')}
        >
          Requests for my listings
        </button>
        <button
          type="button"
          className={view === 'near' ? 'tab tab-active' : 'tab'}
          onClick={() => setView('near')}
        >
          Near me
        </button>
      </nav>

      {view === 'near' && (
        <section className="listings-section">
          <NearMe
            renderListing={(listing) => (
              <ListingCard key={listing.listing_id} listing={listing} userEmail={userEmail} />
            )}
          />
        </section>
      )}

      {view === 'requests' && (
        <section className="listings-section">
          <SellerRequests
            key={userEmail}
            userEmail={userEmail}
            listings={listings}
            onListingSold={(listingId) =>
              setListings((prev) =>
                prev.map((listing) =>
                  listing.listing_id === listingId ? { ...listing, status: 'pending' } : listing,
                ),
              )
            }
          />
        </section>
      )}

      {view === 'browse' && showForm && (
        <CreateListingForm
          onCreated={(listing) => {
            setListings((prev) => [listing, ...prev])
            setShowForm(false)
          }}
        />
      )}

      {view === 'browse' && (
        <>
          <section className="filters">
            <input
              type="search"
              placeholder="Search listings..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select value={stateCode} onChange={(e) => setStateCode(e.target.value)}>
              <option value="">All states</option>
              {stateCodes.map((code) => (
                <option key={code} value={code}>
                  {code}
                </option>
              ))}
            </select>
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">All statuses</option>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </section>

          <section className="listings-section">
            {loading && <p className="state-message">Loading listings…</p>}
            {error && <p className="state-message state-error">Couldn't load listings: {error}</p>}
            {!loading && !error && visible.length === 0 && (
              <p className="state-message">No listings match your search.</p>
            )}
            {!loading && !error && visible.length > 0 && (
              <ul className="listings-grid">
                {visible.map((listing) => (
                  <ListingCard key={listing.listing_id} listing={listing} userEmail={userEmail} />
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </>
  )
}

export default App
