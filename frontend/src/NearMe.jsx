import { useEffect, useState } from 'react'
import { getCities, getListingsNear } from './api'

const MILE_CHOICES = [1, 5, 10, 25, 50]
const DEFAULT_MILES = 5

function NearMe({ renderListing }) {
  const [miles, setMiles] = useState(DEFAULT_MILES)
  const [point, setPoint] = useState(null)
  const [results, setResults] = useState([])
  const [cities, setCities] = useState([])
  const [locating, setLocating] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  // The city list is the fallback when the browser won't share a location.
  useEffect(() => {
    let active = true
    getCities()
      .then((data) => {
        if (active) setCities(data)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  async function search(where, distance) {
    setError(null)
    setLoading(true)
    setPoint(where)
    try {
      setResults(await getListingsNear(where.lat, where.lng, distance))
    } catch (err) {
      setError(err.message)
      setResults([])
    } finally {
      setLoading(false)
    }
  }

  function locateMe() {
    if (!navigator.geolocation) {
      setError("This browser can't share its location. Pick a city instead.")
      return
    }
    setError(null)
    setLocating(true)
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false)
        search(
          { lat: pos.coords.latitude, lng: pos.coords.longitude, label: 'your location' },
          miles,
        )
      },
      (err) => {
        setLocating(false)
        setError(
          err.code === err.PERMISSION_DENIED
            ? 'Location permission was denied. Pick a city instead.'
            : "Couldn't get your location. Pick a city instead.",
        )
      },
      { timeout: 10000 },
    )
  }

  function pickCity(key) {
    const city = cities.find((c) => `${c.name}|${c.state_code}` === key)
    if (city) {
      search(
        { lat: city.latitude, lng: city.longitude, label: `${city.name}, ${city.state_code}` },
        miles,
      )
    }
  }

  function changeMiles(value) {
    const distance = Number(value)
    setMiles(distance)
    if (point) search(point, distance)
  }

  return (
    <>
      <div className="near-controls">
        <button
          type="button"
          className="buy-button"
          onClick={locateMe}
          disabled={locating}
        >
          {locating ? 'Finding you…' : 'Use my location'}
        </button>
        <label>
          within
          <select value={miles} onChange={(e) => changeMiles(e.target.value)}>
            {MILE_CHOICES.map((m) => (
              <option key={m} value={m}>
                {m} {m === 1 ? 'mile' : 'miles'}
              </option>
            ))}
          </select>
        </label>
        <label>
          or near
          <select value="" onChange={(e) => pickCity(e.target.value)}>
            <option value="">Pick a city...</option>
            {cities.map((c) => (
              <option key={`${c.name}|${c.state_code}`} value={`${c.name}|${c.state_code}`}>
                {c.name}, {c.state_code}
              </option>
            ))}
          </select>
        </label>
      </div>

      {error && <p className="state-message state-error">{error}</p>}
      {!point && !error && (
        <p className="state-message">Use your location or pick a city to see listings nearby.</p>
      )}
      {point && loading && <p className="state-message">Searching…</p>}
      {point && !loading && !error && (
        <>
          <p className="near-summary">
            {results.length === 0
              ? `No listings within ${miles} ${miles === 1 ? 'mile' : 'miles'} of ${point.label}.`
              : `Listings within ${miles} ${miles === 1 ? 'mile' : 'miles'} of ${point.label}, closest first.`}
          </p>
          {results.length > 0 && <ul className="listings-grid">{results.map(renderListing)}</ul>}
        </>
      )}
    </>
  )
}

export default NearMe
