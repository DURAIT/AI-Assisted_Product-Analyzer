from typing import Literal, Optional

from pydantic import BaseModel, Field

Category = Literal["product", "food", "grocery", "medicine", "dress"]
Language = Literal["english", "tamil", "tanglish"]


class AnalyzeRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    extra_details: str = ""  # user's answers to clarifying questions
    platforms: Optional[list[str]] = None
    skip_clarification: bool = False
    delivery_location: str = Field(min_length=2, max_length=120)  # city / area / pincode
    # Structured filters chosen in the UI (all optional)
    budget_min: Optional[float] = Field(default=None, ge=0)
    budget_max: Optional[float] = Field(default=None, ge=0)
    min_rating: Optional[float] = Field(default=None, ge=0, le=5)
    in_stock_only: bool = False
    preferred_attributes: list[str] = Field(default_factory=list)


class QueryUnderstanding(BaseModel):
    """What the AI understood from the (English / Tamil / Tanglish) query."""

    original_query: str = ""
    english_query: str = Field(description="Query translated to concise English search text")
    language: Language = "english"
    category: Category = "product"
    needs_clarification: bool = False
    questions: list[str] = Field(default_factory=list, description="Max 3 short follow-up questions")
    budget_max: Optional[float] = Field(default=None, description="Max budget in INR if stated")
    attributes: list[str] = Field(default_factory=list, description="Key requirements, e.g. '8GB RAM', 'spicy'")


class Review(BaseModel):
    author: str
    rating: int
    text: str


class Listing(BaseModel):
    platform: str
    title: str
    brand: str
    category: Category
    price: float
    currency: str = "INR"
    rating: float
    review_count: int
    in_stock: bool = True
    delivery_eta: str = ""
    delivery_minutes: int = 0
    delivery_date: str = ""  # human-readable expected delivery, e.g. "Tue, 25 Nov"
    vendor_name: str = ""
    vendor_location: str = ""
    specs: dict[str, str] = Field(default_factory=dict)
    reviews: list[Review] = Field(default_factory=list)
    price_history: list[float] = Field(default_factory=list)  # oldest -> newest, weekly
    url: str = ""  # link to buy / view on the platform
    image_url: str = ""
    fallback_image_url: str = ""  # offline placeholder used if image_url fails to load
    source: Literal["live", "demo"] = "demo"


class ScoredListing(Listing):
    rank: int = 0
    score: float = 0.0
    sentiment: float = 0.0  # 0..1 from review text
    tag: str = ""


class PlatformStat(BaseModel):
    platform: str
    avg_price: float
    avg_rating: float
    total_reviews: int
    avg_score: float
    source: str


class NameValue(BaseModel):
    name: str
    value: float


class Recommendation(BaseModel):
    best_overall: Optional[ScoredListing] = None
    best_value: Optional[ScoredListing] = None
    cheapest: Optional[ScoredListing] = None
    top_rated: Optional[ScoredListing] = None


class SummaryText(BaseModel):
    """Final English summary shown to the user (LLM-written, data-grounded)."""

    headline: str
    summary: str
    pros: list[str] = Field(default_factory=list)
    cons: list[str] = Field(default_factory=list)
    buy_advice: str


class AnalysisResponse(BaseModel):
    status: Literal["needs_clarification", "complete"]
    understanding: QueryUnderstanding
    run_id: Optional[str] = None
    listings: list[ScoredListing] = Field(default_factory=list)
    platform_stats: list[PlatformStat] = Field(default_factory=list)
    brand_share: list[NameValue] = Field(default_factory=list)
    rating_distribution: list[NameValue] = Field(default_factory=list)
    price_trend: list[dict] = Field(default_factory=list)
    recommendation: Optional[Recommendation] = None
    summary: Optional[SummaryText] = None
    csv_url: Optional[str] = None
    delivery_location: str = ""
    llm_mode: Literal["openai", "heuristic"] = "heuristic"
    deal_score: Optional[float] = None
    potential_savings: Optional[float] = None
    who_should_buy: str = ""


class SignupRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    name: str = Field(default="", max_length=120)


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserPublic"


class TwoFactorChallenge(BaseModel):
    requires_2fa: bool = True
    challenge_token: str
    message: str = "Enter the 6-digit code sent to your recovery Gmail."
    dev_otp: Optional[str] = None


class Verify2FARequest(BaseModel):
    challenge_token: str
    code: str = Field(min_length=6, max_length=6)


class Resend2FARequest(BaseModel):
    challenge_token: str


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=120)
    theme_preference: Optional[str] = Field(default=None, max_length=40)
    default_location: Optional[str] = Field(default=None, max_length=120)


class UserPublic(BaseModel):
    id: int
    email: str
    name: str
    theme_preference: str
    default_location: str
    recovery_email: Optional[str] = None
    recovery_email_verified: bool
    two_factor_enabled: bool


class SecurityStatus(BaseModel):
    two_factor_enabled: bool
    recovery_email: Optional[str] = None
    recovery_email_verified: bool
    smtp_configured: bool


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    email: str
    code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=8, max_length=128)


class RecoveryEmailStart(BaseModel):
    recovery_email: str


class RecoveryEmailVerify(BaseModel):
    code: str = Field(min_length=6, max_length=6)


class Disable2FARequest(BaseModel):
    current_password: str


class ShortlistCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    platform: str = ""
    price: float = 0
    rating: float = 0
    reviews_count: int = 0
    url: str = ""
    category: str = "product"
    target_price: Optional[float] = None
    notes: str = ""
    source: str = "demo"


class ShortlistUpdate(BaseModel):
    target_price: Optional[float] = None
    notes: Optional[str] = None


class ShortlistOut(BaseModel):
    id: int
    title: str
    platform: str
    price: float
    rating: float
    reviews_count: int
    url: str
    category: str
    target_price: Optional[float] = None
    notes: str
    source: str
    created_at: str


class HistoryItem(BaseModel):
    id: str
    query: str
    translated_query: str
    language: str
    category: str
    location: str
    best_pick_title: str
    best_pick_price: Optional[float] = None
    listings_count: int
    created_at: str


TokenResponse.model_rebuild()
