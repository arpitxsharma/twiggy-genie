import type {
  AgentStatus,
  AuthResponse,
  Cart,
  DishRecommendation,
  Order,
  OrderPreview,
  Restaurant,
  ToolCallTrace,
  UserProfile,
} from '../types'

const RAW_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.trim() || ''
export const API_BASE = RAW_BASE.replace(/\/$/, '')

export const TOKEN_KEY = 'twiggy_genie_token'

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setStoredToken(token: string | null) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // ignore storage errors
  }
}

export class ApiError extends Error {
  status: number
  code: string
  detail: Record<string, unknown>

  constructor(status: number, code: string, message: string, detail: Record<string, unknown> = {}) {
    super(message)
    this.status = status
    this.code = code
    this.detail = detail
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((init.headers as Record<string, string>) || {}),
  }
  if (token) headers.Authorization = `Bearer ${token}`

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers })
  const text = await res.text()
  let data: any = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = { message: text }
    }
  }
  if (!res.ok) {
    const d = data?.detail || data || {}
    throw new ApiError(
      res.status,
      d.code || `HTTP_${res.status}`,
      d.message || res.statusText || 'Request failed',
      d
    )
  }
  return data as T
}

export const api = {
  health: () => request<{ status: string; restaurants: number; dishes: number }>('/health'),
  agentStatus: () => request<AgentStatus>('/api/agent/status'),

  signup: (payload: {
    email: string
    password: string
    name: string
    diet: string
    allergens: string[]
    city: string
    address: string
    budget: number
    spice_preference: number
  }) => request<AuthResponse>('/api/auth/signup', { method: 'POST', body: JSON.stringify(payload) }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),

  logout: () => request<{ ok: boolean }>('/api/auth/logout', { method: 'POST' }),
  me: () => request<UserProfile>('/api/auth/me'),
  updateMe: (payload: Partial<UserProfile>) =>
    request<UserProfile>('/api/auth/me', { method: 'PUT', body: JSON.stringify(payload) }),

  createEvalToken: (payload: { diet: string; allergens: string[]; city: string; budget: number }) =>
    request<{ token: string; user_id: string; profile: Record<string, unknown> }>('/api/eval/token', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  restaurants: (params?: { city?: string; cuisine?: string; q?: string; only_open?: boolean; limit?: number }) => {
    const qs = new URLSearchParams()
    if (params?.city) qs.set('city', params.city)
    if (params?.cuisine) qs.set('cuisine', params.cuisine)
    if (params?.q) qs.set('q', params.q)
    if (params?.only_open) qs.set('only_open', 'true')
    if (params?.limit) qs.set('limit', String(params.limit))
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return request<Restaurant[]>(`/api/restaurants${suffix}`)
  },

  menu: (restaurantId: string) =>
    request<{ restaurant: Restaurant; dishes: DishRecommendation[]; note: string | null }>(
      `/api/restaurants/${restaurantId}/menu`
    ),

  search: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') qs.set(k, String(v))
    })
    return request<{
      restaurants: Restaurant[]
      dishes: DishRecommendation[]
      total_eligible: number
      excluded_count: number
      warnings: string[]
      negotiation: any
    }>(`/api/search?${qs.toString()}`)
  },

  cart: () => request<Cart>('/api/cart'),
  addToCart: (dish_id: string, quantity = 1) =>
    request<Cart>('/api/cart/items', { method: 'POST', body: JSON.stringify({ dish_id, quantity }) }),
  updateCartItem: (dish_id: string, quantity: number) =>
    request<Cart>(`/api/cart/items/${dish_id}`, { method: 'PATCH', body: JSON.stringify({ quantity }) }),
  removeCartItem: (dish_id: string) => request<Cart>(`/api/cart/items/${dish_id}`, { method: 'DELETE' }),
  clearCart: () => request<Cart>('/api/cart', { method: 'DELETE' }),

  previewOrder: () => request<OrderPreview>('/api/orders/preview', { method: 'POST' }),
  placeOrder: (confirmation_id: string, confirm_high_value = false, idempotency_key?: string) =>
    request<Order>('/api/orders', {
      method: 'POST',
      body: JSON.stringify({ confirmation_id, confirm_high_value, idempotency_key }),
    }),
  orders: () => request<Order[]>('/api/orders'),
  order: (orderId: string) => request<Order>(`/api/orders/${orderId}`),
  cancelOrder: (orderId: string, reason = 'Cancelled by user') =>
    request<Order>(`/api/orders/${orderId}/cancel`, { method: 'POST', body: JSON.stringify({ reason }) }),

  evalResults: () =>
    request<{
      latest_run: any
      security_results: any
      my_audit_logs: Array<{
        id: string
        channel: string
        action: string
        status: string
        detail: Record<string, unknown>
        created_at: string
      }>
    }>('/api/eval/results'),

  streamChat: async (
    payload: {
      message: string
      conversation_id?: string | null
      approve_confirmation_id?: string | null
      confirm_high_value?: boolean
    },
    handlers: {
      onStatus?: (text: string) => void
      onToolCall?: (tc: ToolCallTrace) => void
      onDelta?: (text: string) => void
      onDone?: (data: any) => void
      onError?: (err: Error) => void
    }
  ) => {
    const token = getStoredToken()
    const res = await fetch(`${API_BASE}/api/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(payload),
    })
    if (!res.ok || !res.body) {
      const txt = await res.text()
      handlers.onError?.(new Error(txt || `Chat request failed (${res.status})`))
      return
    }
    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const chunks = buffer.split('\n\n')
      buffer = chunks.pop() || ''
      for (const raw of chunks) {
        const line = raw.trim()
        if (!line.startsWith('data:')) continue
        const jsonStr = line.slice(5).trim()
        if (!jsonStr) continue
        try {
          const evt = JSON.parse(jsonStr)
          if (evt.type === 'status') handlers.onStatus?.(evt.text)
          else if (evt.type === 'tool_call') handlers.onToolCall?.(evt.tool_call)
          else if (evt.type === 'delta') handlers.onDelta?.(evt.text)
          else if (evt.type === 'done') handlers.onDone?.(evt)
        } catch {
          // ignore malformed SSE frame
        }
      }
    }
  },
}
