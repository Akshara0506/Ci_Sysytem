"""
📋 Pydantic Request/Response Schemas for Input Validation
Ensures type safety, validation, and automatic OpenAPI documentation
"""

from pydantic import BaseModel, Field, validator, HttpUrl
from typing import List, Optional
from datetime import datetime
from enum import Enum


# ═══════════════════════════════════════════════════════════════════════════════
# ENUMS FOR CONSTRAINED CHOICES
# ═══════════════════════════════════════════════════════════════════════════════

class PlatformEnum(str, Enum):
    """Allowed e-commerce platforms"""
    AMAZON = "Amazon"
    FLIPKART = "Flipkart"
    EBAY = "eBay"


class SeverityEnum(str, Enum):
    """Alert/notification severity levels"""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class NotificationTypeEnum(str, Enum):
    """Types of notifications"""
    SCRAPE_COMPLETE = "SCRAPE_COMPLETE"
    INSIGHT = "INSIGHT"
    ALERT = "ALERT"
    MONITOR = "MONITOR"
    SYSTEM = "SYSTEM"


class InsightTypeEnum(str, Enum):
    """Types of insights"""
    PRICE_DROP = "PRICE_DROP"
    COMPLAINT_SPIKE = "COMPLAINT_SPIKE"
    OPPORTUNITY = "OPPORTUNITY"
    RATING_TREND = "RATING_TREND"


class AlertTypeEnum(str, Enum):
    """Types of alerts"""
    PRICE_DROP = "PRICE_DROP"
    COMPLAINT_SPIKE = "COMPLAINT_SPIKE"
    RATING_TREND = "RATING_TREND"


class DealTypeEnum(str, Enum):
    """Types of deals"""
    PRICE_DROP = "PRICE_DROP"
    BEST_DEAL = "BEST_DEAL"
    BETTER_ALTERNATIVE = "BETTER_ALTERNATIVE"
    BULK_DISCOUNT = "BULK_DISCOUNT"


class PricingStrategyEnum(str, Enum):
    """Pricing strategy types"""
    COMPETITIVE = "COMPETITIVE"
    PREMIUM = "PREMIUM"
    VALUE = "VALUE"
    PENETRATION = "PENETRATION"


# ═══════════════════════════════════════════════════════════════════════════════
# REQUEST SCHEMAS (Input Validation)
# ═══════════════════════════════════════════════════════════════════════════════

class ProductScrapeRequest(BaseModel):
    """Request to scrape a product URL"""
    url: HttpUrl = Field(..., description="Product URL to scrape")
    priority: int = Field(5, ge=1, le=10, description="Scrape priority (1-10)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://amazon.com/dp/B123456",
                "priority": 8
            }
        }


class ReviewPayload(BaseModel):
    """Single review data"""
    review_text: str = Field(..., min_length=10, max_length=5000)
    rating: float = Field(..., ge=0, le=5)
    date_str: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "review_text": "Great product, very useful",
                "rating": 4.5,
                "date_str": "2024-01-15"
            }
        }


class IngestPayload(BaseModel):
    """Live scraped data from Chrome extension"""
    url: HttpUrl
    platform: PlatformEnum
    title: str = Field(..., min_length=3, max_length=500)
    price: float = Field(..., ge=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    rating: Optional[float] = Field(None, ge=0, le=5)
    review_count: int = Field(default=0, ge=0)
    reviews: List[ReviewPayload] = Field(default_factory=list, max_items=1000)
    image_url: Optional[HttpUrl] = None
    
    @validator('title')
    def title_not_empty(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError('Title cannot be empty')
        return v.strip()
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://amazon.com/dp/B123456",
                "platform": "Amazon",
                "title": "Wireless Headphones",
                "price": 99.99,
                "currency": "USD",
                "rating": 4.3,
                "review_count": 156,
                "reviews": []
            }
        }


class PaginationParams(BaseModel):
    """Pagination parameters for list endpoints"""
    skip: int = Field(0, ge=0, description="Number of items to skip")
    limit: int = Field(50, ge=1, le=1000, description="Maximum items to return")
    
    class Config:
        json_schema_extra = {
            "example": {"skip": 0, "limit": 50}
        }


# ═══════════════════════════════════════════════════════════════════════════════
# RESPONSE SCHEMAS (Output)
# ═══════════════════════════════════════════════════════════════════════════════

class ProductResponse(BaseModel):
    """Product response model"""
    id: int
    platform: str
    product_url: str
    title: str
    price: float
    currency: str
    rating: Optional[float]
    review_count: int
    image_url: Optional[str]
    last_updated: datetime
    
    class Config:
        from_attributes = True


class ReviewResponse(BaseModel):
    """Review response model"""
    id: int
    product_id: int
    review_text: str
    rating: Optional[float]
    sentiment_score: Optional[float]
    sentiment_label: Optional[str]
    date_posted: datetime
    
    class Config:
        from_attributes = True


class InsightResponse(BaseModel):
    """Insight response model"""
    id: int
    product_id: int
    insight_text: str
    insight_type: str
    actionable_recommendation: Optional[str]
    confidence_score: float
    created_at: datetime
    
    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    """Alert response model"""
    id: int
    product_id: int
    alert_type: str
    severity: str
    message: str
    is_acknowledged: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class RecommendationResponse(BaseModel):
    """Recommendation response model"""
    id: int
    product_id: int
    recommendation_text: str
    rationale: Optional[str]
    priority: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class NotificationResponse(BaseModel):
    """Notification response model"""
    id: int
    product_id: Optional[int]
    notification_type: str
    severity: str
    title: str
    message: str
    is_read: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class DashboardResponse(BaseModel):
    """Complete dashboard response"""
    product: ProductResponse
    reviews_count: int
    avg_sentiment: Optional[float]
    price_trend: Optional[str]
    alerts: List[AlertResponse]
    insights: List[InsightResponse]
    recommendations: List[RecommendationResponse]


class PaginatedResponse(BaseModel):
    """Generic paginated response wrapper"""
    total: int
    skip: int
    limit: int
    items: list
    
    class Config:
        json_schema_extra = {
            "example": {
                "total": 100,
                "skip": 0,
                "limit": 50,
                "items": []
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response"""
    status: str = "error"
    code: int
    message: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "error",
                "code": 400,
                "message": "Bad Request",
                "detail": "Invalid input parameter",
                "timestamp": "2024-01-15T10:30:00Z"
            }
        }


# ═══════════════════════════════════════════════════════════════════════════════
# B2B/B2C SPECIFIC SCHEMAS
# ═══════════════════════════════════════════════════════════════════════════════

class PriceComparisonResponse(BaseModel):
    """Price comparison across platforms"""
    product_id: int
    platform: str
    price: float
    currency: str
    rank: int  # 1=cheapest
    savings_vs_avg: float
    
    class Config:
        from_attributes = True


class DealRecommendationResponse(BaseModel):
    """Deal recommendation response"""
    id: int
    product_id: int
    deal_type: str
    recommendation_text: str
    savings_amount: Optional[float]
    savings_percentage: Optional[float]
    alternative_platform: Optional[str]
    alternative_url: Optional[str]
    confidence_score: float
    created_at: datetime
    
    class Config:
        from_attributes = True


class PricingStrategyResponse(BaseModel):
    """B2B pricing strategy response"""
    id: int
    product_id: int
    strategy_type: str
    recommended_price: float
    competitor_avg_price: Optional[float]
    market_trend: Optional[str]
    demand_level: Optional[str]
    potential_roi: Optional[float]
    confidence: float
    rationale: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
