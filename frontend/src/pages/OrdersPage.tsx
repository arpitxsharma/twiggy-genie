import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { PackageCheck, RefreshCw, MapPin, Clock, XCircle } from 'lucide-react'
import { api, ApiError } from '../lib/api'
import type { Order } from '../types'
import { OrderTimeline } from '../components/OrderTimeline'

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
      await api.cancelOrder(orderId, 'Cancelled from order tracker')
      await load()
    } catch (err) {
      if (err instanceof ApiError) setError(err.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-6 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-ink-950">Order Tracking</h1>
          <p className="text-sm text-ink-500">
            Live order lifecycle simulator (PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED).
          </p>
        </div>
        <button type="button" onClick={load} className="btn-secondary py-2 text-xs">
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {error && (
        <div role="alert" className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="py-16 text-center text-sm text-ink-500">Loading your orders…</div>
      ) : orders.length === 0 ? (
        <div className="card flex flex-col items-center py-16 text-center">
          <PackageCheck className="mb-3 h-10 w-10 text-ink-300" />
          <p className="font-semibold text-ink-700">No orders yet</p>
          <p className="mt-1 text-sm text-ink-500">Place your first verified order through Genie Chat.</p>
          <Link to="/app" className="btn-primary mt-4">
            Go to Genie Chat
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((o) => (
            <article key={o.order_id} className="card p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold text-ink-950">{o.order_id}</span>
                    <span className="rounded-full bg-brand-50 px-2.5 py-0.5 text-[11px] font-bold text-brand-700">
                      {o.status}
                    </span>
                    {o.high_value_acknowledged && (
                      <span className="rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                        High-value verified
                      </span>
                    )}
                  </div>
                  <div className="mt-1 text-base font-bold text-ink-900">{o.restaurant_name}</div>
                  <div className="mt-1 flex flex-wrap gap-3 text-xs text-ink-500">
                    <span className="flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5 text-brand-600" />
                      ETA ~{o.estimated_eta_minutes} min
                    </span>
                    <span className="flex items-center gap-1">
                      <MapPin className="h-3.5 w-3.5" />
                      {o.delivery_address}
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-xl font-extrabold text-ink-950">₹{o.total_amount}</div>
                  {o.can_cancel && (
                    <button
                      type="button"
                      disabled={busyId === o.order_id}
                      onClick={() => handleCancel(o.order_id)}
                      className="mt-2 inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100"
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

              <div className="mt-4 grid gap-3 border-t border-ink-100 pt-4 sm:grid-cols-2">
                <div className="text-xs">
                  <div className="mb-1 font-bold uppercase tracking-wider text-ink-500">Items</div>
                  <ul className="space-y-1 text-ink-700">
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
                <div className="text-xs">
                  <div className="mb-1 font-bold uppercase tracking-wider text-ink-500">Timeline Log</div>
                  <ul className="space-y-1 text-ink-600">
                    {o.events.map((ev, i) => (
                      <li key={i}>
                        <span className="font-mono font-semibold text-ink-800">{ev.status}</span> — {ev.note}
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
