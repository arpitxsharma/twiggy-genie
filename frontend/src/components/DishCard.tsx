import React, { useState } from 'react'
import { Star, Clock, Flame, Plus, ChevronDown, ChevronUp, AlertTriangle } from 'lucide-react'
import type { DishRecommendation } from '../types'
import { ConstraintLedger } from './ConstraintLedger'

interface Props {
  dish: DishRecommendation
  onAdd: (dishId: string) => void
  adding?: boolean
}

export function DishCard({ dish, onAdd, adding }: Props) {
  const [showProof, setShowProof] = useState(false)

  const vegBadge =
    dish.veg_type === 'veg'
      ? { label: dish.jain_friendly ? 'Jain' : 'Veg', dot: 'bg-emerald-600', border: 'border-emerald-600' }
      : dish.veg_type === 'egg'
      ? { label: 'Egg', dot: 'bg-amber-500', border: 'border-amber-500' }
      : { label: 'Non-Veg', dot: 'bg-rose-600', border: 'border-rose-600' }

  return (
    <article className="rounded-2xl border border-ink-200/80 bg-white p-3.5 shadow-sm transition hover:border-brand-200 hover:shadow-card">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-1.5">
            <span
              className={`inline-flex h-3.5 w-3.5 items-center justify-center rounded-[3px] border ${vegBadge.border}`}
              title={vegBadge.label}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${vegBadge.dot}`} />
            </span>
            <h3 className="truncate text-sm font-bold text-ink-950">{dish.name}</h3>
            {dish.jain_friendly && (
              <span className="rounded-full bg-verified-50 px-1.5 py-0.5 text-[10px] font-bold text-verified-700">
                Jain
              </span>
            )}
          </div>
          <div className="mt-0.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-ink-500">
            <span className="font-medium text-ink-700">{dish.restaurant_name}</span>
            <span>· {dish.restaurant_cuisine}</span>
            <span className="flex items-center gap-0.5 text-ink-700">
              <Star className="h-3 w-3 fill-amber-400 text-amber-400" />
              {dish.rating}
            </span>
          </div>
        </div>

        <div className="flex flex-col items-end gap-1.5">
          <div className="text-base font-extrabold text-ink-950">₹{dish.price}</div>
          <button
            type="button"
            disabled={adding || !dish.eligible}
            onClick={() => onAdd(dish.dish_id)}
            className="inline-flex items-center gap-1 rounded-lg bg-brand-600 px-2.5 py-1.5 text-xs font-bold text-white transition hover:bg-brand-700 disabled:cursor-not-allowed disabled:bg-ink-200 disabled:text-ink-500"
          >
            <Plus className="h-3.5 w-3.5" />
            {dish.eligible ? 'Add' : 'Blocked'}
          </button>
        </div>
      </div>

      <div className="mt-2.5 flex flex-wrap items-center gap-2 text-[11px] text-ink-600">
        <span className="inline-flex items-center gap-1 rounded-md bg-ink-100 px-2 py-0.5 font-medium">
          <Clock className="h-3 w-3 text-brand-600" />
          {dish.eta_minutes} min
        </span>
        <span className="inline-flex items-center gap-1 rounded-md bg-ink-100 px-2 py-0.5 font-medium">
          <Flame className="h-3 w-3 text-orange-500" />
          Spice {dish.spice_level}/5
        </span>
        {dish.allergen_data_status === 'UNKNOWN_EMPTY' && dish.has_unknown_safety && (
          <span className="inline-flex items-center gap-1 rounded-md bg-amber-50 px-2 py-0.5 font-semibold text-amber-800">
            <AlertTriangle className="h-3 w-3" />
            Allergens unverified
          </span>
        )}
      </div>

      <p className="mt-2 text-[11px] text-ink-500">{dish.rank_explanation}</p>

      <div className="mt-2.5">
        <ConstraintLedger checks={dish.constraints.slice(0, 4)} compact />
      </div>

      <button
        type="button"
        onClick={() => setShowProof((v) => !v)}
        className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-brand-700 hover:underline"
      >
        {showProof ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
        {showProof ? 'Hide full proof ledger' : 'View proof & evidence sources'}
      </button>

      {showProof && (
        <div className="mt-2">
          <ConstraintLedger checks={dish.constraints} />
        </div>
      )}
    </article>
  )
}
