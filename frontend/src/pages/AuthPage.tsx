import React, { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { Eye, EyeOff, Sparkles, AlertCircle } from 'lucide-react'
import { useAuth } from '../lib/auth'
import { ApiError } from '../lib/api'
import { formatAllergenLabel } from '../lib/friendly'

const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']
const ALLERGENS = ['peanut', 'dairy', 'gluten', 'soy', 'tree_nut', 'egg', 'shellfish']

export function AuthPage() {
  const [params] = useSearchParams()
  const [mode, setMode] = useState<'login' | 'signup'>(
    params.get('mode') === 'signup' ? 'signup' : 'login'
  )
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [name, setName] = useState('')
  const [diet, setDiet] = useState('veg')
  const [allergens, setAllergens] = useState<string[]>([])
  const [city, setCity] = useState('Bengaluru')
  const [address, setAddress] = useState('Indiranagar, Bengaluru')
  const [budget, setBudget] = useState(500)
  const [spice, setSpice] = useState(3)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const { login, signup } = useAuth()
  const navigate = useNavigate()

  const toggleAllergen = (a: string) => {
    setAllergens((prev) => (prev.includes(a) ? prev.filter((x) => x !== a) : [...prev, a]))
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setBusy(true)
    try {
      if (mode === 'login') {
        await login(email, password)
      } else {
        await signup({
          email,
          password,
          name: name || 'Twiggy Guest',
          diet,
          allergens,
          city,
          address: address || `Central Area, ${city}`,
          budget: Number(budget) || 500,
          spice_preference: Number(spice),
        })
      }
      navigate('/app')
    } catch (err) {
      if (err instanceof ApiError) setError(err.message)
      else setError('Could not sign you in right now. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto flex min-h-[calc(100dvh-4rem)] max-w-lg items-center px-4 py-10 sm:py-14">
      <div className="card w-full p-6 sm:p-8">
        <div className="mb-6 flex rounded-xl bg-ink-100 p-1">
          <button
            type="button"
            onClick={() => {
              setMode('login')
              setError(null)
            }}
            className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
              mode === 'login' ? 'bg-white text-ink-950 shadow-sm' : 'text-ink-600'
            }`}
          >
            Log in
          </button>
          <button
            type="button"
            onClick={() => {
              setMode('signup')
              setError(null)
            }}
            className={`flex-1 rounded-lg py-2 text-sm font-semibold transition ${
              mode === 'signup' ? 'bg-white text-ink-950 shadow-sm' : 'text-ink-600'
            }`}
          >
            Create account
          </button>
        </div>

        <h1 className="font-display text-2xl font-extrabold text-ink-950">
          {mode === 'login' ? 'Welcome back' : 'Set up your food profile'}
        </h1>
        <p className="mt-1 text-sm text-ink-500">
          {mode === 'login'
            ? 'Sign in to view your cart, saved preferences, and past orders.'
            : 'Tell us what you eat and avoid so Genie recommends the right meals.'}
        </p>

        {error && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          {mode === 'signup' && (
            <div>
              <label htmlFor="auth-name" className="mb-1 block text-xs font-semibold text-ink-700">
                Your name
              </label>
              <input
                id="auth-name"
                type="text"
                required
                autoComplete="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Aarav Mehta"
                className="input-field"
              />
            </div>
          )}

          <div>
            <label htmlFor="auth-email" className="mb-0.5 block text-xs font-semibold text-ink-700">
              Email address
            </label>
            <span className="mb-1 block text-[11px] text-ink-500">Format: you@example.com</span>
            <input
              id="auth-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="input-field"
            />
          </div>

          <div>
            <label htmlFor="auth-pw" className="mb-0.5 block text-xs font-semibold text-ink-700">
              Password
            </label>
            {mode === 'signup' && (
              <span className="mb-1 block text-[11px] text-ink-500">At least 6 characters</span>
            )}
            <div className="relative">
              <input
                id="auth-pw"
                type={showPw ? 'text' : 'password'}
                required
                minLength={mode === 'signup' ? 6 : 1}
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="input-field pr-10"
              />
              <button
                type="button"
                onClick={() => setShowPw((v) => !v)}
                aria-label={showPw ? 'Hide password' : 'Show password'}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-1 text-ink-400 hover:text-ink-700"
              >
                {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          {mode === 'signup' && (
            <>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="auth-diet" className="mb-1 block text-xs font-semibold text-ink-700">
                    Food preference
                  </label>
                  <select
                    id="auth-diet"
                    value={diet}
                    onChange={(e) => setDiet(e.target.value)}
                    className="input-field"
                  >
                    <option value="veg">Vegetarian</option>
                    <option value="jain">Jain</option>
                    <option value="eggetarian">Eggetarian</option>
                    <option value="nonveg">Non-Vegetarian</option>
                  </select>
                </div>
                <div>
                  <label htmlFor="auth-city" className="mb-1 block text-xs font-semibold text-ink-700">
                    City
                  </label>
                  <select
                    id="auth-city"
                    value={city}
                    onChange={(e) => {
                      setCity(e.target.value)
                      setAddress(`Central Area, ${e.target.value}`)
                    }}
                    className="input-field"
                  >
                    {CITIES.map((c) => (
                      <option key={c} value={c}>
                        {c}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <span className="mb-1.5 block text-xs font-semibold text-ink-700">
                  Any allergies we should avoid? (optional)
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {ALLERGENS.map((a) => {
                    const active = allergens.includes(a)
                    return (
                      <button
                        key={a}
                        type="button"
                        onClick={() => toggleAllergen(a)}
                        className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                          active
                            ? 'border-rose-300 bg-rose-50 text-rose-700'
                            : 'border-ink-200 bg-white text-ink-600 hover:bg-ink-50'
                        }`}
                      >
                        {formatAllergenLabel(a)}
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="auth-budget" className="mb-1 block text-xs font-semibold text-ink-700">
                    Usual meal budget (₹)
                  </label>
                  <input
                    id="auth-budget"
                    type="number"
                    min={100}
                    max={50000}
                    value={budget}
                    onChange={(e) => setBudget(Number(e.target.value))}
                    className="input-field"
                  />
                </div>
                <div>
                  <label htmlFor="auth-spice" className="mb-1 block text-xs font-semibold text-ink-700">
                    Spice preference ({spice}/5)
                  </label>
                  <input
                    id="auth-spice"
                    type="range"
                    min={0}
                    max={5}
                    value={spice}
                    onChange={(e) => setSpice(Number(e.target.value))}
                    className="mt-2.5 w-full accent-brand-600"
                  />
                </div>
              </div>

              <div>
                <label htmlFor="auth-address" className="mb-1 block text-xs font-semibold text-ink-700">
                  Delivery address
                </label>
                <input
                  id="auth-address"
                  type="text"
                  required
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  className="input-field"
                />
              </div>
            </>
          )}

          <button type="submit" disabled={busy} className="btn-primary w-full rounded-xl py-3">
            <Sparkles className="h-4 w-4" />
            {busy ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create account & start ordering'}
          </button>
        </form>
      </div>
    </div>
  )
}
