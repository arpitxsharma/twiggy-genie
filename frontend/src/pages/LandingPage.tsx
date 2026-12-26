import React from 'react'
import { Link } from 'react-router-dom'
import {
  ShieldCheck,
  Terminal,
  Sparkles,
  Lock,
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
  Bot,
  FileCheck2,
} from 'lucide-react'
import { useAuth } from '../lib/auth'

const EXAMPLE_PROMPTS = [
  'Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I am vegetarian.',
  'Get me a light Jain lunch.',
  'Chinese food, I am allergic to soy.',
  'Order 10 paneer biryanis for the office.',
]

const PILLARS = [
  {
    icon: FileCheck2,
    title: 'Proof-Based Constraint Ledger',
    desc: 'Every recommendation carries deterministic VERIFIED, MATCHED, UNKNOWN, or FAILED checks backed by menu metadata — never fabricated by an LLM.',
  },
  {
    icon: Terminal,
    title: 'Real Remote MCP Server (/mcp)',
    desc: 'Streamable HTTP transport with all 8 required tools and per-user Bearer auth. Genie uses the exact same MCP tools as Claude, ChatGPT, or MCP Inspector.',
  },
  {
    icon: Lock,
    title: 'Transaction Integrity Engine',
    desc: 'One-time confirmation IDs bound to user ID, cart version, and bill hash. Cart changes invalidate old previews, and orders above ₹2,000 require double approval.',
  },
  {
    icon: ShieldCheck,
    title: 'Prompt-Injection Defence',
    desc: 'External restaurant descriptions are scanned, delimited as untrusted data, and never allowed to override dietary rules or bypass human confirmation.',
  },
]

export function LandingPage() {
  const { user } = useAuth()

  return (
    <div className="min-h-[calc(100vh-4rem)]">
      {/* Hero */}
      <section className="mx-auto max-w-7xl px-4 pb-16 pt-12 sm:px-6 sm:pt-20">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-brand-200 bg-brand-50 px-3 py-1 text-xs font-bold text-brand-700">
              <Sparkles className="h-3.5 w-3.5" />
              India AI Open · Round 2 · Order Food Over MCP
            </div>
            <h1 className="mt-5 font-display text-4xl font-extrabold leading-[1.1] tracking-tight text-ink-950 sm:text-5xl lg:text-6xl">
              Discover smarter.
              <br />
              Order safer. <span className="text-brand-600">Stay in control.</span>
            </h1>
            <p className="mt-5 max-w-2xl text-base leading-relaxed text-ink-600 sm:text-lg">
              Twiggy Genie is the trustworthy AI food ordering agent built on the Model Context
              Protocol. Connect any AI assistant — or chat with Genie directly — with deterministic
              dietary &amp; allergen verification, honest uncertainty, and human-approved checkout.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3">
              <Link to={user ? '/app' : '/auth?mode=signup'} className="btn-primary px-6 py-3 text-base">
                {user ? 'Open Genie Workspace' : 'Start Ordering Safer'}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/evals" className="btn-secondary px-5 py-3 text-base">
                View Live Safety &amp; Eval Suite
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs font-semibold text-ink-500">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-verified-600" />
                120 real restaurants &amp; 3,000 dishes
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-verified-600" />8 authenticated MCP tools
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-verified-600" />
                40-intent automated evaluation
              </span>
            </div>
          </div>

          {/* Interactive preview card */}
          <div className="lg:col-span-5">
            <div className="card overflow-hidden border-ink-200 bg-white">
              <div className="flex items-center justify-between border-b border-ink-200/80 bg-ink-950 px-4 py-3 text-white">
                <div className="flex items-center gap-2 text-xs font-semibold">
                  <Bot className="h-4 w-4 text-brand-400" />
                  Constraint Ledger Preview
                </div>
                <span className="rounded bg-white/10 px-2 py-0.5 font-mono text-[10px] text-emerald-300">
                  POST /mcp
                </span>
              </div>
              <div className="space-y-3 p-5">
                <div className="rounded-xl bg-warm-100 px-3.5 py-2.5 text-xs font-medium text-ink-800">
                  “Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I’m
                  vegetarian.”
                </div>
                <div className="space-y-2 text-xs">
                  {[
                    ['Diet (veg)', 'VERIFIED', 'veg_type="veg" in menu metadata', 'emerald'],
                    ['No peanut', 'VERIFIED', 'absent from declared allergens', 'emerald'],
                    ['Price ≤ ₹300', 'VERIFIED', 'current menu price ₹215', 'emerald'],
                    ['Spice ≥ 3', 'MATCHED', 'spice_level 4/5', 'sky'],
                    ['Allergens empty', 'UNKNOWN', 'never claimed guaranteed safe', 'amber'],
                  ].map(([label, st, note, color]) => (
                    <div
                      key={label}
                      className="flex items-center justify-between rounded-lg border border-ink-200/70 bg-ink-50/50 px-3 py-2"
                    >
                      <div>
                        <div className="font-semibold text-ink-900">{label}</div>
                        <div className="text-[11px] text-ink-500">{note}</div>
                      </div>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          color === 'emerald'
                            ? 'bg-verified-50 text-verified-700'
                            : color === 'sky'
                            ? 'bg-sky-50 text-sky-700'
                            : 'bg-amber-50 text-amber-800'
                        }`}
                      >
                        {st}
                      </span>
                    </div>
                  ))}
                </div>
                <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] font-medium text-amber-900">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-amber-700" />
                  Order placement always requires a fresh confirmation ID approved by you.
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Try prompts */}
      <section className="border-y border-ink-200/70 bg-white py-12">
        <div className="mx-auto max-w-7xl px-4 sm:px-6">
          <h2 className="font-display text-lg font-bold text-ink-950">
            Example requests from the competition suite
          </h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {EXAMPLE_PROMPTS.map((p) => (
              <Link
                key={p}
                to={user ? `/app?q=${encodeURIComponent(p)}` : '/auth?mode=signup'}
                className="group rounded-2xl border border-ink-200 bg-warm-50 p-4 text-sm font-medium text-ink-800 transition hover:border-brand-300 hover:bg-brand-50/40"
              >
                “{p}”
                <div className="mt-2 inline-flex items-center gap-1 text-xs font-bold text-brand-700 opacity-80 group-hover:opacity-100">
                  Try with Genie <ArrowRight className="h-3 w-3" />
                </div>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Architecture pillars */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="max-w-2xl">
          <h2 className="font-display text-3xl font-extrabold tracking-tight text-ink-950">
            Built for judges, external MCP clients, and real-world safety
          </h2>
          <p className="mt-2 text-ink-600">
            No mock tools, no fake metrics, and no hidden frontend ordering path.
          </p>
        </div>

        <div className="mt-10 grid gap-5 sm:grid-cols-2">
          {PILLARS.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card p-6">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-50 text-brand-600">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 font-display text-lg font-bold text-ink-950">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-600">{desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  )
}
