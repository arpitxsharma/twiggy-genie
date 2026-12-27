import React, { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  Send,
  Sparkles,
  ShoppingBag,
  ShieldAlert,
  RotateCcw,
  SlidersHorizontal,
  Code2,
  X,
  ArrowRight,
  MapPin,
} from 'lucide-react'
import { api, ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'
import {
  cleanCustomerReply,
  formatAllergenLabel,
  formatDietLabel,
  FRIENDLY_LOADING_STEPS,
} from '../lib/friendly'
import type {
  AgentStatus,
  Cart,
  ChatTurnMessage,
  OrderPreview,
  ToolCallTrace,
} from '../types'
import { DishCard } from '../components/DishCard'
import { ToolTrace } from '../components/ToolTrace'
import { CartPanel } from '../components/CartPanel'
import { ConfirmOrderDialog } from '../components/ConfirmOrderDialog'

const QUICK_PROMPTS = [
  'Spicy veg under ₹300 in 30 mins',
  'Kuch teekha veg 300 ke andar',
  'Light Jain lunch nearby',
  'Make it less spicy',
  'Show my cart',
]

function renderSimpleMarkdown(text: string) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g)
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={i} className="font-semibold text-ink-950">
          {part.slice(2, -2)}
        </strong>
      )
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <span key={i} className="font-medium text-ink-900">
          {part.slice(1, -1)}
        </span>
      )
    }
    if (part.startsWith('*') && part.endsWith('*')) {
      return (
        <em key={i} className="italic">
          {part.slice(1, -1)}
        </em>
      )
    }
    return <React.Fragment key={i}>{part}</React.Fragment>
  })
}

