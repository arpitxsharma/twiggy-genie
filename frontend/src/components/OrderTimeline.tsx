import React from 'react'
import { CheckCircle2, Clock, Utensils, Bike, Home, XCircle } from 'lucide-react'
import type { Order } from '../types'

const STEPS = [
  { key: 'PLACED', label: 'Placed', icon: CheckCircle2 },
  { key: 'ACCEPTED', label: 'Accepted', icon: Clock },
  { key: 'PREPARING', label: 'Preparing', icon: Utensils },
  { key: 'OUT_FOR_DELIVERY', label: 'On the way', icon: Bike },
  { key: 'DELIVERED', label: 'Delivered', icon: Home },
] as const

export function OrderTimeline({ order }: { order: Order }) {
  if (order.status === 'CANCELLED') {
    return (
      <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-semibold text-rose-700">
        <XCircle className="h-5 w-5" />
        <span>Order cancelled{order.cancelled_reason ? ` — ${order.cancelled_reason}` : ''}</span>
      </div>
    )
  }

  const activeIdx = STEPS.findIndex((s) => s.key === order.status)

  return (
    <div className="w-full">
      <div className="grid grid-cols-5 gap-1.5">
        {STEPS.map((step, idx) => {
          const done = idx <= activeIdx
          const current = idx === activeIdx
          const Icon = step.icon
          return (
            <div key={step.key} className="flex flex-col items-center text-center">
              <div
                className={`flex h-9 w-9 items-center justify-center rounded-full border-2 transition ${
                  current
                    ? 'border-brand-600 bg-brand-600 text-white shadow-sm'
                    : done
                    ? 'border-verified-600 bg-verified-50 text-verified-700'
                    : 'border-ink-200 bg-white text-ink-400'
                }`}
              >
                <Icon className="h-4 w-4" />
              </div>
              <span
                className={`mt-1.5 text-[11px] font-semibold ${
                  done ? 'text-ink-900' : 'text-ink-400'
                }`}
              >
                {step.label}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
