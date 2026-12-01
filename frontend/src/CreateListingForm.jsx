import { useState } from 'react'
import { createListing } from './api'

const initialForm = {
  email: '',
  title: '',
  description: '',
  price: '',
  city: '',
  state_code: '',
}

function CreateListingForm({ onCreated }) {
  const [form, setForm] = useState(initialForm)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  function updateField(field, value) {
    setForm((prev) => ({ ...prev, [field]: value }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)

    const email = form.email.trim()
    const price = Number(form.price)
    if (!email || !form.title.trim() || form.price === '' || Number.isNaN(price) || price < 0) {
      setError('Email, title, and a non-negative price are required.')
      return
    }

    setSubmitting(true)
    try {
      // A user's ID is their email, so the seller is whoever is posting.
      const listing = await createListing(
        {
          title: form.title.trim(),
          description: form.description,
          price,
          city: form.city.trim(),
          state_code: form.state_code.trim().toUpperCase(),
          seller_id: email,
        },
        email,
      )
      setForm(initialForm)
      onCreated(listing)
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <form className="create-listing-form" onSubmit={handleSubmit}>
      <h2>List an item</h2>

      <label>
        Your email
        <input
          type="email"
          value={form.email}
          onChange={(e) => updateField('email', e.target.value)}
          placeholder="you@nyu.edu"
          required
        />
      </label>

      <label>
        Title
        <input
          type="text"
          value={form.title}
          onChange={(e) => updateField('title', e.target.value)}
          required
        />
      </label>

      <label>
        Description
        <textarea
          value={form.description}
          onChange={(e) => updateField('description', e.target.value)}
          rows={3}
        />
      </label>

      <div className="form-row">
        <label>
          Price ($)
          <input
            type="number"
            min="0"
            step="0.01"
            value={form.price}
            onChange={(e) => updateField('price', e.target.value)}
            required
          />
        </label>

        <label>
          City
          <input
            type="text"
            value={form.city}
            onChange={(e) => updateField('city', e.target.value)}
            placeholder="Brooklyn"
            required
          />
        </label>

        <label>
          State
          <input
            type="text"
            maxLength={2}
            value={form.state_code}
            onChange={(e) => updateField('state_code', e.target.value)}
            placeholder="NY"
            required
          />
        </label>
      </div>

      {error && <p className="state-message state-error">{error}</p>}

      <button type="submit" disabled={submitting}>
        {submitting ? 'Posting…' : 'Post listing'}
      </button>
    </form>
  )
}

export default CreateListingForm
