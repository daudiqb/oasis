import { useEffect, useState } from 'react'
import { createListing, getCities, getStates } from './api'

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
  const [states, setStates] = useState([])
  const [cities, setCities] = useState([])

  useEffect(() => {
    let active = true
    Promise.all([getStates(), getCities()])
      .then(([stateList, cityList]) => {
        if (!active) return
        setStates(stateList)
        setCities(cityList)
      })
      .catch((err) => {
        if (active) setError(`Couldn't load states and cities: ${err.message}`)
      })
    return () => {
      active = false
    }
  }, [])

  const citiesInState = cities
    .filter((city) => city.state_code === form.state_code)
    .map((city) => city.name)
    .sort()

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
          city: form.city,
          state_code: form.state_code,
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
          State
          <select
            value={form.state_code}
            onChange={(e) =>
              // A city belongs to one state, so pick it again after a change.
              setForm((prev) => ({ ...prev, state_code: e.target.value, city: '' }))
            }
            required
          >
            <option value="">Select a state...</option>
            {states.map((state) => (
              <option key={state.code} value={state.code}>
                {state.name}
              </option>
            ))}
          </select>
        </label>

        <label>
          City
          <select
            value={form.city}
            onChange={(e) => updateField('city', e.target.value)}
            disabled={citiesInState.length === 0}
            required
          >
            <option value="">
              {!form.state_code
                ? 'Pick a state first'
                : citiesInState.length === 0
                  ? 'No cities in this state yet'
                  : 'Select a city...'}
            </option>
            {citiesInState.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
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
