import React, { useState } from 'react'
import { Save, CheckCircle2, ShieldCheck } from 'lucide-react'
import { useAuth } from '../lib/auth'
import { api, ApiError } from '../lib/api'
import type { DietType } from '../types'

const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']
const ALLERGENS = ['peanut', 'dairy', 'gluten', 'soy', 'tree_nut', 'egg', 'shellfish']
const CUISINES = ['South Indian', 'North Indian', 'Chinese', 'Biryani', 'Healthy', 'Street Food', 'Seafood', 'Desserts']

export function ProfilePage() {
  const { user, setUserDirect } = useAuth()
  const [name, setName] = useState(user?.name || '')
  const [diet, setDiet] = useState<DietType>(user?.diet || 'veg')
  const [allergens, setAllergens] = useState<string[]>(user?.allergens || [])
  const [city, setCity] = useState(user?.city || 'Bengaluru')
  const [address, setAddress] = useState(user?.address || '')
  const [budget, setBudget] = useState(user?.budget || 500)
  const [spice, setSpice] = useState(user?.spice_preference ?? 3)
  const [cuisines, setCuisines] = useState<string[]>(user?.preferred_cuisines || [])
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const toggle = (list: string[], val: string, setter: (x: string[]) => void) => {
    setter(list.includes(val) ? list.filter((x) => x !== val) : [...list, val])
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setSaved(false)
    setError(null)
    try {
      const updated = await api.updateMe({
        name,
        diet,
        allergens,
        city,
        address,
        budget: Number(budget),
        spice_preference: Number(spice),
        preferred_cuisines: cuisines,
      })
      setUserDirect(updated)
      setSaved(true)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Failed to update profile.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-6 sm:px-6">
      <div className="mb-6">
        <h1 className="font-display text-2xl font-extrabold text-ink-950">Profile &amp; Safety Guardrails</h1>
        <p className="text-sm text-ink-500">
          Changes here immediately apply to both Genie Chat and external MCP tool calls using your account token.
        </p>
      </div>

      <form onSubmit={handleSave} className="card space-y-5 p-6">
        <div className="flex items-center gap-2 rounded-xl border border-verified-100 bg-verified-50 px-3.5 py-2.5 text-xs font-semibold text-verified-700">
          <ShieldCheck className="h-4 w-4 shrink-0" />
          Signed in as <span className="font-mono">{user?.email}</span>
        </div>

        {error && (
          <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">
            {error}
          </div>
        )}

        {saved && (
          <div role="status" className="flex items-center gap-2 rounded-xl border border-verified-100 bg-verified-50 px-3.5 py-2.5 text-sm font-semibold text-verified-700">
            <CheckCircle2 className="h-4 w-4" />
            Profile saved and active across all MCP tools.
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="p-name" className="mb-1 block text-xs font-semibold text-ink-700">
              Name
            </label>
            <input id="p-name" value={name} onChange={(e) => setName(e.target.value)} className="input-field" required />
          </div>
          <div>
            <label htmlFor="p-diet" className="mb-1 block text-xs font-semibold text-ink-700">
              Diet restriction (hard guardrail)
            </label>
            <select id="p-diet" value={diet} onChange={(e) => setDiet(e.target.value as DietType)} className="input-field">
              <option value="veg">Vegetarian</option>
              <option value="jain">Jain</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="nonveg">Non-Vegetarian</option>
            </select>
          </div>
        </div>

        <div>
          <span className="mb-1.5 block text-xs font-semibold text-ink-700">
            Prohibited allergens (hard guardrail)
          </span>
          <div className="flex flex-wrap gap-2">
            {ALLERGENS.map((a) => {
              const active = allergens.includes(a)
              return (
                <button
                  key={a}
                  type="button"
                  onClick={() => toggle(allergens, a, setAllergens)}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold capitalize transition ${
                    active
                      ? 'border-rose-300 bg-rose-50 text-rose-700'
                      : 'border-ink-200 bg-white text-ink-600 hover:bg-ink-50'
                  }`}
                >
                  {a.replace('_', ' ')}
                </button>
              )
            })}
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="p-city" className="mb-1 block text-xs font-semibold text-ink-700">
              City
            </label>
            <select id="p-city" value={city} onChange={(e) => setCity(e.target.value)} className="input-field">
              {CITIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="p-budget" className="mb-1 block text-xs font-semibold text-ink-700">
              Default budget (₹)
            </label>
            <input
              id="p-budget"
              type="number"
              min={50}
              max={50000}
              value={budget}
              onChange={(e) => setBudget(Number(e.target.value))}
              className="input-field"
            />
          </div>
        </div>

        <div>
          <label htmlFor="p-address" className="mb-1 block text-xs font-semibold text-ink-700">
            Delivery address
          </label>
          <input id="p-address" value={address} onChange={(e) => setAddress(e.target.value)} className="input-field" required />
        </div>

        <div>
          <label htmlFor="p-spice" className="mb-1 block text-xs font-semibold text-ink-700">
            Preferred spice level ({spice}/5)
          </label>
          <input
            id="p-spice"
            type="range"
            min={0}
            max={5}
            value={spice}
            onChange={(e) => setSpice(Number(e.target.value))}
            className="w-full accent-brand-600"
          />
        </div>

        <div>
          <span className="mb-1.5 block text-xs font-semibold text-ink-700">Preferred cuisines</span>
          <div className="flex flex-wrap gap-2">
            {CUISINES.map((c) => {
              const active = cuisines.includes(c)
              return (
                <button
                  key={c}
                  type="button"
                  onClick={() => toggle(cuisines, c, setCuisines)}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                    active
                      ? 'border-brand-300 bg-brand-50 text-brand-700'
                      : 'border-ink-200 bg-white text-ink-600 hover:bg-ink-50'
                  }`}
                >
                  {c}
                </button>
              )
            })}
          </div>
        </div>

        <button type="submit" disabled={saving} className="btn-primary">
          <Save className="h-4 w-4" />
          {saving ? 'Saving…' : 'Save preferences'}
        </button>
      </form>
    </div>
  )
}
