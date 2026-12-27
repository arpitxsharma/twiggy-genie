import React, { useState } from 'react'
import {
  Star,
  Clock,
  Flame,
  Plus,
  CheckCircle2,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
} from 'lucide-react'
import type { DishRecommendation } from '../types'
import { ConstraintLedger } from './ConstraintLedger'
import { FoodImage } from './FoodImage'
import { getDishImage } from '../lib/foodImages'

interface Props {
  dish: DishRecommendation
  onAdd: (dishId: string, dishName: string) => void
  adding?: boolean
  devMode?: boolean
}

export function DishCard({ dish, onAdd, adding, devMode = false }: Props) {
  const [showProof, setShowProof] = useState(false)

  const vegBadge =
    dish.veg_type === 'veg'
      ? { label: dish.jain_friendly ? 'Jain' : 'Veg', dot: 'bg-emerald-600', border: 'border-emerald-600' }
      : dish.veg_type === 'egg'
      ? { label: 'Egg', dot: 'bg-amber-500', border: 'border-amber-500' }
      : { label: 'Non-Veg', dot: 'bg-rose-600', border: 'border-rose-600' }

  const allergenChecks = (dish.constraints || []).filter((c) => c.name.startsWith('No '))
  const hasFailedAllergen = allergenChecks.some((c) => c.status === 'FAILED')
  const hasUnknownAllergen =
    dish.allergen_data_status === 'UNKNOWN_EMPTY' && dish.has_unknown_safety
  const verifiedAllergens = allergenChecks.filter((c) => c.status === 'VERIFIED')

  return (
    <article className="card group flex flex-col overflow-hidden transition hover:border-brand-200 hover:shadow-elevated">
      {/* Food Image Header */}
      <div className="relative aspect-[16/10] w-full overflow-hidden bg-warm-100">
        <FoodImage
          src={getDishImage(dish.name, dish.restaurant_cuisine)}
          alt={dish.name}
          cuisine={dish.restaurant_cuisine}
          className="h-full w-full transition duration-300 group-hover:scale-[1.03]"
        />
        <div className="absolute inset-x-0 bottom-0 h-14 bg-gradient-to-t from-black/55 to-transparent" />

        <div className="absolute left-2.5 top-2.5 flex items-center gap-1.5">
          <span
            className={`inline-flex h-5 w-5 items-center justify-center rounded-md border bg-white/95 shadow-sm ${vegBadge.border}`}
            title={vegBadge.label}
          >
            <span className={`h-2 w-2 rounded-full ${vegBadge.dot}`} />
          </span>
          {dish.jain_friendly && (
            <span className="rounded-md bg-emerald-700/95 px-2 py-0.5 text-[10px] font-bold text-white shadow-sm">
              Jain
            </span>
          )}
        </div>

        <div className="absolute right-2.5 top-2.5 inline-flex items-center gap-1 rounded-lg bg-white/95 px-2 py-0.5 text-xs font-bold text-ink-900 shadow-sm">
          <Star className="h-3 w-3 fill-emerald-600 text-emerald-600" />
          {dish.rating.toFixed(1)}
        </div>

        <div className="absolute bottom-2 left-2.5 right-2.5 flex items-center justify-between text-[11px] font-semibold text-white">
          <span className="inline-flex items-center gap-1 drop-shadow">
            <Clock className="h-3.5 w-3.5" />
            {dish.eta_minutes} min
          </span>
          {dish.spice_level > 0 && (
            <span className="inline-flex items-center gap-0.5 drop-shadow">
              <Flame className="h-3.5 w-3.5 text-amber-300" />
              {dish.spice_level >= 4 ? 'Spicy' : dish.spice_level >= 2 ? 'Medium' : 'Mild'}
            </span>
          )}
        </div>
      </div>

      {/* Card Body */}
      <div className="flex flex-1 flex-col p-3.5">
        <div className="min-w-0">
          <h3 className="truncate font-display text-sm font-bold text-ink-950">{dish.name}</h3>
          <p className="mt-0.5 truncate text-xs text-ink-500">
            {dish.restaurant_name} · {dish.restaurant_cuisine}
          </p>
        </div>

        {/* Simple, honest dietary & allergen indicators */}
        <div className="mt-2.5 flex flex-wrap gap-1.5">
          {dish.eligible && (
            <span className="inline-flex items-center gap-1 rounded-full bg-verified-50 px-2 py-0.5 text-[11px] font-semibold text-verified-700">
              <CheckCircle2 className="h-3 w-3 shrink-0" />
              Matches {dish.jain_friendly ? 'Jain' : vegBadge.label}
            </span>
          )}

          {hasFailedAllergen && (
            <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-700">
              <AlertTriangle className="h-3 w-3 shrink-0" />
              Contains allergen
            </span>
          )}

          {!hasFailedAllergen && hasUnknownAllergen && (
            <span
              className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-semibold text-amber-800"
              title="This dish has no allergen tags listed. Check with the restaurant before ordering if you have a severe allergy."
            >
              <AlertTriangle className="h-3 w-3 shrink-0" />
              Allergen info unavailable
            </span>
          )}

          {!hasFailedAllergen && !hasUnknownAllergen && verifiedAllergens.length > 0 && (
            <span className="inline-flex items-center gap-1 rounded-full bg-verified-50 px-2 py-0.5 text-[11px] font-semibold text-verified-700">
              <CheckCircle2 className="h-3 w-3 shrink-0" />
              {verifiedAllergens.map((a) => a.name).join(' · ')}
            </span>
          )}

          {dish.nutrition && (
            <span
              className="inline-flex items-center gap-1 rounded-full bg-sky-50 px-2 py-0.5 text-[11px] font-semibold text-sky-800"
              title="Based on dish name/ingredients — exact protein and sugar grams are not provided by the restaurant."
            >
              {dish.nutrition.protein_tier === 'high_indicator'
                ? 'Protein-rich (est.)'
                : dish.nutrition.protein_tier === 'moderate_indicator'
                ? 'Moderate protein (est.)'
                : 'Nutrition unverified'}
            </span>
          )}
        </div>

        {/* Price + Add CTA */}
        <div className="mt-auto flex items-center justify-between gap-2 border-t border-ink-100 pt-3 mt-3">
          <div>
            <div className="font-display text-base font-extrabold text-ink-950">₹{dish.price}</div>
            {devMode && (
              <div className="font-mono text-[10px] text-ink-400">{dish.dish_id}</div>
            )}
          </div>
          <button
            type="button"
            disabled={adding || !dish.eligible}
            onClick={() => onAdd(dish.dish_id, dish.name)}
            className={`inline-flex items-center gap-1 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
              dish.eligible
                ? 'bg-brand-600 text-white shadow-sm hover:bg-brand-700 active:scale-[0.98]'
                : 'cursor-not-allowed bg-ink-100 text-ink-400'
            }`}
          >
            {dish.eligible ? (
              <>
                <Plus className="h-3.5 w-3.5" />
                Add
              </>
            ) : (
              'Unavailable'
            )}
          </button>
        </div>

        {/* Developer / Judge proof ledger — hidden during normal customer use */}
        {devMode && (
          <div className="mt-2 border-t border-dashed border-ink-200 pt-2">
            <button
              type="button"
              onClick={() => setShowProof((v) => !v)}
              className="inline-flex items-center gap-1 text-[11px] font-semibold text-brand-700 hover:underline"
            >
              {showProof ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
              {showProof ? 'Hide Constraint Ledger' : 'Inspect Constraint Ledger'}
            </button>
            {showProof && (
              <div className="mt-2">
                <ConstraintLedger checks={dish.constraints} />
              </div>
            )}
          </div>
        )}
      </div>
    </article>
  )
}
