import React, { useState } from 'react'
import { Terminal, CheckCircle2, ShieldAlert, ChevronDown, ChevronRight } from 'lucide-react'
import type { ToolCallTrace } from '../types'

export function ToolTrace({ calls }: { calls: ToolCallTrace[] }) {
  const [open, setOpen] = useState(false)
  if (!calls || calls.length === 0) return null

  return (
    <div className="mt-2 rounded-xl border border-ink-200 bg-ink-950/[0.03] px-3 py-2">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between gap-2 text-left text-xs font-semibold text-ink-700"
      >
        <span className="flex items-center gap-1.5">
          <Terminal className="h-3.5 w-3.5 text-brand-600" />
          MCP Tool Calls ({calls.length})
          <span className="flex flex-wrap gap-1">
            {calls.map((c, i) => (
              <span
                key={i}
                className={`rounded-md px-1.5 py-0.5 font-mono text-[10px] ${
                  c.status === 'ok'
                    ? 'bg-verified-50 text-verified-700'
                    : 'bg-rose-50 text-rose-700'
                }`}
              >
                {c.tool}
              </span>
            ))}
          </span>
        </span>
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
      </button>

      {open && (
        <div className="mt-2 space-y-1.5 border-t border-ink-200/70 pt-2">
          {calls.map((c, idx) => (
            <div
              key={idx}
              className="rounded-lg border border-ink-200 bg-white p-2 font-mono text-[11px]"
            >
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5 font-semibold text-ink-900">
                  {c.status === 'ok' ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-verified-600" />
                  ) : (
                    <ShieldAlert className="h-3.5 w-3.5 text-rose-600" />
                  )}
                  {c.tool}
                </span>
                <span className="text-[10px] text-ink-400">
                  {c.summary} · {c.latency_ms}ms
                </span>
              </div>
              {Object.keys(c.args || {}).length > 0 && (
                <pre className="mt-1 overflow-x-auto text-[10px] text-ink-600">
                  {JSON.stringify(c.args, null, 2)}
                </pre>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
