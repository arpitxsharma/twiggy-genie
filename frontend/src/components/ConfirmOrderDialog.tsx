import React, { useEffect, useRef, useState } from 'react'
import { ShieldCheck, AlertTriangle, Clock, MapPin, CheckCircle2, X } from 'lucide-react'
import type { OrderPreview } from '../types'

interface Props {
  preview: OrderPreview | null
  open: boolean
  loading: boolean
  onClose: () => void
  onConfirm: (confirmationId: string, confirmHighValue: boolean) => void
}

export function ConfirmOrderDialog({ preview, open, loading, onClose, onConfirm }: Props) {
  const ref = useRef<HTMLDialogElement>(null)
  const [highValueAck, setHighValueAck] = useState(false)

  useEffect(() => {
    setHighValueAck(false)
  }, [preview?.confirmation_id])

  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (open && preview) {
      if (!dialog.open) dialog.showModal()
    } else if (dialog.open) {
      dialog.close()
    }
  }, [open, preview])

  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    const handleClose = () => {
      dialog.returnValue = ''
      onClose()
    }
    dialog.addEventListener('close', handleClose)
    return () => dialog.removeEventListener('close', handleClose)
  }, [onClose])

  if (!preview) return null

  const needsHvAck = preview.requires_high_value_confirmation
  const canSubmit = !loading && (!needsHvAck || highValueAck)

  return (
    <dialog
      ref={ref}
      aria-labelledby="confirm-order-title"
      className="w-[min(94vw,540px)] rounded-2xl border border-ink-200 bg-white p-0 text-ink-900 shadow-elevated"
    >
      <div className="flex items-start justify-between border-b border-ink-200/80 px-5 py-4">
        <div>
          <h1 id="confirm-order-title" className="font-display text-lg font-bold text-ink-950">
            Approve Exact Order Preview
          </h1>
          <p className="mt-0.5 text-xs text-ink-500">
            Bound to cart v{preview.cart_version} · ID{' '}
            <code className="rounded bg-ink-100 px-1 py-0.5 font-mono text-[11px] text-ink-700">
              {preview.confirmation_id}
            </code>
          </p>
        </div>
        <button
          type="button"
          onClick={() => ref.current?.close()}
          aria-label="Close order preview"
          className="rounded-lg p-1.5 text-ink-400 hover:bg-ink-100 hover:text-ink-700"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="space-y-4 px-5 py-4">
        <div className="flex flex-wrap items-center gap-3 rounded-xl bg-warm-50 px-3.5 py-2.5 text-xs text-ink-700">
          <span className="font-bold text-ink-950">{preview.restaurant_name}</span>
          <span className="flex items-center gap-1">
            <Clock className="h-3.5 w-3.5 text-brand-600" />~{preview.estimated_eta_minutes} min
          </span>
          <span className="flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5 text-ink-500" />
            {preview.delivery_address}
          </span>
        </div>

        <ul className="divide-y divide-ink-100 rounded-xl border border-ink-200/80">
          {preview.items.map((item) => (
            <li key={item.dish_id} className="flex items-center justify-between px-3.5 py-2.5 text-sm">
              <div>
                <div className="font-semibold text-ink-900">
                  {item.quantity}× {item.dish_name}
                </div>
                <div className="text-xs text-ink-500">₹{item.unit_price} each</div>
              </div>
              <div className="font-semibold text-ink-900">₹{item.line_total}</div>
            </li>
          ))}
        </ul>

        <div className="space-y-1 rounded-xl border border-ink-200/70 bg-ink-50/50 p-3 text-sm">
          <div className="flex justify-between text-ink-600">
            <span>Subtotal</span>
            <span>₹{preview.subtotal}</span>
          </div>
          <div className="flex justify-between text-ink-600">
            <span>Delivery fee</span>
            <span>₹{preview.delivery_fee}</span>
          </div>
          <div className="flex justify-between text-ink-600">
            <span>Taxes (5% GST)</span>
            <span>₹{preview.taxes}</span>
          </div>
          <div className="flex justify-between border-t border-ink-200 pt-2 text-base font-extrabold text-ink-950">
            <span>Total to pay</span>
            <span>₹{preview.total_amount}</span>
          </div>
        </div>

        {preview.safety_summary?.length > 0 && (
          <div className="rounded-xl border border-verified-100 bg-verified-50/70 p-3 text-xs text-verified-700">
            <div className="mb-1 flex items-center gap-1.5 font-bold">
              <ShieldCheck className="h-4 w-4" />
              Backend Revalidation Summary
            </div>
            <ul className="space-y-0.5 pl-5 list-disc">
              {preview.safety_summary.map((line, i) => (
                <li key={i}>{line}</li>
              ))}
            </ul>
          </div>
        )}

        {preview.budget_warning && (
          <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs font-medium text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
            <span>{preview.budget_warning}</span>
          </div>
        )}

        {needsHvAck && (
          <label className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
            <input
              type="checkbox"
              checked={highValueAck}
              onChange={(e) => setHighValueAck(e.target.checked)}
              className="mt-0.5 h-4 w-4 rounded border-amber-400 text-brand-600 focus:ring-brand-500"
            />
            <span>
              <span className="flex items-center gap-1 font-bold">
                <AlertTriangle className="h-3.5 w-3.5 text-amber-700" />
                High-value order confirmation (&gt; ₹2,000)
              </span>
              I explicitly authorize placing this order for <strong>₹{preview.total_amount}</strong>.
            </span>
          </label>
        )}
      </div>

      <div className="flex items-center justify-end gap-2.5 border-t border-ink-200/80 px-5 py-3.5">
        <button
          type="button"
          autoFocus
          onClick={() => ref.current?.close()}
          className="btn-secondary"
        >
          Cancel
        </button>
        <button
          type="button"
          disabled={!canSubmit}
          onClick={() => onConfirm(preview.confirmation_id, needsHvAck ? highValueAck : false)}
          className="btn-primary"
        >
          <CheckCircle2 className="h-4 w-4" />
          {loading ? 'Placing order...' : `Confirm & Place (₹${preview.total_amount})`}
        </button>
      </div>
    </dialog>
  )
}
