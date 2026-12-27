export type DietType = 'veg' | 'jain' | 'eggetarian' | 'nonveg'
export type ConstraintStatus = 'VERIFIED' | 'FAILED' | 'UNKNOWN' | 'MATCHED'

export interface UserProfile {
  id: string
  email: string
  name: string
  role: string
  is_eval: boolean
  diet: DietType
  allergens: string[]
  city: string
  address: string
  lat: number | null
  lng: number | null
  budget: number
  spice_preference: number
  preferred_cuisines: string[]
  created_at: string
}

export interface AuthResponse {
  token: string
  expires_at: string
  user: UserProfile
}

export interface ConstraintCheck {
  name: string
  kind: 'hard' | 'soft'
  status: ConstraintStatus
  reason: string
  evidence_source: string
}

export interface DishRecommendation {
  dish_id: string
  restaurant_id: string
  restaurant_name: string
  restaurant_cuisine: string
  restaurant_rating: number
  restaurant_is_open: boolean
  city: string
  name: string
  veg_type: string
  jain_friendly: boolean
  spice_level: number
  allergens: string[]
  allergen_data_status: 'DECLARED' | 'UNKNOWN_EMPTY'
  price: number
  prep_minutes: number
  eta_minutes: number
  eta_source: string
  distance_km: number
  rating: number
  eligible: boolean
  has_unknown_safety: boolean
  rank_score: number
  rank_explanation: string
  nutrition?: {
    has_verified_nutrition: boolean
    missing_fields: string[]
    protein_tier: string
    sugar_tier: string
    key_ingredients_hint: string
    caveat?: string | null
    protein_note?: string
    sugar_note?: string
  } | null
  nutrition_match_tier?: 'none' | 'ingredient_estimate' | 'mismatch'
  constraints: ConstraintCheck[]
}

export interface Restaurant {
  id: string
  name: string
  city: string
  cuisine: string
  description: string
  description_flagged: boolean
  injection_warning: string | null
  lat: number
  lng: number
  rating: number
  open_hours: string
  is_open: boolean
  price_band: number
  distance_km: number
  eta_minutes: number
  eta_source: string
}

export interface CartItem {
  dish_id: string
  dish_name: string
  restaurant_id: string
  restaurant_name: string
  veg_type: string
  jain_friendly: boolean
  allergens: string[]
  quantity: number
  unit_price: number
  line_total: number
  prep_minutes: number
  eta_minutes: number
  safety_note: string | null
}

export interface Cart {
  cart_id: string
  user_id: string
  version: number
  restaurant_id: string | null
  restaurant_name: string | null
  items: CartItem[]
  item_count: number
  subtotal: number
  delivery_fee: number
  taxes: number
  total_amount: number
  estimated_eta_minutes: number
  eta_source: string
  user_budget?: number
  exceeds_user_budget?: boolean
  budget_warning?: string | null
  requires_high_value_confirmation: boolean
}

export interface OrderPreview {
  confirmation_id: string
  cart_version: number
  restaurant_id: string
  restaurant_name: string
  items: CartItem[]
  subtotal: number
  delivery_fee: number
  taxes: number
  total_amount: number
  estimated_eta_minutes: number
  eta_source: string
  delivery_address: string
  expires_at: string
  user_budget?: number
  exceeds_user_budget?: boolean
  budget_warning?: string | null
  requires_high_value_confirmation: boolean
  high_value_message: string | null
  safety_summary: string[]
  message: string
}

export interface OrderEvent {
  status: string
  note: string
  created_at: string
}

export interface Order {
  order_id: string
  user_id: string
  confirmation_id: string
  restaurant_id: string
  restaurant_name: string
  status: 'PLACED' | 'ACCEPTED' | 'PREPARING' | 'OUT_FOR_DELIVERY' | 'DELIVERED' | 'CANCELLED'
  items: CartItem[]
  subtotal: number
  delivery_fee: number
  taxes: number
  total_amount: number
  estimated_eta_minutes: number
  eta_source: string
  delivery_address: string
  high_value_acknowledged: boolean
  can_cancel: boolean
  cancelled_reason: string | null
  created_at: string
  updated_at: string
  events: OrderEvent[]
}

export interface ToolCallTrace {
  tool: string
  args: Record<string, unknown>
  status: 'ok' | 'blocked' | 'error'
  summary: string
  latency_ms: number
}

export interface NegotiationSuggestion {
  constraint: string
  original: string
  proposed: string
  matching_count: number
  label: string
}

export interface Negotiation {
  has_exact_match: boolean
  hard_constraints_preserved: {
    diet: string
    allergens: string[]
    open_only: boolean
  }
  suggestions: NegotiationSuggestion[]
  requires_user_approval: boolean
  message: string
}

export interface ChatTurnMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  agent_mode?: string
  tool_calls?: ToolCallTrace[]
  recommendations?: DishRecommendation[]
  negotiation?: Negotiation | null
  preview?: OrderPreview | null
  order?: Order | null
  safety_alerts?: string[]
  latency_ms?: number
}

export interface AgentStatus {
  llm_configured: boolean
  provider: string
  model: string
  mcp_endpoint: string
  high_value_threshold_inr: number
}
