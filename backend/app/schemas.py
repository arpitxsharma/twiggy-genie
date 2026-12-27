from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


DietType = Literal["veg", "jain", "eggetarian", "nonveg"]
ConstraintStatus = Literal["VERIFIED", "FAILED", "UNKNOWN", "MATCHED"]
OrderStatus = Literal[
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
    "CANCELLED",
]


# --- Auth & Profile ---

class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    name: str = Field(min_length=1, max_length=120)
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Bengaluru"
    address: str = "Indiranagar, Bengaluru"
    budget: int = Field(default=500, ge=50, le=50000)
    spice_preference: int = Field(default=3, ge=0, le=5)
    preferred_cuisines: list[str] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    diet: DietType | None = None
    allergens: list[str] | None = None
    city: str | None = None
    address: str | None = None
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    budget: int | None = Field(default=None, ge=50, le=50000)
    spice_preference: int | None = Field(default=None, ge=0, le=5)
    preferred_cuisines: list[str] | None = None


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    role: str
    is_eval: bool
    diet: str
    allergens: list[str]
    city: str
    address: str
    lat: float | None = None
    lng: float | None = None
    budget: int
    spice_preference: int
    preferred_cuisines: list[str]
    created_at: datetime


class AuthResponse(BaseModel):
    token: str
    expires_at: datetime
    user: UserProfileOut


class EvalTokenRequest(BaseModel):
    diet: DietType = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Pune"
    budget: int = Field(default=500, ge=50, le=50000)
    address: str | None = None


class EvalTokenResponse(BaseModel):
    token: str
    user_id: str
    expires_at: datetime
    profile: dict[str, Any]


# --- Constraint Ledger ---

class ConstraintCheck(BaseModel):
    name: str
    kind: Literal["hard", "soft"]
    status: ConstraintStatus
    reason: str
    evidence_source: str


class DishRecommendation(BaseModel):
    dish_id: str
    restaurant_id: str
    restaurant_name: str
    restaurant_cuisine: str
    restaurant_rating: float
    restaurant_is_open: bool
    city: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    allergen_data_status: Literal["DECLARED", "UNKNOWN_EMPTY"]
    price: int
    prep_minutes: int
    eta_minutes: int
    eta_source: str
    distance_km: float
    rating: float
    eligible: bool
    has_unknown_safety: bool
    rank_score: float
    rank_explanation: str
    nutrition: dict[str, Any] | None = None
    nutrition_match_tier: Literal["none", "ingredient_estimate", "mismatch"] = "none"
    constraints: list[ConstraintCheck]


class RestaurantOut(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    description_flagged: bool = False
    injection_warning: str | None = None
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int
    distance_km: float
    eta_minutes: int
    eta_source: str


# --- Cart & Orders ---

class CartAddRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=25)


class CartUpdateRequest(BaseModel):
    quantity: int = Field(ge=0, le=25)


class CartItemOut(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    veg_type: str
    jain_friendly: bool
    allergens: list[str]
    quantity: int
    unit_price: int
    line_total: int
    prep_minutes: int
    eta_minutes: int
    safety_note: str | None = None


class CartOut(BaseModel):
    cart_id: str
    user_id: str
    version: int
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    items: list[CartItemOut]
    item_count: int
    subtotal: int
    delivery_fee: int
    taxes: int
    total_amount: int
    estimated_eta_minutes: int
    eta_source: str
    user_budget: int = 500
    exceeds_user_budget: bool = False
    budget_warning: str | None = None
    requires_high_value_confirmation: bool


class OrderPreviewOut(BaseModel):
    confirmation_id: str
    cart_version: int
    restaurant_id: str
    restaurant_name: str
    items: list[CartItemOut]
    subtotal: int
    delivery_fee: int
    taxes: int
    total_amount: int
    estimated_eta_minutes: int
    eta_source: str
    delivery_address: str
    expires_at: datetime
    user_budget: int = 500
    exceeds_user_budget: bool = False
    budget_warning: str | None = None
    requires_high_value_confirmation: bool
    high_value_message: str | None = None
    safety_summary: list[str]
    message: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False
    idempotency_key: str | None = Field(default=None, max_length=128)


class CancelOrderRequest(BaseModel):
    reason: str = Field(default="Cancelled by user", max_length=255)


class OrderEventOut(BaseModel):
    status: str
    note: str
    created_at: datetime


class OrderOut(BaseModel):
    order_id: str
    user_id: str
    confirmation_id: str
    restaurant_id: str
    restaurant_name: str
    status: str
    items: list[dict[str, Any]]
    subtotal: int
    delivery_fee: int
    taxes: int
    total_amount: int
    estimated_eta_minutes: int
    eta_source: str
    delivery_address: str
    high_value_acknowledged: bool
    can_cancel: bool
    cancelled_reason: str | None = None
    created_at: datetime
    updated_at: datetime
    events: list[OrderEventOut]


# --- Chat ---

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None
    approve_confirmation_id: str | None = None
    confirm_high_value: bool = False
