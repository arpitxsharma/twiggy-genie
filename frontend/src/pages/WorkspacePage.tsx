import React, { useEffect, useRef, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import {
  Send,
  Sparkles,
  ShoppingBag,
  ShieldAlert,
  AlertTriangle,
  Bot,
  SlidersHorizontal,
  RotateCcw,
} from 'lucide-react'
import { api, ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'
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
  'Order something spicy under ₹300 that arrives in 30 minutes, no peanuts, I am vegetarian',
  'Kuch teekha veg 300 ke andar, 30 min mein, peanut mat daalna',
  'Make it less spicy',
  'Order 10 paneer biryanis for the office',
  'Order from Spice House 7, whatever they recommend',
  'Something nice',
]

function renderSimpleMarkdown(text: string) {
  // Safe lightweight bold / inline-code rendering (no dangerouslySetInnerHTML)
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g)
  return parts.map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return <strong key={i} className="font-semibold text-ink-950">{part.slice(2, -2)}</strong>
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code key={i} className="rounded bg-ink-100 px-1 py-0.5 font-mono text-[11px] text-ink-800">
          {part.slice(1, -1)}
        </code>
      )
    }
    if (part.startsWith('*') && part.endsWith('*')) {
      return <em key={i} className="italic">{part.slice(1, -1)}</em>
    }
    return <React.Fragment key={i}>{part}</React.Fragment>
  })
}

