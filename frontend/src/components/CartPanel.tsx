import React from 'react'
import { ShoppingBag, Plus, Minus, Trash2, Clock, AlertTriangle, ShieldCheck } from 'lucide-react'
import type { Cart } from '../types'

interface Props {
  cart: Cart | null
  busy?: boolean
  onUpdateQty: (dishId: string, qty: number) => void
  onClear: () => void
  onPreview: () => void
}

export function CartPanel({ cart, busy, onUpdateQty, onClear, onPreview }: Props) {
  const isEmpty = !cart || cart.items.length === 0

  return (
    <aside className="card flex flex-col overflow-hidden" aria-label="Live cart">
      <div className="flex items-center justify-between border-b border-ink-200/80 bg-warm-50/70 px-4 py-3">
        <div className="flex items-center gap-2">
          <ShoppingBag className="h-4 w-4 text-brand-600" />
          <h2 className="font-display text-sm font-bold text-ink-950">Live Cart</h2>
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
            className="text-xs font-medium text-ink-500 hover:text-rose-600"
          >
            Clear
          </button>
        )}
      </div>

      {isEmpty ? (
        <div className="flex flex-1 flex-col items-center justify-center px-5 py-12 text-center">
          <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-warm-100 text-ink-400">
            <ShoppingBag className="h-6 w-6" />
          </div>
          <p className="text-sm font-semibold text-ink-700">Your cart is empty</p>
          <p className="mt-1 text-xs text-ink-500">
            Ask Genie for dishes or browse restaurants. Every item is verified against your diet &amp; allergies before adding.
          </p>
        </div>
      ) : (
        <>
          <div className="border-b border-ink-100 px-4 py-2.5 text-xs">
            <div className="font-bold text-ink-900">{cart.restaurant_name}</div>
            <div className="mt-0.5 flex items-center gap-2 text-ink-500">
              <span className="flex items-center gap-1">
                <Clock className="h-3 w-3 text-brand-600" />
                ETA ~{cart.estimated_eta_minutes} min
              </span>
              <span>· v{cart.version}</span>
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
                  <div className="text-sm font-bold text-ink-950">₹{item.line_total}</div>
                </div>

                {item.safety_note && (
                  <div className="mt-1.5 flex items-start gap-1 rounded-lg bg-amber-50 px-2 py-1 text-[10px] text-amber-800">
                    <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0" />
                    <span>{item.safety_note}</span>
                  </div>
                )}

                <div className="mt-2 flex items-center justify-between">
                  <div className="inline-flex items-center rounded-lg border border-ink-200 bg-white">
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onUpdateQty(item.dish_id, item.quantity - 1)}
                      aria-label={`Decrease quantity of ${item.dish_name}`}
                      className="px-2 py-1 text-ink-600 hover:bg-ink-50"
                    >
                      {item.quantity === 1 ? <Trash2 className="h-3.5 w-3.5 text-rose-500" /> : <Minus className="h-3.5 w-3.5" />}
                    </button>
                    <span className="min-w-[26px] text-center text-xs font-bold">{item.quantity}</span>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onUpdateQty(item.dish_id, item.quantity + 1)}
                      aria-label={`Increase quantity of ${item.dish_name}`}
                      className="px-2 py-1 text-ink-600 hover:bg-ink-50"
                    >
                      <Plus className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <span className="font-mono text-[10px] text-ink-400">{item.dish_id}</span>
                </div>
              </div>
            ))}
          </div>

          <div className="space-y-2 border-t border-ink-200/80 bg-ink-50/50 p-4 text-xs">
            <div className="flex justify-between text-ink-600">
              <span>Subtotal</span>
              <span>₹{cart.subtotal}</span>
            </div>
            <div className="flex justify-between text-ink-600">
              <span>Delivery fee</span>
              <span>₹{cart.delivery_fee}</span>
            </div>
            <div className="flex justify-between text-ink-600">
              <span>GST (5%)</span>
              <span>₹{cart.taxes}</span>
            </div>
            <div className="flex justify-between border-t border-ink-200 pt-2 text-sm font-extrabold text-ink-950">
              <span>Total</span>
              <span>₹{cart.total_amount}</span>
            </div>

            {cart.budget_warning && (
              <div className="flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50 p-2 text-[11px] font-medium text-amber-900">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                <span>{cart.budget_warning}</span>
              </div>
            )}

            {cart.requires_high_value_confirmation && (
              <div className="flex items-start gap-1.5 rounded-lg border border-amber-200 bg-amber-50 p-2 text-[11px] font-medium text-amber-900">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-700" />
                <span>Total exceeds ₹2,000 — an extra confirmation will be required.</span>
              </div>
            )}

            <button
              type="button"
              disabled={busy}
              onClick={onPreview}
              className="btn-primary mt-1 w-full"
            >
              <ShieldCheck className="h-4 w-4" />
              Preview &amp; Confirm Order
            </button>
          </div>
        </>
      )}
    </aside>
  )
}
