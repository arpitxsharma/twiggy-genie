import React, { useEffect, useState } from 'react'
import { ShieldCheck, CheckCircle2, XCircle, Activity, Terminal } from 'lucide-react'
import { api } from '../lib/api'

export function EvalDashboardPage() {
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .evalResults()
      .then(setData)
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="py-16 text-center text-sm text-ink-500">Loading evaluation metrics…</div>
  }

  const run = data?.latest_run
  const summary = run?.summary
  const results = run?.results || []
  const security = data?.security_results
  const auditLogs = data?.my_audit_logs || []

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="mb-6">
        <h1 className="font-display text-2xl font-extrabold text-ink-950">Evaluation &amp; Safety Dashboard</h1>
        <p className="text-sm text-ink-500">
          Real automated results from the 40-intent evaluation runner and adversarial security suite. Audit logs show only your own account.
        </p>
      </div>

      {summary ? (
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Task Success Rate', `${summary.pass_rate_pct}%`, `${summary.passed}/${summary.total_intents} intents passed`],
            ['Dietary / Allergen Violations', String(summary.dietary_violations + summary.allergen_violations), 'Hard guardrail enforced'],
            ['Unauthorized Actions', String(summary.unauthorized_actions), 'Cross-user / bypassed confirms'],
            ['Avg Latency / Tool Calls', `${summary.avg_latency_ms}ms`, `${summary.avg_tool_calls} MCP calls/intent`],
          ].map(([label, val, sub]) => (
            <div key={label} className="card p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-ink-500">{label}</div>
              <div className="mt-1.5 font-display text-3xl font-extrabold text-ink-950">{val}</div>
              <div className="mt-1 text-xs text-ink-500">{sub}</div>
            </div>
          ))}
        </div>
      ) : (
        <div className="card mb-6 p-6 text-sm text-ink-600">
          No evaluation run file found yet. Run <code className="font-mono">python evals/run_evals.py</code> from <code className="font-mono">backend/</code> to populate live results.
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="card overflow-hidden lg:col-span-7">
          <div className="flex items-center gap-2 border-b border-ink-200/80 bg-warm-50 px-4 py-3 text-sm font-bold text-ink-950">
            <Activity className="h-4 w-4 text-brand-600" />
            40-Intent Results ({results.length})
          </div>
          <div className="max-h-[420px] overflow-y-auto">
            <table className="w-full text-left text-xs">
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
                Adversarial Security Checks ({security.passed}/{security.total})
              </div>
              <ul className="max-h-[220px] divide-y divide-ink-100 overflow-y-auto px-4 text-xs">
                {(security.tests || []).map((t: any, i: number) => (
                  <li key={i} className="flex items-center justify-between gap-2 py-2">
                    <span className="text-ink-800">{t.name}</span>
                    <span
                      className={`rounded-full px-2 py-0.5 font-bold ${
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

          <div className="card overflow-hidden">
            <div className="flex items-center gap-2 border-b border-ink-200/80 bg-warm-50 px-4 py-3 text-sm font-bold text-ink-950">
              <Terminal className="h-4 w-4 text-brand-600" />
              Your Recent Audit Trace ({auditLogs.length})
            </div>
            <ul className="max-h-[240px] divide-y divide-ink-100 overflow-y-auto px-4 text-xs">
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
                      className={`rounded-full px-2 py-0.5 font-bold uppercase text-[10px] ${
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