export function WorkspacePage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()

  const buildWelcome = (): ChatTurnMessage => {
    const firstName = user?.name?.split(' ')[0] || 'there'
    const prefNote = user?.allergens?.length
      ? `keeping your ${formatDietLabel(user.diet)} preference and avoiding ${user.allergens
          .map(formatAllergenLabel)
          .join(', ')}`
      : `keeping your ${formatDietLabel(user?.diet || 'veg')} preference in mind`
    return {
      id: 'welcome',
      role: 'assistant',
      content: `Hi ${firstName}! What are you craving today? I’ll search nearby kitchens in **${user?.city || 'your city'}**, ${prefNote}.`,
    }
  }

  const [messages, setMessages] = useState<ChatTurnMessage[]>([buildWelcome()])
  const [input, setInput] = useState('')
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [streaming, setStreaming] = useState(false)
  const [loadingIdx, setLoadingIdx] = useState(0)
  const [cart, setCart] = useState<Cart | null>(null)
  const [cartBusy, setCartBusy] = useState(false)
  const [toast, setToast] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)
  const [activePreview, setActivePreview] = useState<OrderPreview | null>(null)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [placingOrder, setPlacingOrder] = useState(false)
  const [mobileCartOpen, setMobileCartOpen] = useState(false)
  const [devMode, setDevMode] = useState(false)
  const [agentStatus, setAgentStatus] = useState<AgentStatus | null>(null)

  const formRef = useRef<HTMLFormElement>(null)
  const endRef = useRef<HTMLDivElement>(null)
  const autoSentRef = useRef(false)

  const showToast = (kind: 'ok' | 'err', text: string) => {
    setToast({ kind, text })
    window.setTimeout(() => setToast(null), 3500)
  }

  const refreshCart = async () => {
    try {
      const c = await api.cart()
      setCart(c)
    } catch {
      // ignore initial cart load error
    }
  }

  useEffect(() => {
    refreshCart()
    api.agentStatus().then(setAgentStatus).catch(() => {})
  }, [])

  // Cycle friendly loading phrases ("Finding restaurants" -> "Checking your preferences" -> "Checking delivery time")
  useEffect(() => {
    if (!streaming) {
      setLoadingIdx(0)
      return
    }
    const id = window.setInterval(() => {
      setLoadingIdx((i) => (i + 1) % FRIENDLY_LOADING_STEPS.length)
    }, 900)
    return () => window.clearInterval(id)
  }, [streaming])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streaming])

  const sendMessage = async (textOverride?: string) => {
    const text = (textOverride ?? input).trim()
    if (!text || streaming) return
    setInput('')

    const userMsg: ChatTurnMessage = {
      id: `u-${Date.now()}`,
      role: 'user',
      content: text,
    }
    const asstId = `a-${Date.now()}`
    const liveTools: ToolCallTrace[] = []

    setMessages((prev) => [
      ...prev,
      userMsg,
      { id: asstId, role: 'assistant', content: '', tool_calls: [] },
    ])
    setStreaming(true)
    setLoadingIdx(0)

    try {
      await api.streamChat(
        { message: text, conversation_id: conversationId },
        {
          onToolCall: (tc) => {
            liveTools.push(tc)
            setMessages((prev) =>
              prev.map((m) => (m.id === asstId ? { ...m, tool_calls: [...liveTools] } : m))
            )
          },
          onDelta: (delta) => {
            setMessages((prev) =>
              prev.map((m) => (m.id === asstId ? { ...m, content: m.content + delta } : m))
            )
          },
          onDone: (data) => {
            setConversationId(data.conversation_id)
            if (data.cart) setCart(data.cart)
            else refreshCart()

            if (data.preview) {
              setActivePreview(data.preview)
            }
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId
                  ? {
                      ...m,
                      content: data.reply,
                      agent_mode: data.agent_mode,
                      tool_calls: data.tool_calls || liveTools,
                      recommendations: data.recommendations || [],
                      negotiation: data.negotiation || null,
                      preview: data.preview || null,
                      order: data.order || null,
                      safety_alerts: data.safety_alerts || [],
                      latency_ms: data.latency_ms,
                    }
                  : m
              )
            )
          },
          onError: () => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId
                  ? {
                      ...m,
                      content:
                        'Sorry, I had trouble checking kitchens right now. Please try again in a moment.',
                    }
                  : m
              )
            )
          },
        }
      )
    } finally {
      setStreaming(false)
    }
  }

  useEffect(() => {
    const q = params.get('q')
    if (q && !autoSentRef.current) {
      autoSentRef.current = true
      sendMessage(q)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleAddDish = async (dishId: string, dishName: string) => {
    setCartBusy(true)
    try {
      const updated = await api.addToCart(dishId, 1)
      setCart(updated)
      showToast('ok', `Added ${dishName} to your cart`)
    } catch (err) {
      if (err instanceof ApiError) showToast('err', err.message)
      else showToast('err', 'Could not add this item right now.')
    } finally {
      setCartBusy(false)
    }
  }

  const handleUpdateQty = async (dishId: string, qty: number) => {
    setCartBusy(true)
    try {
      const updated =
        qty <= 0 ? await api.removeCartItem(dishId) : await api.updateCartItem(dishId, qty)
      setCart(updated)
      setActivePreview(null)
    } catch (err) {
      if (err instanceof ApiError) showToast('err', err.message)
    } finally {
      setCartBusy(false)
    }
  }

  const handleClearCart = async () => {
    setCartBusy(true)
    try {
      const updated = await api.clearCart()
      setCart(updated)
      setActivePreview(null)
    } finally {
      setCartBusy(false)
    }
  }

  const handleOpenPreview = async () => {
    setCartBusy(true)
    try {
      const p = await api.previewOrder()
      setActivePreview(p)
      setDialogOpen(true)
    } catch (err) {
      if (err instanceof ApiError) showToast('err', err.message)
    } finally {
      setCartBusy(false)
    }
  }

  const handleConfirmPlace = async (confirmationId: string, confirmHighValue: boolean) => {
    setPlacingOrder(true)
    try {
      const order = await api.placeOrder(confirmationId, confirmHighValue)
      setDialogOpen(false)
      setActivePreview(null)
      await refreshCart()
      showToast('ok', 'Order placed! Taking you to live tracking.')
      navigate(`/orders?highlight=${order.order_id}`)
    } catch (err) {
      if (err instanceof ApiError) showToast('err', err.message)
      else showToast('err', 'Could not place your order. Please try again.')
    } finally {
      setPlacingOrder(false)
    }
  }

  const handleResetChat = () => {
    setConversationId(null)
    setMessages([buildWelcome()])
  }

  // Only surface user-relevant alerts in normal view; keep injection/security diagnostics for Developer View
  const getVisibleAlerts = (alerts: string[]) => {
    if (devMode) return alerts
    return alerts.filter((a) => {
      const l = a.toLowerCase()
      return !l.includes('prompt-injection') && !l.includes('neutralized') && !l.includes('gemini api unavailable')
    })
  }

  return (
    <div className="mx-auto max-w-7xl px-2.5 pb-20 pt-2.5 sm:px-6 sm:pt-4 md:pb-6">
      {toast && (
        <div
          role="status"
          className={`fixed bottom-20 left-1/2 z-50 -translate-x-1/2 rounded-full px-4 py-2.5 text-xs font-bold text-white shadow-elevated sm:bottom-6 sm:left-auto sm:right-6 sm:translate-x-0 sm:text-sm ${
            toast.kind === 'ok' ? 'bg-ink-950' : 'bg-rose-700'
          }`}
        >
          {toast.text}
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Main Conversation Column */}
        <section className="card flex h-[calc(100dvh-9rem)] min-h-[480px] flex-col overflow-hidden sm:h-[calc(100dvh-8rem)] md:h-[calc(100dvh-6.5rem)] lg:col-span-8">
          {/* Header */}
          <div className="flex shrink-0 items-center justify-between gap-2 border-b border-ink-200/80 bg-white px-3.5 py-2.5 sm:px-4 sm:py-3">
            <div className="flex min-w-0 items-center gap-2.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-brand-600 text-white shadow-sm">
                <Sparkles className="h-4 w-4" />
              </div>
              <div className="min-w-0">
                <div className="truncate font-display text-sm font-bold text-ink-950">Genie</div>
                <div className="flex items-center gap-1 truncate text-[11px] text-ink-500">
                  <MapPin className="h-3 w-3 shrink-0 text-brand-600" />
                  <span className="truncate">{user?.city} · Personal food assistant</span>
                </div>
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-1.5">
              <button
                type="button"
                onClick={() => setDevMode((v) => !v)}
                aria-pressed={devMode}
                title="Toggle Developer / Judge technical inspection panel"
                className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 text-[11px] font-semibold transition ${
                  devMode
                    ? 'border-ink-950 bg-ink-950 text-white'
                    : 'border-ink-200 bg-white text-ink-500 hover:bg-ink-50 hover:text-ink-800'
                }`}
              >
                <Code2 className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">{devMode ? 'Judge View: ON' : 'Judge View'}</span>
              </button>

              <button
                type="button"
                onClick={handleResetChat}
                className="btn-ghost px-2 py-1.5 text-xs"
                aria-label="Start new chat"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">New chat</span>
              </button>

              <button
                type="button"
                onClick={() => setMobileCartOpen(true)}
                className="relative inline-flex items-center gap-1 rounded-xl bg-brand-50 px-2.5 py-1.5 text-xs font-bold text-brand-700 lg:hidden"
              >
                <ShoppingBag className="h-3.5 w-3.5" />
                <span>{cart?.item_count || 0}</span>
              </button>
            </div>
          </div>

          {devMode && (
            <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-ink-800 bg-ink-950 px-4 py-1.5 font-mono text-[10px] text-ink-200">
              <span>
                JUDGE / DEVELOPER ACTIVITY · engine:{' '}
                <strong className="text-emerald-300">{agentStatus?.provider || 'loading'}</strong> (
                {agentStatus?.model || '—'})
              </span>
              <span className="text-ink-400">endpoint: /mcp · raw tool traces &amp; guardrails visible</span>
            </div>
          )}

          {/* Scrollable Message Thread */}
          <div className="chat-scroll min-h-0 flex-1 space-y-4 overflow-y-auto bg-warm-50/50 px-3.5 py-4 sm:px-5">
            {messages.map((msg) => {
              const visibleAlerts = getVisibleAlerts(msg.safety_alerts || [])
              const displayContent =
                msg.role === 'assistant'
                  ? devMode
                    ? msg.content
                    : cleanCustomerReply(msg.content)
                  : msg.content

              return (
                <div
                  key={msg.id}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  <div
                    className={`min-w-0 ${
                      msg.role === 'user'
                        ? 'max-w-[85%] rounded-2xl rounded-tr-sm bg-brand-600 px-4 py-2.5 text-sm font-medium text-white shadow-sm sm:max-w-[75%]'
                        : 'w-full space-y-3'
                    }`}
                  >
                    {msg.role === 'user' ? (
                      displayContent
                    ) : (
                      <>
                        {visibleAlerts.length > 0 && (
                          <div className="space-y-1.5">
                            {visibleAlerts.map((alert, i) => (
                              <div
                                key={i}
                                className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs font-medium text-amber-900"
                              >
                                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                                <span>{alert}</span>
                              </div>
                            ))}
                          </div>
                        )}

                        {displayContent && (
                          <div className="max-w-[96%] rounded-2xl rounded-tl-sm border border-ink-200/70 bg-white px-4 py-3 text-sm leading-relaxed text-ink-800 shadow-sm sm:max-w-[88%]">
                            <div className="whitespace-pre-line">{renderSimpleMarkdown(displayContent)}</div>
                            {devMode && msg.latency_ms !== undefined && (
                              <div className="mt-2 font-mono text-[10px] text-ink-400">
                                agent_mode: {msg.agent_mode} · latency: {msg.latency_ms}ms
                              </div>
                            )}
                          </div>
                        )}

                        {/* Developer/Judge MCP tool trace — collapsed cleanly in Judge View */}
                        {devMode && msg.tool_calls && msg.tool_calls.length > 0 && (
                          <ToolTrace calls={msg.tool_calls} />
                        )}

                        {/* Friendly flexible-option pills */}
                        {msg.negotiation && msg.negotiation.suggestions?.length > 0 && (
                          <div className="rounded-2xl border border-brand-200 bg-brand-50/60 p-3.5">
                            <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-brand-800">
                              <SlidersHorizontal className="h-3.5 w-3.5" />
                              No exact match — want to adjust one of these?
                            </div>
                            <div className="flex flex-wrap gap-2">
                              {msg.negotiation.suggestions.map((s, idx) => (
                                <button
                                  key={idx}
                                  type="button"
                                  onClick={() => sendMessage(`Please adjust ${s.constraint}: ${s.proposed}`)}
                                  className="rounded-xl border border-brand-300 bg-white px-3 py-1.5 text-xs font-semibold text-brand-800 shadow-sm transition hover:bg-brand-100"
                                >
                                  {s.label}
                                </button>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Food recommendation cards with appetizing imagery */}
                        {msg.recommendations && msg.recommendations.length > 0 && (
                          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                            {msg.recommendations.slice(0, 4).map((d) => (
                              <DishCard
                                key={d.dish_id}
                                dish={d}
                                onAdd={handleAddDish}
                                adding={cartBusy}
                                devMode={devMode}
                              />
                            ))}
                          </div>
                        )}

                        {/* Friendly Checkout Preview Banner */}
                        {msg.preview && (
                          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-brand-200 bg-white p-4 shadow-card">
                            <div>
                              <div className="font-display text-sm font-extrabold text-ink-950">
                                Ready to place · ₹{msg.preview.total_amount}
                              </div>
                              <div className="text-xs text-ink-500">
                                {msg.preview.restaurant_name} · ~{msg.preview.estimated_eta_minutes} min
                                {devMode && (
                                  <span className="ml-1 font-mono text-[10px]">
                                    ({msg.preview.confirmation_id})
                                  </span>
                                )}
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => {
                                setActivePreview(msg.preview!)
                                setDialogOpen(true)
                              }}
                              className="btn-primary rounded-xl py-2 text-xs"
                            >
                              Review &amp; Confirm
                              <ArrowRight className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                </div>
              )
            })}

            {streaming && (
              <div className="inline-flex items-center gap-2 rounded-full border border-ink-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-ink-600 shadow-sm">
                <Sparkles className="h-3.5 w-3.5 animate-pulse text-brand-600" />
                {FRIENDLY_LOADING_STEPS[loadingIdx]}…
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Horizontal Quick Suggestions */}
          <div className="no-scrollbar flex shrink-0 gap-2 overflow-x-auto border-t border-ink-100 bg-white px-3.5 py-2">
            {QUICK_PROMPTS.map((q) => (
              <button
                key={q}
                type="button"
                disabled={streaming}
                onClick={() => sendMessage(q)}
                className="shrink-0 rounded-full border border-ink-200 bg-warm-50 px-3 py-1.5 text-[11px] font-semibold text-ink-700 transition hover:border-brand-300 hover:bg-brand-50 hover:text-brand-700"
              >
                {q}
              </button>
            ))}
          </div>

          {/* IME-Safe Chat Composer */}
          <form
            ref={formRef}
            onSubmit={(e) => {
              e.preventDefault()
              sendMessage()
            }}
            className="flex shrink-0 items-end gap-2 border-t border-ink-200/80 bg-white p-2.5 sm:p-3"
          >
            <label htmlFor="chat-input" className="sr-only">
              Ask Genie what you want to eat
            </label>
            <textarea
              id="chat-input"
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  if (e.nativeEvent.isComposing || (e.nativeEvent as KeyboardEvent).keyCode === 229) {
                    return
                  }
                  formRef.current?.requestSubmit()
                }
              }}
              placeholder="Tell Genie what you’re craving…"
              className="input-field max-h-28 resize-none rounded-xl py-2.5 text-sm"
            />
            <button
              type="submit"
              disabled={streaming || !input.trim()}
              aria-label="Send message"
              className="btn-primary h-[42px] shrink-0 rounded-xl px-4"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </section>

        {/* Desktop Live Cart */}
        <div className="hidden lg:col-span-4 lg:block">
          <div className="sticky top-20">
            <CartPanel
              cart={cart}
              busy={cartBusy}
              devMode={devMode}
              onUpdateQty={handleUpdateQty}
              onClear={handleClearCart}
              onPreview={handleOpenPreview}
            />
          </div>
        </div>
      </div>

      {/* Mobile Cart Sheet */}
      {mobileCartOpen && (
        <div className="fixed inset-0 z-50 flex flex-col justify-end bg-ink-950/50 backdrop-blur-[1px] lg:hidden">
          <div className="max-h-[85dvh] overflow-y-auto rounded-t-3xl bg-white p-2 pb-[calc(1rem+env(safe-area-inset-bottom))]">
            <div className="flex items-center justify-between px-3 py-2">
              <span className="font-display text-sm font-bold text-ink-900">Order Summary</span>
              <button
                type="button"
                onClick={() => setMobileCartOpen(false)}
                aria-label="Close cart"
                className="rounded-lg p-1.5 text-ink-500 hover:bg-ink-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <CartPanel
              cart={cart}
              busy={cartBusy}
              devMode={devMode}
              onUpdateQty={handleUpdateQty}
              onClear={handleClearCart}
              onPreview={() => {
                setMobileCartOpen(false)
                handleOpenPreview()
              }}
            />
          </div>
        </div>
      )}

      <ConfirmOrderDialog
        preview={activePreview}
        open={dialogOpen}
        loading={placingOrder}
        onClose={() => setDialogOpen(false)}
        onConfirm={handleConfirmPlace}
      />
    </div>
  )
}