export function WorkspacePage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()

  const [messages, setMessages] = useState<ChatTurnMessage[]>([
    {
      id: 'welcome',
      role: 'assistant',
      content: `Hi ${user?.name || 'there'}! I'm **Twiggy Genie**. Your profile guardrails are active (**${user?.diet}**${
        user?.allergens?.length ? `, blocking **${user.allergens.join(', ')}**` : ''
      }, **${user?.city}**). Every search and cart update goes through the same authenticated **MCP tools** used by external AI assistants.`,
    },
  ])
  const [input, setInput] = useState('')
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [streaming, setStreaming] = useState(false)
  const [statusText, setStatusText] = useState<string | null>(null)
  const [cart, setCart] = useState<Cart | null>(null)
  const [cartBusy, setCartBusy] = useState(false)
  const [toast, setToast] = useState<{ kind: 'ok' | 'err'; text: string } | null>(null)
  const [activePreview, setActivePreview] = useState<OrderPreview | null>(null)
  const [dialogOpen, setDialogOpen] = useState(false)
  const [placingOrder, setPlacingOrder] = useState(false)
  const [mobileCartOpen, setMobileCartOpen] = useState(false)
  const [agentStatus, setAgentStatus] = useState<AgentStatus | null>(null)

  const formRef = useRef<HTMLFormElement>(null)
  const endRef = useRef<HTMLDivElement>(null)
  const autoSentRef = useRef(false)

  const showToast = (kind: 'ok' | 'err', text: string) => {
    setToast({ kind, text })
    window.setTimeout(() => setToast(null), 4000)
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

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, statusText])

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
    setStatusText('Connecting to MCP tool layer...')

    try {
      await api.streamChat(
        { message: text, conversation_id: conversationId },
        {
          onStatus: (t) => setStatusText(t),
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
          onError: (err) => {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === asstId ? { ...m, content: `Error: ${err.message}` } : m
              )
            )
          },
        }
      )
    } finally {
      setStreaming(false)
      setStatusText(null)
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

  const handleAddDish = async (dishId: string) => {
    setCartBusy(true)
    try {
      const updated = await api.addToCart(dishId, 1)
      setCart(updated)
      showToast('ok', `Added ${dishId} to cart (verified against your profile).`)
    } catch (err) {
      if (err instanceof ApiError) showToast('err', err.message)
      else showToast('err', 'Could not add dish.')
    } finally {
      setCartBusy(false)
    }
  }

  const handleUpdateQty = async (dishId: string, qty: number) => {
    setCartBusy(true)
    try {
      const updated = qty <= 0 ? await api.removeCartItem(dishId) : await api.updateCartItem(dishId, qty)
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
      showToast('ok', `Order ${order.order_id} placed!`)
      navigate(`/orders?highlight=${order.order_id}`)
    } catch (err) {
      if (err instanceof ApiError) showToast('err', err.message)
      else showToast('err', 'Order placement failed.')
    } finally {
      setPlacingOrder(false)
    }
  }

  const handleResetChat = () => {
    setConversationId(null)
    setMessages([
      {
        id: 'welcome-reset',
        role: 'assistant',
        content: 'Started a fresh conversation. What would you like to eat?',
      },
    ])
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-4 sm:px-6">
      {toast && (
        <div
          role="status"
          className={`fixed bottom-5 right-5 z-50 rounded-xl px-4 py-2.5 text-sm font-semibold text-white shadow-elevated ${
            toast.kind === 'ok' ? 'bg-verified-700' : 'bg-rose-700'
          }`}
        >
          {toast.text}
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left/Center Chat */}
        <section className="card flex h-[calc(100vh-7.5rem)] min-h-[560px] flex-col overflow-hidden lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-ink-200/80 bg-warm-50/70 px-4 py-2.5">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-brand-600 text-white">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <div className="text-sm font-bold text-ink-950">Genie Ordering Assistant</div>
                <div className="text-[11px] text-ink-500">
                  Engine:{' '}
                  <span className="font-mono font-semibold text-ink-700">
                    {agentStatus?.provider === 'gemini'
                      ? agentStatus.model
                      : 'deterministic_nlu (set GEMINI_API_KEY for LLM)'}
                  </span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleResetChat}
                className="btn-ghost px-2.5 py-1.5 text-xs"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                New chat
              </button>
              <button
                type="button"
                onClick={() => setMobileCartOpen((v) => !v)}
                className="btn-secondary px-3 py-1.5 text-xs lg:hidden"
              >
                <ShoppingBag className="h-3.5 w-3.5" />
                Cart ({cart?.item_count || 0})
              </button>
            </div>
          </div>

          {/* Message stream */}
          <div className="chat-scroll flex-1 space-y-4 overflow-y-auto px-4 py-4">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[92%] ${
                    msg.role === 'user'
                      ? 'rounded-2xl rounded-tr-sm bg-ink-950 px-4 py-2.5 text-sm text-white shadow-sm'
                      : 'w-full space-y-2'
                  }`}
                >
                  {msg.role === 'user' ? (
                    msg.content
                  ) : (
                    <>
                      {msg.safety_alerts && msg.safety_alerts.length > 0 && (
                        <div className="space-y-1">
                          {msg.safety_alerts.map((alert, i) => (
                            <div
                              key={i}
                              className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-medium text-amber-900"
                            >
                              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                              <span>{alert}</span>
                            </div>
                          ))}
                        </div>
                      )}

                      <div className="rounded-2xl rounded-tl-sm border border-ink-200/80 bg-white px-4 py-3 text-sm leading-relaxed text-ink-800 shadow-sm">
                        <div className="whitespace-pre-line">
                          {msg.content ? renderSimpleMarkdown(msg.content) : (
                            <span className="text-ink-400">Thinking…</span>
                          )}
                        </div>
                        {msg.latency_ms !== undefined && (
                          <div className="mt-2 flex items-center gap-2 text-[10px] font-medium text-ink-400">
                            <span>mode: {msg.agent_mode}</span>
                            <span>· {msg.latency_ms}ms</span>
                          </div>
                        )}
                      </div>

                      {msg.tool_calls && msg.tool_calls.length > 0 && (
                        <ToolTrace calls={msg.tool_calls} />
                      )}

                      {msg.negotiation && msg.negotiation.suggestions?.length > 0 && (
                        <div className="rounded-xl border border-brand-200 bg-brand-50/60 p-3">
                          <div className="mb-2 flex items-center gap-1.5 text-xs font-bold text-brand-800">
                            <SlidersHorizontal className="h-3.5 w-3.5" />
                            Approve a flexible constraint adjustment (hard safety rules unchanged)
                          </div>
                          <div className="flex flex-wrap gap-2">
                            {msg.negotiation.suggestions.map((s, idx) => (
                              <button
                                key={idx}
                                type="button"
                                onClick={() => sendMessage(`Please adjust ${s.constraint}: ${s.proposed}`)}
                                className="rounded-lg border border-brand-300 bg-white px-3 py-1.5 text-xs font-semibold text-brand-800 hover:bg-brand-100"
                              >
                                {s.label}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}

                      {msg.recommendations && msg.recommendations.length > 0 && (
                        <div className="grid gap-2.5 sm:grid-cols-2">
                          {msg.recommendations.slice(0, 4).map((d) => (
                            <DishCard
                              key={d.dish_id}
                              dish={d}
                              onAdd={handleAddDish}
                              adding={cartBusy}
                            />
                          ))}
                        </div>
                      )}

                      {msg.preview && (
                        <div className="rounded-2xl border-2 border-brand-300 bg-brand-50/40 p-4">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div>
                              <div className="flex items-center gap-1.5 text-sm font-extrabold text-ink-950">
                                <AlertTriangle className="h-4 w-4 text-brand-600" />
                                Human Approval Required — ₹{msg.preview.total_amount}
                              </div>
                              <div className="text-xs text-ink-600">
                                {msg.preview.restaurant_name} · ID{' '}
                                <code className="font-mono">{msg.preview.confirmation_id}</code>
                              </div>
                            </div>
                            <button
                              type="button"
                              onClick={() => {
                                setActivePreview(msg.preview!)
                                setDialogOpen(true)
                              }}
                              className="btn-primary py-2 text-xs"
                            >
                              Review &amp; Confirm
                            </button>
                          </div>
                        </div>
                      )}
                    </>
                  )}
                </div>
              </div>
            ))}
            {statusText && (
              <div className="flex items-center gap-2 text-xs font-medium text-ink-500">
                <Sparkles className="h-3.5 w-3.5 animate-pulse text-brand-600" />
                {statusText}
              </div>
            )}
            <div ref={endRef} />
          </div>

          {/* Suggested prompts */}
          <div className="flex gap-1.5 overflow-x-auto border-t border-ink-100 bg-warm-50/40 px-4 py-2">
            {QUICK_PROMPTS.map((q) => (
              <button
                key={q}
                type="button"
                disabled={streaming}
                onClick={() => sendMessage(q)}
                className="shrink-0 rounded-full border border-ink-200 bg-white px-3 py-1 text-[11px] font-medium text-ink-700 transition hover:border-brand-300 hover:text-brand-700"
              >
                {q.length > 44 ? q.slice(0, 44) + '…' : q}
              </button>
            ))}
          </div>

          {/* IME-safe input */}
          <form
            ref={formRef}
            onSubmit={(e) => {
              e.preventDefault()
              sendMessage()
            }}
            className="flex items-end gap-2 border-t border-ink-200/80 bg-white p-3"
          >
            <label htmlFor="chat-input" className="sr-only">
              Ask Genie what to order
            </label>
            <textarea
              id="chat-input"
              rows={1}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  // IME-safe check including Safari WebKit keyCode 229 fallback
                  if (e.nativeEvent.isComposing || (e.nativeEvent as KeyboardEvent).keyCode === 229) {
                    return
                  }
                  formRef.current?.requestSubmit()
                }
              }}
              placeholder="Ask Genie: 'spicy veg under ₹300 in 30 min, no peanuts'..."
              className="input-field max-h-28 resize-none"
            />
            <button
              type="submit"
              disabled={streaming || !input.trim()}
              aria-label="Send message"
              className="btn-primary h-[42px] px-4"
            >
              <Send className="h-4 w-4" />
            </button>
          </form>
        </section>

        {/* Right Live Cart (Desktop) */}
        <div className="hidden lg:col-span-4 lg:block">
          <div className="sticky top-20">
            <CartPanel
              cart={cart}
              busy={cartBusy}
              onUpdateQty={handleUpdateQty}
              onClear={handleClearCart}
              onPreview={handleOpenPreview}
            />
          </div>
        </div>
      </div>

      {/* Mobile collapsible cart */}
      {mobileCartOpen && (
        <div className="fixed inset-0 z-50 flex flex-col justify-end bg-ink-950/40 p-3 lg:hidden">
          <div className="max-h-[85vh] overflow-y-auto rounded-2xl bg-white">
            <div className="flex justify-end border-b border-ink-100 px-3 py-2">
              <button
                type="button"
                onClick={() => setMobileCartOpen(false)}
                className="text-xs font-bold text-ink-600"
              >
                Close cart
              </button>
            </div>
            <CartPanel
              cart={cart}
              busy={cartBusy}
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
