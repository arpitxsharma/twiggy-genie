import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { PackageCheck, RefreshCw, MapPin, Clock, XCircle, UtensilsCrossed } from 'lucide-react'
import { api, ApiError } from '../lib/api'
import type { Order } from '../types'
import { OrderTimeline } from '../components/OrderTimeline'
import { ORDER_STATUS_META } from '../lib/friendly'

export function OrdersPage() {
  const [orders, setOrders] = useState<Order[]>([])
  const [loading, setLoading] = useState(true)
  const [busyId, setBusyId] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    try {
      const list = await api.orders()
      setOrders(list)
    } catch (err) {
      if (err instanceof ApiError) setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    const id = window.setInterval(load, 5000)
    return () => window.clearInterval(id)
  }, [])

  const handleCancel = async (orderId: string) => {
    setBusyId(orderId)
    setError(null)
    try {
      await api.cancelOrder(orderId, 'Cancelled by customer')
      await load()
    } catch (err) {
      if (err instanceof ApiError) setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="mx-auto max-w-4xl px-4 pb-24 pt-5 sm:px-6 md:pb-10">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-ink-950 sm:text-3xl">
            Your Orders
          </h1>
          <p className="mt-0.5 text-sm text-ink-500">
            Track live delivery progress and view your past meals.
          </p>
        </div>
        <button type="button" onClick={load} className="btn-secondary rounded-xl py-2 text-xs">
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700"
        >
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-16 text-center text-sm text-ink-500">Loading your orders…</div>
      ) : orders.length === 0 ? (
        <div className="card flex flex-col items-center px-6 py-16 text-center">
          <div className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-warm-100 text-ink-400">
            <UtensilsCrossed className="h-7 w-7" />
          </div>
          <p className="font-display text-base font-bold text-ink-900">No orders yet</p>
          <p className="mt-1 max-w-sm text-sm text-ink-500">
            When you place an order with Genie or from Browse, you can follow every step right here.
          </p>
          <Link to="/app" className="btn-primary mt-5 rounded-xl">
            <PackageCheck className="h-4 w-4" />
            Order with Genie
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((o) => {
            const meta = ORDER_STATUS_META[o.status] || ORDER_STATUS_META.PLACED
            return (
              <article key={o.order_id} className="card p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${meta.badgeClass}`}
                      >
                        {meta.label}
                      </span>
                      <span className="text-xs text-ink-400">{o.order_id}</span>
                    </div>
                    <h2 className="mt-2 font-display text-lg font-extrabold text-ink-950">
                      {o.restaurant_name}
                    </h2>
                    <p className="text-sm text-ink-600">{meta.headline}</p>
                    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-500">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3.5 w-3.5 text-brand-600" />
                        Estimated delivery ~{o.estimated_eta_minutes} min
                      </span>
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="h-3.5 w-3.5" />
                        {o.delivery_address}
                      </span>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-display text-xl font-extrabold text-ink-950">
                      ₹{o.total_amount}
                    </div>
                    {o.can_cancel && (
                      <button
                        type="button"
                        disabled={busyId === o.order_id}
                        onClick={() => handleCancel(o.order_id)}
                        className="mt-2 inline-flex items-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 transition hover:bg-rose-100"
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Cancel order
                      </button>
                    )}
                  </div>
                </div>

                <div className="mt-5">
                  <OrderTimeline order={o} />
                </div>

                <div className="mt-5 border-t border-ink-100 pt-4">
                  <div className="mb-2 text-xs font-bold uppercase tracking-wider text-ink-500">
                    Order summary
                  </div>
                  <ul className="space-y-1.5 text-sm text-ink-800">
                    {o.items.map((it: any, i: number) => (
                      <li key={i} className="flex justify-between">
                        <span>
                          {it.quantity}× {it.dish_name}
                        </span>
                        <span className="font-semibold">₹{it.line_total}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
