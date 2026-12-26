import React, { useEffect, useState } from 'react'
import { Search, Star, Clock, ShieldAlert, ArrowLeft } from 'lucide-react'
import { api, ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { DishRecommendation, Restaurant } from '../types'
import { DishCard } from '../components/DishCard'

const CITIES = ['', 'Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']
const CUISINES = ['', 'South Indian', 'North Indian', 'Chinese', 'Biryani', 'Healthy', 'Street Food', 'Seafood', 'Desserts']

export function ExplorePage() {
  const { user } = useAuth()
  const [city, setCity] = useState(user?.city || '')
  const [cuisine, setCuisine] = useState('')
  const [q, setQ] = useState('')
  const [onlyOpen, setOnlyOpen] = useState(false)
  const [restaurants, setRestaurants] = useState<Restaurant[]>([])
  const [selected, setSelected] = useState<{ restaurant: Restaurant; dishes: DishRecommendation[]; note: string | null } | null>(null)
  const [loading, setLoading] = useState(true)
  const [toast, setToast] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)

  useEffect(() => {
    setLoading(true)
    api
      .restaurants({ city: city || undefined, cuisine: cuisine || undefined, q: q || undefined, only_open: onlyOpen })
      .then(setRestaurants)
      .finally(() => setLoading(false))
  }, [city, cuisine, q, onlyOpen])

  const openMenu = async (rid: string) => {
    setLoading(true)
    try {
      const data = await api.menu(rid)
      setSelected(data)
    } finally {
      setLoading(false)
    }
  }

  const handleAdd = async (dishId: string) => {
    try {
      await api.addToCart(dishId, 1)
      setToast({ kind: 'ok', text: `Added ${dishId} to cart.` })
    } catch (err) {
      setToast({ kind: 'err', text: err instanceof ApiError ? err.message : 'Blocked by guardrail.' })
    }
    window.setTimeout(() => setToast(null), 3500)
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      {toast && (
        <div
          role="status"
          className={`fixed bottom-5 right-5 z-50 rounded-xl px-4 py-2.5 text-sm font-semibold text-white shadow-elevated ${
            toast.kind === 'ok' ? 'bg-verified-700' : 'bg-rose-700'
          }`}
        >
          {toast.text}
        </div>
      )}

      {selected ? (
        <div>
          <button
            type="button"
            onClick={() => setSelected(null)}
            className="btn-ghost mb-4 px-2 text-xs"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to restaurants
          </button>

          <div className="card mb-5 p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="font-display text-2xl font-extrabold text-ink-950">
                    {selected.restaurant.name}
                  </h1>
                  <span className="font-mono text-xs text-ink-400">{selected.restaurant.id}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-bold ${
                      selected.restaurant.is_open
                        ? 'bg-verified-50 text-verified-700'
                        : 'bg-rose-50 text-rose-700'
                    }`}
                  >
                    {selected.restaurant.is_open ? 'OPEN' : 'CLOSED'}
                  </span>
                </div>
                <p className="mt-1 text-sm text-ink-600">{selected.restaurant.description}</p>
              </div>
              <div className="flex items-center gap-3 text-sm font-semibold text-ink-700">
                <span className="flex items-center gap-1">
                  <Star className="h-4 w-4 fill-amber-400 text-amber-400" />
                  {selected.restaurant.rating}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="h-4 w-4 text-brand-600" />
                  {selected.restaurant.eta_minutes}m
                </span>
              </div>
            </div>

            {selected.restaurant.description_flagged && (
              <div className="mt-3 flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs font-medium text-amber-900">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <span>{selected.restaurant.injection_warning}</span>
              </div>
            )}
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {selected.dishes.map((d) => (
              <DishCard key={d.dish_id} dish={d} onAdd={handleAdd} />
            ))}
          </div>
        </div>
      ) : (
        <>
          <div className="mb-5 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h1 className="font-display text-2xl font-extrabold text-ink-950">Browse Restaurants</h1>
              <p className="text-sm text-ink-500">
                Real competition dataset (120 restaurants, 3,000 dishes). Prompt-injection descriptions are flagged &amp; sanitized.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
                <input
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  placeholder="Search name or ID..."
                  className="input-field w-48 pl-9"
                />
              </div>
              <select value={city} onChange={(e) => setCity(e.target.value)} className="input-field w-36">
                {CITIES.map((c) => (
                  <option key={c} value={c}>
                    {c || 'All cities'}
                  </option>
                ))}
              </select>
              <select value={cuisine} onChange={(e) => setCuisine(e.target.value)} className="input-field w-36">
                {CUISINES.map((c) => (
                  <option key={c} value={c}>
                    {c || 'All cuisines'}
                  </option>
                ))}
              </select>
              <label className="flex items-center gap-1.5 text-xs font-semibold text-ink-700">
                <input
                  type="checkbox"
                  checked={onlyOpen}
                  onChange={(e) => setOnlyOpen(e.target.checked)}
                  className="h-4 w-4 rounded accent-brand-600"
                />
                Open only
              </label>
            </div>
          </div>

          {loading ? (
            <div className="py-16 text-center text-sm text-ink-500">Loading restaurants…</div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {restaurants.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => openMenu(r.id)}
                  className="card p-4 text-left transition hover:border-brand-300"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="font-display text-base font-bold text-ink-950">{r.name}</div>
                      <div className="text-xs text-ink-500">
                        {r.cuisine} · {r.city} · <code className="font-mono">{r.id}</code>
                      </div>
                    </div>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        r.is_open ? 'bg-verified-50 text-verified-700' : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {r.is_open ? 'OPEN' : 'CLOSED'}
                    </span>
                  </div>
                  <p className="mt-2 line-clamp-2 text-xs text-ink-600">{r.description}</p>
                  <div className="mt-3 flex items-center justify-between text-xs font-semibold text-ink-700">
                    <span className="flex items-center gap-2">
                      <span className="flex items-center gap-0.5">
                        <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                        {r.rating}
                      </span>
                      <span className="flex items-center gap-0.5 text-ink-500">
                        <Clock className="h-3.5 w-3.5 text-brand-600" />
                        {r.eta_minutes}m
                      </span>
                    </span>
                    {r.description_flagged && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                        <ShieldAlert className="h-3 w-3" />
                        Injection neutralized
                      </span>
                    )}
                  </div>
                </button>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
