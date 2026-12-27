import React from 'react'
import { ShoppingBag, Plus, Minus, Trash2, Clock, AlertTriangle, ArrowRight } from 'lucide-react'
import type { Cart } from '../types'

interface Props {
  cart: Cart | null
  busy?: boolean
  devMode?: boolean
  onUpdateQty: (dishId: string, qty: number) => void
  onClear: () => void
  onPreview: () => void
}

export function CartPanel({ cart, busy, devMode = false, onUpdateQty, onClear, onPreview }: Props) {
  const isEmpty = !cart || cart.items.length === 0

  return (
    <aside className="card flex flex-col overflow-hidden" aria-label="Your cart">
      <div className="flex items-center justify-between border-b border-ink-200/80 bg-warm-50/80 px-4 py-3.5">
        <div className="flex items-center gap-2">
          <ShoppingBag className="h-4 w-4 text-brand-600" />
          <h2 className="font-display text-sm font-bold text-ink-950">Your Cart</h2>
          {cart && cart.item_count > 0 && (
            <span className="rounded-full bg-brand-600 px-2 py-0.5 text-[11px] font-bold text-white">
              {cart.item_count}
            </span>
          )}
        </div>
        {!isEmpty && (
          <button
            type="button"
            disabled={busy}
            onClick={onClear}
            className="text-xs font-semibold text-ink-500 transition hover:text-rose-600"
          >
            Clear
          </button>
        )}
      </div>

      {isEmpty ? (
        <div className="flex flex-1 flex-col items-center justify-center px-6 py-12 text-center">
          <div className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-warm-100 text-ink-400">
            <ShoppingBag className="h-6 w-6" />
          </div>
          <p className="font-display text-sm font-bold text-ink-800">Good food is waiting</p>
          <p className="mt-1 max-w-[220px] text-xs leading-relaxed text-ink-500">
            Ask Genie for a recommendation or browse restaurants to add dishes to your order.
          </p>
        </div>
      ) : (
        <>
          <div className="border-b border-ink-100 px-4 py-2.5 text-xs">
            <div className="font-bold text-ink-950">{cart.restaurant_name}</div>
            <div className="mt-0.5 flex items-center gap-2 text-ink-500">
              <span className="inline-flex items-center gap-1">
                <Clock className="h-3.5 w-3.5 text-brand-600" />
                Delivery in ~{cart.estimated_eta_minutes} min
              </span>
              {devMode && <span className="font-mono text-[10px] text-ink-400">· v{cart.version}</span>}
            </div>
          </div>

          <div className="max-h-[340px] flex-1 divide-y divide-ink-100 overflow-y-auto px-4">
            {cart.items.map((item) => (
              <div key={item.dish_id} className="py-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="truncate text-sm font-semibold text-ink-900">{item.dish_name}</div>
                    <div className="text-xs text-ink-500">₹{item.unit_price} each</div>
                  </div>
                  <div className="shrink-0 text-sm font-bold text-ink-950">₹{item.line_total}</div>
                </div>

                {item.safety_note && (
                  <div className="mt-1.5 flex items-start gap-1.5 rounded-lg bg-amber-50 px-2.5 py-1.5 text-[11px] text-amber-800">
                    <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0" />
                    <span>Allergen details unavailable — check with the restaurant if needed.</span>
                  </div>
                )}

                <div className="mt-2.5 flex items-center justify-between">
                  <div className="inline-flex items-center rounded-xl border border-ink-200 bg-white shadow-sm">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onUpdateQty(item.dish_id, item.quantity - 1)}
                      aria-label={`Decrease quantity of ${item.dish_name}`}
                      className="px-2.5 py-1.5 text-ink-600 hover:bg-ink-50"
                    >
                      {item.quantity === 1 ? (
                        <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                      ) : (
                        <Minus className="h-3.5 w-3.5" />
                      )}
                    </button>
                    <span className="min-w-[28px] text-center text-xs font-bold">{item.quantity}</span>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onUpdateQty(item.dish_id, item.quantity + 1)}
                      aria-label={`Increase quantity of ${item.dish_name}`}
                      className="px-2.5 py-1.5 text-ink-600 hover:bg-ink-50"
                    >
                      <Plus className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  {devMode && (
                    <span className="font-mono text-[10px] text-ink-400">{item.dish_id}</span>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-2 border-t border-ink-200/80 bg-ink-50/60 p-4 text-xs">
            <div className="flex justify-between text-ink-600">
              <span>Item total</span>
              <span>₹{cart.subtotal}</span>
            </div>
            <div className="flex justify-between text-ink-600">
              <span>Delivery fee</span>
              <span>₹{cart.delivery_fee}</span>
            </div>
            <div className="flex justify-between text-ink-600">
              <span>Taxes &amp; GST</span>
              <span>₹{cart.taxes}</span>
            </div>
            <div className="flex justify-between border-t border-ink-200 pt-2 text-sm font-extrabold text-ink-950">
              <span>To pay</span>
              <span>₹{cart.total_amount}</span>
            </div>

            {cart.budget_warning && (
              <div className="flex items-start gap-1.5 rounded-xl border border-amber-200 bg-amber-50 p-2.5 text-[11px] font-medium text-amber-900">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                <span>
                  This is ₹{cart.total_amount - (cart.user_budget || 0)} above your usual ₹{cart.user_budget} budget.
                </span>
              </div>
            )}

            {cart.requires_high_value_confirmation && (
              <div className="flex items-start gap-1.5 rounded-xl border border-amber-200 bg-amber-50 p-2.5 text-[11px] font-medium text-amber-900">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                <span>Large order (over ₹2,000) — we’ll ask you to confirm once more before placing.</span>
              </div>
            )}

            <button
              type="button"
              disabled={busy}
              onClick={onPreview}
              className="btn-primary mt-1.5 w-full rounded-xl py-3"
            >
              Review &amp; Checkout
              <ArrowRight className="h-4 w-4" />
            </button>
          </div>
        </>
      )}
    </aside>
  )
}
