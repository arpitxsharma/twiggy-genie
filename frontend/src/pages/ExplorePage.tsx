import React, { useEffect, useState } from 'react'
import { Search, Star, Clock, ArrowLeft, MapPin, ShoppingBag } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'
import type { DishRecommendation, Restaurant } from '../types'
import { DishCard } from '../components/DishCard'
import { FoodImage } from '../components/FoodImage'
import { getCuisineImage } from '../lib/foodImages'

const CITIES = ['', 'Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']
const CUISINES = [
  'All',
  'South Indian',
  'North Indian',
  'Chinese',
  'Biryani',
  'Healthy',
  'Street Food',
  'Seafood',
  'Desserts',
]

export function ExplorePage() {
  const { user } = useAuth()
  const [city, setCity] = useState(user?.city || '')
  const [cuisine, setCuisine] = useState('All')
  const [q, setQ] = useState('')
  const [onlyOpen, setOnlyOpen] = useState(false)
  const [restaurants, setRestaurants] = useState<Restaurant[]>([])
  const [selected, setSelected] = useState<{
    restaurant: Restaurant
    dishes: DishRecommendation[]
    note: string | null
  } | null>(null)
  const [loading, setLoading] = useState(true)
  const [cartCount, setCartCount] = useState(0)
  const [toast, setToast] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)

  useEffect(() => {
    api
      .cart()
      .then((c) => setCartCount(c.item_count))
      .catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    api
      .restaurants({
        city: city || undefined,
        cuisine: cuisine === 'All' ? undefined : cuisine,
        q: q || undefined,
        only_open: onlyOpen,
      })
      .then(setRestaurants)
      .finally(() => setLoading(false))
  }, [city, cuisine, q, onlyOpen])

  const openMenu = async (rid: string) => {
    setLoading(true)
    try {
      const data = await api.menu(rid)
      setSelected(data)
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } finally {
      setLoading(false)
    }
  }

  const handleAdd = async (dishId: string, dishName: string) => {
    try {
      const c = await api.addToCart(dishId, 1)
      setCartCount(c.item_count)
      setToast({ kind: 'ok', text: `Added ${dishName} to your cart` })
    } catch (err) {
      setToast({
        kind: 'err',
        text: err instanceof ApiError ? err.message : 'Could not add this dish right now.',
      })
    }
    window.setTimeout(() => setToast(null), 3500)
  }

  return (
    <div className="mx-auto max-w-7xl px-4 pb-24 pt-5 sm:px-6 md:pb-10">
      {toast && (
        <div
          role="status"
          className={`fixed bottom-20 left-1/2 z-50 -translate-x-1/2 rounded-full px-4 py-2.5 text-xs font-bold text-white shadow-elevated sm:bottom-6 sm:left-auto sm:right-6 sm:translate-x-0 sm:text-sm ${
            toast.kind === 'ok' ? 'bg-ink-950' : 'bg-rose-700'
          }`}
        >
          {toast.text}
        </div>
      )}

      {selected ? (
        <div>
          <div className="mb-4 flex items-center justify-between gap-2">
            <button
              type="button"
              onClick={() => setSelected(null)}
              className="btn-ghost px-2.5 py-1.5 text-sm"
            >
              <ArrowLeft className="h-4 w-4" />
              All restaurants
            </button>
            {cartCount > 0 && (
              <Link to="/app" className="btn-primary rounded-xl py-2 text-xs">
                <ShoppingBag className="h-3.5 w-3.5" />
                View cart ({cartCount})
              </Link>
            )}
          </div>

          <div className="card mb-6 overflow-hidden">
            <div className="relative h-44 w-full sm:h-52">
              <FoodImage
                src={getCuisineImage(selected.restaurant.cuisine)}
                alt={selected.restaurant.name}
                cuisine={selected.restaurant.cuisine}
                priority
                className="h-full w-full"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/30 to-transparent" />
              <div className="absolute inset-x-0 bottom-0 p-5 text-white">
                <div className="flex flex-wrap items-center gap-2">
                  <h1 className="font-display text-2xl font-extrabold sm:text-3xl">
                    {selected.restaurant.name}
                  </h1>
                  {!selected.restaurant.is_open && (
                    <span className="rounded-full bg-rose-600 px-2.5 py-0.5 text-xs font-bold text-white">
                      Closed
                    </span>
                  )}
                </div>
                <p className="mt-1 text-sm text-white/90">{selected.restaurant.description}</p>
                <div className="mt-2 flex flex-wrap items-center gap-3 text-xs font-semibold text-white/95">
                  <span className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-2 py-0.5">
                    <Star className="h-3 w-3 fill-white text-white" />
                    {selected.restaurant.rating.toFixed(1)}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" />
                    {selected.restaurant.eta_minutes} min
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" />
                    {selected.restaurant.city} · {selected.restaurant.cuisine}
                  </span>
                </div>
              </div>
            </div>
            {!selected.restaurant.is_open && (
              <div className="border-t border-rose-200 bg-rose-50 px-5 py-2.5 text-xs font-semibold text-rose-700">
                This restaurant is currently closed and isn’t accepting orders right now.
              </div>
            )}
          </div>

          <h2 className="mb-3 font-display text-lg font-extrabold text-ink-950">
            Menu ({selected.dishes.length} dishes)
          </h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {selected.dishes.map((d) => (
              <DishCard key={d.dish_id} dish={d} onAdd={handleAdd} />
            ))}
          </div>
        </div>
      ) : (
        <>
          <div className="mb-5">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h1 className="font-display text-2xl font-extrabold text-ink-950 sm:text-3xl">
                  Restaurants near you
                </h1>
                <p className="mt-1 text-sm text-ink-500">
                  Fresh local kitchens filtered to match your preferences.
                </p>
              </div>
              {cartCount > 0 && (
                <Link to="/app" className="btn-primary rounded-xl py-2 text-xs">
                  <ShoppingBag className="h-3.5 w-3.5" />
                  Cart ({cartCount})
                </Link>
              )}
            </div>

            {/* Search & filters */}
            <div className="mt-4 flex flex-col gap-2.5 sm:flex-row sm:items-center">
              <div className="relative flex-1 sm:max-w-sm">
                <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400" />
                <input
                  value={q}
                  onChange={(e) => setQ(e.target.value)}
                  placeholder="Search restaurants or cuisines…"
                  className="input-field rounded-xl pl-10"
                />
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  aria-label="Filter by city"
                  className="input-field w-auto min-w-[130px] rounded-xl"
                >
                  {CITIES.map((c) => (
                    <option key={c} value={c}>
                      {c || 'All cities'}
                    </option>
                  ))}
                </select>
                <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-ink-200 bg-white px-3.5 py-2.5 text-xs font-semibold text-ink-700">
                  <input
                    type="checkbox"
                    checked={onlyOpen}
                    onChange={(e) => setOnlyOpen(e.target.checked)}
                    className="h-4 w-4 rounded accent-brand-600"
                  />
                  Open now
                </label>
              </div>
            </div>

            {/* Horizontal cuisine chips */}
            <div className="no-scrollbar mt-3 flex gap-2 overflow-x-auto pb-1">
              {CUISINES.map((c) => {
                const active = cuisine === c
                return (
                  <button
                    key={c}
                    type="button"
                    onClick={() => setCuisine(c)}
                    className={`shrink-0 rounded-full border px-3.5 py-1.5 text-xs font-semibold transition ${
                      active
                        ? 'border-ink-950 bg-ink-950 text-white'
                        : 'border-ink-200 bg-white text-ink-700 hover:border-brand-300'
                    }`}
                  >
                    {c}
                  </button>
                )
              })}
            </div>
          </div>

          {loading ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {[1, 2, 3, 4, 5, 6].map((n) => (
                <div key={n} className="card overflow-hidden">
                  <div className="aspect-[16/9] animate-pulse bg-ink-100" />
                  <div className="space-y-2 p-4">
                    <div className="h-4 w-2/3 animate-pulse rounded bg-ink-100" />
                    <div className="h-3 w-1/2 animate-pulse rounded bg-ink-100" />
                  </div>
                </div>
              ))}
            </div>
          ) : restaurants.length === 0 ? (
            <div className="card py-14 text-center text-sm text-ink-500">
              No restaurants matched your filters. Try another city or cuisine.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {restaurants.map((r) => (
                <button
                  key={r.id}
                  type="button"
                  onClick={() => openMenu(r.id)}
                  className="card group overflow-hidden text-left transition hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-elevated"
                >
                  <div className="relative aspect-[16/9] w-full overflow-hidden bg-warm-100">
                    <FoodImage
                      src={getCuisineImage(r.cuisine)}
                      alt={r.name}
                      cuisine={r.cuisine}
                      className={`h-full w-full transition duration-300 group-hover:scale-[1.03] ${
                        !r.is_open ? 'grayscale opacity-75' : ''
                      }`}
                    />
                    <div className="absolute inset-x-0 bottom-0 h-12 bg-gradient-to-t from-black/50 to-transparent" />
                    {!r.is_open && (
                      <div className="absolute left-3 top-3 rounded-lg bg-ink-950/85 px-2.5 py-1 text-[11px] font-bold text-white">
                        Currently Closed
                      </div>
                    )}
                    <div className="absolute bottom-2.5 left-3 inline-flex items-center gap-1 rounded-lg bg-white/95 px-2 py-0.5 text-[11px] font-bold text-ink-900 shadow-sm">
                      <Clock className="h-3 w-3 text-brand-600" />
                      {r.eta_minutes} min
                    </div>
                  </div>
                  <div className="p-4">
                    <div className="flex items-start justify-between gap-2">
                      <h2 className="truncate font-display text-base font-bold text-ink-950">
                        {r.name}
                      </h2>
                      <span className="inline-flex shrink-0 items-center gap-0.5 rounded-lg bg-emerald-600 px-1.5 py-0.5 text-xs font-bold text-white">
                        {r.rating.toFixed(1)}
                        <Star className="h-3 w-3 fill-white text-white" />
                      </span>
                    </div>
                    <div className="mt-1 flex items-center gap-1.5 text-xs text-ink-500">
                      <span>{r.cuisine}</span>
                      <span>·</span>
                      <span>{r.city}</span>
                      <span>·</span>
                      <span>{'₹'.repeat(r.price_band)}</span>
                    </div>
                    <p className="mt-1.5 line-clamp-1 text-xs text-ink-600">{r.description}</p>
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
