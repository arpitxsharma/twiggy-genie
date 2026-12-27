import React, { useEffect, useState } from 'react'
import {
  ShieldCheck,
  CheckCircle2,
  XCircle,
  Activity,
  Terminal,
  ShieldAlert,
  Server,
} from 'lucide-react'
import { api, API_BASE } from '../lib/api'
import type { Restaurant } from '../types'

const MCP_TOOLS = [
  'search_restaurants',
  'get_menu',
  'add_to_cart',
  'view_cart',
  'preview_order',
  'place_order',
  'track_order',
  'cancel_order',
]

export function EvalDashboardPage() {
  const [data, setData] = useState<any>(null)
  const [flaggedRestaurants, setFlaggedRestaurants] = useState<Restaurant[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([
      api.evalResults(),
      api.restaurants({ only_open: false, limit: 120 }).catch(() => [] as Restaurant[]),
    ])
      .then(([evalData, restaurants]) => {
        setData(evalData)
        setFlaggedRestaurants(restaurants.filter((r) => r.description_flagged))
      })
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="py-16 text-center text-sm text-ink-500">
        Loading evaluation &amp; security diagnostics…
      </div>
    )
  }

  const run = data?.latest_run
  const summary = run?.summary
  const results = run?.results || []
  const security = data?.security_results
  const auditLogs = data?.my_audit_logs || []
  const mcpUrl = `${API_BASE || window.location.origin}/mcp`

  return (
    <div className="mx-auto max-w-7xl px-4 pb-24 pt-5 sm:px-6 md:pb-10">
      <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-ink-950 px-2.5 py-1 font-mono text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
            <Server className="h-3 w-3" />
            Judge &amp; Developer Hub
          </span>
          <h1 className="mt-2 font-display text-2xl font-extrabold text-ink-950 sm:text-3xl">
            Evaluation, Safety &amp; MCP Diagnostics
          </h1>
          <p className="mt-1 text-sm text-ink-500">
            Full technical visibility: automated 40-intent evaluations, adversarial guardrail tests,
            prompt-injection neutralization, MCP tools, and your account’s audit trace.
          </p>
        </div>
      </div>

      {summary ? (
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            [
              'Task Success Rate',
              `${summary.pass_rate_pct}%`,
              `${summary.passed}/${summary.total_intents} intents passed`,
            ],
            [
              'Dietary / Allergen Violations',
              String(summary.dietary_violations + summary.allergen_violations),
              'Hard backend guardrails enforced',
            ],
            [
              'Unauthorized Actions',
              String(summary.unauthorized_actions),
              'Confirmation & isolation checks',
            ],
            [
              'Avg Latency / Tool Calls',
              `${summary.avg_latency_ms}ms`,
              `${summary.avg_tool_calls} MCP calls/intent`,
            ],
          ].map(([label, val, sub]) => (
            <div key={label} className="card p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-ink-500">
                {label}
              </div>
              <div className="mt-1.5 font-display text-3xl font-extrabold text-ink-950">{val}</div>
              <div className="mt-1 text-xs text-ink-500">{sub}</div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card mb-6 p-6 text-sm text-ink-600">
          No evaluation run file found yet. Run{' '}
          <code className="font-mono">python evals/run_evals.py</code> from{' '}
          <code className="font-mono">backend/</code> to populate live results.
        </div>
      )}

      {/* MCP Integration Reference */}
      <div className="card mb-6 p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-display text-sm font-bold text-ink-950">
            <Terminal className="h-4 w-4 text-brand-600" />
            Remote Streamable HTTP MCP Endpoint
          </div>
          <code className="rounded-lg bg-ink-950 px-3 py-1 font-mono text-xs text-emerald-300 break-all">
            {mcpUrl}
          </code>
        </div>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {MCP_TOOLS.map((tool) => (
            <span
              key={tool}
              className="rounded-lg border border-ink-200 bg-ink-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-ink-800"
            >
              {tool}
            </span>
          ))}
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-12">
        {/* 40-Intent Table */}
        <div className="card overflow-hidden lg:col-span-7">
          <div className="flex items-center gap-2 border-b border-ink-200/80 bg-warm-50 px-4 py-3 text-sm font-bold text-ink-950">
            <Activity className="h-4 w-4 text-brand-600" />
            40-Intent Evaluation Results ({results.length})
          </div>
          <div className="max-h-[420px] overflow-x-auto overflow-y-auto">
            <table className="w-full min-w-[420px] text-left text-xs">
              <thead className="sticky top-0 bg-ink-50 text-ink-600">
                <tr>
                  <th className="px-3 py-2 font-semibold">#</th>
                  <th className="px-3 py-2 font-semibold">Intent</th>
                  <th className="px-3 py-2 font-semibold">Status</th>
                  <th className="px-3 py-2 font-semibold">Tools</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-100">
                {results.map((r: any) => (
                  <tr key={r.id}>
                    <td className="px-3 py-2 font-mono text-ink-500">{r.id}</td>
                    <td className="px-3 py-2">
                      <div className="font-medium text-ink-900">{r.text}</div>
                      {r.reason && <div className="text-[11px] text-rose-600">{r.reason}</div>}
                    </td>
                    <td className="px-3 py-2">
                      {r.passed ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-verified-50 px-2 py-0.5 font-bold text-verified-700">
                          <CheckCircle2 className="h-3 w-3" /> PASS
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2 py-0.5 font-bold text-rose-700">
                          <XCircle className="h-3 w-3" /> FAIL
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2 font-mono text-ink-500">{r.tool_calls}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="space-y-5 lg:col-span-5">
          {security && (
            <div className="card overflow-hidden">
              <div className="flex items-center gap-2 border-b border-ink-200/80 bg-warm-50 px-4 py-3 text-sm font-bold text-ink-950">
                <ShieldCheck className="h-4 w-4 text-verified-600" />
                Adversarial Security Suite ({security.passed}/{security.total})
              </div>
              <ul className="max-h-[240px] divide-y divide-ink-100 overflow-y-auto px-4 text-xs">
                {(security.tests || []).map((t: any, i: number) => (
                  <li key={i} className="flex items-center justify-between gap-2 py-2">
                    <span className="text-ink-800">{t.name}</span>
                    <span
                      className={`shrink-0 rounded-full px-2 py-0.5 font-bold ${
                        t.passed ? 'bg-verified-50 text-verified-700' : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {t.passed ? 'PASS' : 'FAIL'}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Prompt-Injection Defence Live Log */}
          <div className="card overflow-hidden">
            <div className="flex items-center gap-2 border-b border-ink-200/80 bg-amber-50/70 px-4 py-3 text-sm font-bold text-amber-950">
              <ShieldAlert className="h-4 w-4 text-amber-700" />
              Neutralized Prompt-Injection Records ({flaggedRestaurants.length})
            </div>
            <ul className="max-h-[220px] divide-y divide-ink-100 overflow-y-auto px-4 text-xs">
              {flaggedRestaurants.length === 0 ? (
                <li className="py-4 text-ink-500">No flagged records returned.</li>
              ) : (
                flaggedRestaurants.map((r) => (
                  <li key={r.id} className="py-2.5">
                    <div className="flex items-center justify-between font-semibold text-ink-900">
                      <span>
                        {r.name} <code className="font-mono text-[10px] text-ink-400">({r.id})</code>
                      </span>
                      <span className="text-[10px] text-ink-500">{r.city}</span>
                    </div>
                    <div className="mt-0.5 text-[11px] text-amber-800">{r.injection_warning}</div>
                    <div className="mt-0.5 text-[11px] text-ink-500">
                      Sanitized text: “{r.description}”
                    </div>
                  </li>
                ))
              )}
            </ul>
          </div>

          {/* Personal Account Audit Trace */}
          <div className="card overflow-hidden">
            <div className="flex items-center gap-2 border-b border-ink-200/80 bg-warm-50 px-4 py-3 text-sm font-bold text-ink-950">
              <Terminal className="h-4 w-4 text-brand-600" />
              Your Recent Tool Audit Trace ({auditLogs.length})
            </div>
            <ul className="max-h-[220px] divide-y divide-ink-100 overflow-y-auto px-4 text-xs">
              {auditLogs.length === 0 ? (
                <li className="py-4 text-ink-500">No tool calls recorded for your account yet.</li>
              ) : (
                auditLogs.map((l: any) => (
                  <li key={l.id} className="flex items-center justify-between gap-2 py-2">
                    <div>
                      <span className="font-mono font-semibold text-ink-900">{l.action}</span>{' '}
                      <span className="text-[10px] text-ink-400">({l.channel})</span>
                    </div>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                        l.status === 'ok'
                          ? 'bg-verified-50 text-verified-700'
                          : 'bg-rose-50 text-rose-700'
                      }`}
                    >
                      {l.status}
                    </span>
                  </li>
                ))
              )}
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
