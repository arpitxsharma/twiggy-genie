import React from 'react'
import { CheckCircle2, XCircle, AlertTriangle, Sparkles, ShieldAlert } from 'lucide-react'
import type { ConstraintCheck, ConstraintStatus } from '../types'

const STATUS_STYLE: Record<
  ConstraintStatus,
  { bg: string; text: string; border: string; icon: React.ComponentType<{ className?: string }> }
> = {
  VERIFIED: {
    bg: 'bg-verified-50',
    text: 'text-verified-700',
    border: 'border-verified-100',
    icon: CheckCircle2,
  },
  MATCHED: {
    bg: 'bg-sky-50',
    text: 'text-sky-700',
    border: 'border-sky-200',
    icon: Sparkles,
  },
  UNKNOWN: {
    bg: 'bg-amber-50',
    text: 'text-amber-800',
    border: 'border-amber-200',
    icon: AlertTriangle,
  },
  FAILED: {
    bg: 'bg-rose-50',
    text: 'text-rose-700',
    border: 'border-rose-200',
    icon: XCircle,
  },
}

export function ConstraintBadge({ check }: { check: ConstraintCheck }) {
  const s = STATUS_STYLE[check.status] || STATUS_STYLE.UNKNOWN
  const Icon = s.icon
  return (
    <span
      title={`${check.reason} (source: ${check.evidence_source})`}
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${s.bg} ${s.text} ${s.border}`}
    >
      <Icon className="h-3 w-3 shrink-0" />
      <span>{check.name}:</span>
      <span className="uppercase tracking-wide">{check.status}</span>
    </span>
  )
}

export function ConstraintLedger({
  checks,
  compact = false,
}: {
  checks: ConstraintCheck[]
  compact?: boolean
}) {
  if (!checks || checks.length === 0) return null

  if (compact) {
    return (
      <div className="flex flex-wrap gap-1.5">
        {checks.map((c, idx) => (
          <ConstraintBadge key={`${c.name}-${idx}`} check={c} />
        ))}
      </div>
    )
  }

  return (
    <div className="rounded-xl border border-ink-200 bg-ink-50/60 p-3">
      <div className="mb-2 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-ink-600">
        <ShieldAlert className="h-3.5 w-3.5 text-brand-600" />
        Constraint Ledger (Deterministic Evidence)
      </div>
      <div className="space-y-1.5">
        {checks.map((c, idx) => {
          const s = STATUS_STYLE[c.status] || STATUS_STYLE.UNKNOWN
          const Icon = s.icon
          return (
            <div
              key={`${c.name}-${idx}`}
              className="flex items-start justify-between gap-3 rounded-lg border border-ink-200/70 bg-white px-2.5 py-2 text-xs"
            >
              <div className="flex items-start gap-2">
                <Icon className={`mt-0.5 h-3.5 w-3.5 shrink-0 ${s.text}`} />
                <div>
                  <div className="font-semibold text-ink-900">
                    {c.name}{' '}
                    <span className="ml-1 rounded bg-ink-100 px-1.5 py-0.5 text-[10px] font-medium text-ink-500">
                      {c.kind}
                    </span>
                  </div>
                  <div className="text-ink-600">{c.reason}</div>
                  <div className="mt-0.5 font-mono text-[10px] text-ink-400">
                    source: {c.evidence_source}
                  </div>
                </div>
              </div>
              <span
                className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${s.bg} ${s.text} ${s.border}`}
              >
                {c.status}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
