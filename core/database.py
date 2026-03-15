import os
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Text, Boolean, DateTime,
    ForeignKey, Index, UniqueConstraint, CheckConstraint, event
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime, timezone
from enum import Enum

def _utcnow():
    return datetime.now(timezone.utc)

Base = declarative_base()

# ═══════════════════════════════════════════════════════════════════════════════
# CORE PRODUCT & REVIEW MODELS
# ═══════════════════════════════════════════════════════════════════════════════

class Product(Base):
    __tablename__ = 'products'
    
    id = Column(Integer, primary_key=True)
    platform = Column(String(50), nullable=False, index=True)  # e.g., Amazon, Flipkart
    product_url = Column(String(500), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False, index=True)
    price = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    rating = Column(Float)
    review_count = Column(Integer, default=0)
    image_url = Column(String(500))
    last_updated = Column(DateTime, default=_utcnow)
    
    # Relationships
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")
    price_history = relationship("PriceHistory", back_populates="product", cascade="all, delete-orphan")
    insights = relationship("Insight", back_populates="product", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="product", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="product", cascade="all, delete-orphan")
    
    # Indices for common queries
    __table_args__ = (
        Index('idx_platform_rating', 'platform', 'rating'),
        Index('idx_platform_price', 'platform', 'price'),
        CheckConstraint('price >= 0', name='ck_product_price_positive'),
        CheckConstraint('rating >= 0 AND rating <= 5', name='ck_product_rating_valid'),
    )

class Review(Base):
    __tablename__ = 'reviews'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    review_text = Column(Text, nullable=False)
    rating = Column(Float)
    sentiment_score = Column(Float)
    sentiment_label = Column(String(20))  # POSITIVE, NEGATIVE, NEUTRAL
    extracted_complaints = Column(String(500))  # comma separated keywords
    date_posted = Column(DateTime, default=_utcnow, index=True)
    
    # Relationship
    product = relationship("Product", back_populates="reviews")
    
    # Indices
    __table_args__ = (
        Index('idx_product_sentiment', 'product_id', 'sentiment_label'),
        Index('idx_review_date', 'date_posted'),
    )

class PriceHistory(Base):
    __tablename__ = 'price_history'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    price = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    captured_at = Column(DateTime, default=_utcnow, index=True)
    
    # Relationship
    product = relationship("Product", back_populates="price_history")
    
    # Indices
    __table_args__ = (
        Index('idx_price_history_time', 'product_id', 'captured_at'),
        CheckConstraint('price >= 0', name='ck_price_history_positive'),
    )

# ═══════════════════════════════════════════════════════════════════════════════
# INTELLIGENCE & INSIGHTS MODELS
# ═══════════════════════════════════════════════════════════════════════════════

class Insight(Base):
    __tablename__ = 'insights'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    insight_text = Column(Text, nullable=False)
    insight_type = Column(String(50), nullable=False, index=True)  # e.g., PRICE_DROP, COMPLAINT_SPIKE, OPPORTUNITY
    actionable_recommendation = Column(Text)
    confidence_score = Column(Float, default=1.0)
    created_at = Column(DateTime, default=_utcnow, index=True)
    
    # Relationship
    product = relationship("Product", back_populates="insights")
    
    # Indices
    __table_args__ = (
        Index('idx_insight_type_time', 'insight_type', 'created_at'),
        CheckConstraint('confidence_score >= 0 AND confidence_score <= 1', name='ck_insight_confidence_valid'),
    )

class Recommendation(Base):
    __tablename__ = 'recommendations'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    recommendation_text = Column(Text, nullable=False)
    rationale = Column(Text)
    priority = Column(Integer, default=5)  # 1-10 priority scale
    created_at = Column(DateTime, default=_utcnow, index=True)
    
    # Relationship
    product = relationship("Product", back_populates="recommendations")
    
    # Indices
    __table_args__ = (
        Index('idx_recommendation_priority', 'product_id', 'priority'),
        CheckConstraint('priority >= 1 AND priority <= 10', name='ck_recommendation_priority_valid'),
    )

class Alert(Base):
    __tablename__ = 'alerts'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    alert_type = Column(String(50), nullable=False, index=True)  # PRICE_DROP, COMPLAINT_SPIKE, RATING_TREND
    severity = Column(String(20), nullable=False)  # LOW, MEDIUM, HIGH
    message = Column(Text, nullable=False)
    is_acknowledged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow, index=True)
    
    # Relationship
    product = relationship("Product", back_populates="alerts")
    
    # Indices
    __table_args__ = (
        Index('idx_alert_severity_time', 'severity', 'created_at'),
        Index('idx_alert_product_unack', 'product_id', 'is_acknowledged'),
    )

class CompetitorTracking(Base):
    __tablename__ = 'competitor_tracking'
    
    id = Column(Integer, primary_key=True)
    my_product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    competitor_product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)
    created_at = Column(DateTime, default=_utcnow)
    
    # Indices
    __table_args__ = (
        Index('idx_competitor_pair', 'my_product_id', 'competitor_product_id'),
        UniqueConstraint('my_product_id', 'competitor_product_id', name='uq_competitor_pair'),
    )

# ═══════════════════════════════════════════════════════════════════════════════
# NOTIFICATION & MONITORING MODELS
# ═══════════════════════════════════════════════════════════════════════════════

class Notification(Base):
    __tablename__ = 'notifications'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=True, index=True)
    notification_type = Column(String(50), nullable=False, index=True)  # SCRAPE_COMPLETE, INSIGHT, ALERT, MONITOR, SYSTEM
    severity = Column(String(20), default="INFO")  # INFO, SUCCESS, WARNING, DANGER
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=_utcnow, index=True)
    expires_at = Column(DateTime, nullable=True)  # For auto-cleanup
    
    # Indices
    __table_args__ = (
        Index('idx_notification_read_time', 'is_read', 'created_at'),
        Index('idx_notification_expires', 'expires_at'),
    )


class MonitorJob(Base):
    __tablename__ = 'monitor_jobs'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=True)  # NULL = monitor ALL products
    interval_minutes = Column(Integer, default=30)
    is_active = Column(Boolean, default=True, index=True)
    last_run = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=_utcnow)


# ═══════════════════════════════════════════════════════════════════════════════
# CROSS-PLATFORM PRODUCT MATCHING & PRICE INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════════════

class ProductCatalog(Base):
    """Master catalog of unique products (deduplicated across platforms)"""
    __tablename__ = 'product_catalog'
    
    id = Column(Integer, primary_key=True)
    canonical_name = Column(String(500), nullable=False, index=True)  # Normalized product name
    brand = Column(String(255), nullable=True, index=True)
    category = Column(String(255), nullable=True, index=True)
    asin = Column(String(100), nullable=True, unique=True, index=True)  # Amazon ASIN if available
    ean = Column(String(100), nullable=True, unique=True, index=True)   # EAN/UPC if available
    generic_hash = Column(String(64), nullable=True, unique=True, index=True)  # Hash of normalized title for matching
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    
    # Relationships
    matches = relationship("ProductMatch", back_populates="catalog", cascade="all, delete-orphan")
    demand_patterns = relationship("DemandPattern", back_populates="catalog", cascade="all, delete-orphan")


class ProductMatch(Base):
    """Mapping of platform-specific products to canonical products"""
    __tablename__ = 'product_matches'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)  # Platform-specific product ID
    catalog_id = Column(Integer, ForeignKey('product_catalog.id', ondelete='CASCADE'), nullable=False, index=True)  # Link to ProductCatalog
    match_confidence = Column(Float, nullable=False)  # 0.0-1.0 confidence score
    match_method = Column(String(50), nullable=False)  # "HASH", "TITLE", "ASIN", "MANUAL"
    created_at = Column(DateTime, default=_utcnow)
    
    # Relationships
    catalog = relationship("ProductCatalog", back_populates="matches")
    
    # Indices and constraints
    __table_args__ = (
        Index('idx_product_match_confidence', 'product_id', 'match_confidence'),
        UniqueConstraint('product_id', 'catalog_id', name='uq_product_catalog_match'),
        CheckConstraint('match_confidence >= 0 AND match_confidence <= 1', name='ck_match_confidence'),
    )


class PriceComparison(Base):
    """Pre-computed price comparison across platforms"""
    __tablename__ = 'price_comparisons'
    
    id = Column(Integer, primary_key=True)
    catalog_id = Column(Integer, ForeignKey('product_catalog.id', ondelete='CASCADE'), nullable=False, unique=True)  # Reference to ProductCatalog
    cheapest_product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False)  # Platform product with lowest price
    cheapest_platform = Column(String(50), nullable=False)  # e.g., "Amazon", "Flipkart"
    cheapest_price = Column(Float, nullable=False)
    cheapest_url = Column(String(500), nullable=False)
    average_price = Column(Float, nullable=False)
    max_price = Column(Float, nullable=False)
    min_price = Column(Float, nullable=False)
    price_range = Column(Float)  # max - min
    savings_potential = Column(Float)  # max - min savings opportunity
    vendor_count = Column(Integer, nullable=False)  # Number of platforms selling this product
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    
    # Indices
    __table_args__ = (
        Index('idx_price_comparison_time', 'updated_at'),
        CheckConstraint('price_range >= 0', name='ck_price_range'),
        CheckConstraint('vendor_count >= 1', name='ck_vendor_count'),
    )


class DealRecommendation(Base):
    """AI-generated deal recommendations for users"""
    __tablename__ = 'deal_recommendations'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(String(100), nullable=True, index=True)  # For B2C personalization
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True)  # Platform-specific product
    catalog_id = Column(Integer, ForeignKey('product_catalog.id', ondelete='CASCADE'), nullable=False)  # Canonical product
    deal_type = Column(String(50), nullable=False, index=True)  # "PRICE_DROP", "BEST_DEAL", "BETTER_ALTERNATIVE", "BULK_DISCOUNT"
    recommendation_text = Column(Text, nullable=False)
    savings_amount = Column(Float)  # How much they'd save
    savings_percentage = Column(Float)  # Percentage savings
    alternative_platform = Column(String(50), nullable=True)  # Where to buy instead
    alternative_url = Column(String(500), nullable=True)  # Direct link
    confidence_score = Column(Float, nullable=False)  # 0.0-1.0
    is_read = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=_utcnow, index=True)
    
    # Indices
    __table_args__ = (
        Index('idx_deal_user_read', 'user_id', 'is_read'),
        Index('idx_deal_type_time', 'deal_type', 'created_at'),
        CheckConstraint('confidence_score >= 0 AND confidence_score <= 1', name='ck_deal_confidence'),
    )


class PricingStrategy(Base):
    """B2B Pricing strategies for sellers"""
    __tablename__ = 'pricing_strategies'
    
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey('products.id', ondelete='CASCADE'), nullable=False, unique=True)
    strategy_type = Column(String(50), nullable=False, index=True)  # "COMPETITIVE", "PREMIUM", "VALUE", "PENETRATION"
    recommended_price = Column(Float, nullable=False)
    competitor_avg_price = Column(Float)
    market_trend = Column(String(50))  # "RISING", "FALLING", "STABLE"
    demand_level = Column(String(50))  # "HIGH", "MEDIUM", "LOW"
    rationale = Column(Text)
    potential_roi = Column(Float)  # Expected ROI percentage
    confidence = Column(Float, nullable=False)  # 0.0-1.0
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)
    
    # Constraints
    __table_args__ = (
        CheckConstraint('recommended_price >= 0', name='ck_pricing_price'),
        CheckConstraint('confidence >= 0 AND confidence <= 1', name='ck_pricing_confidence'),
    )


class DemandPattern(Base):
    """Track demand patterns from reviews and sales data"""
    __tablename__ = 'demand_patterns'
    
    id = Column(Integer, primary_key=True)
    catalog_id = Column(Integer, ForeignKey('product_catalog.id', ondelete='CASCADE'), nullable=False, index=True)  # Canonical product
    period = Column(String(20), nullable=False, index=True)  # "DAILY", "WEEKLY", "MONTHLY"
    demand_score = Column(Float)  # 0.0-100.0
    trend_direction = Column(String(50))  # "INCREASING", "DECREASING", "STABLE"
    review_velocity = Column(Integer)  # New reviews in period
    sentiment_trend = Column(String(50))  # "POSITIVE", "NEGATIVE", "NEUTRAL"
    search_interest = Column(Float, nullable=True)  # From external data
    seasonal_factor = Column(Float)  # 0.5-2.0 for seasonal multiplier
    created_at = Column(DateTime, default=_utcnow)
    
    # Relationship
    catalog = relationship("ProductCatalog", back_populates="demand_patterns")
    
    # Indices
    __table_args__ = (
        Index('idx_demand_catalog_period', 'catalog_id', 'period'),
        CheckConstraint('demand_score >= 0 AND demand_score <= 100', name='ck_demand_score'),
        CheckConstraint('seasonal_factor > 0', name='ck_seasonal_factor'),
    )


class PlatformMetrics(Base):
    """Cross-platform metrics for analysis"""
    __tablename__ = 'platform_metrics'
    
    id = Column(Integer, primary_key=True)
    platform = Column(String(50), nullable=False, index=True)  # "Amazon", "Flipkart", "eBay", etc.
    date = Column(DateTime, default=_utcnow, index=True)
    avg_price_level = Column(Float)  # Average prices on platform
    total_products_indexed = Column(Integer)  # Total products tracked
    median_rating = Column(Float)
    avg_review_count = Column(Integer)
    market_activity_score = Column(Float)  # 0-100, how active is the platform
    
    # Constraints
    __table_args__ = (
        Index('idx_platform_date', 'platform', 'date'),
        CheckConstraint('market_activity_score >= 0 AND market_activity_score <= 100', name='ck_activity_score'),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# DATABASE INITIALIZATION WITH CONNECTION POOLING
# ═══════════════════════════════════════════════════════════════════════════════

import os
from sqlalchemy.pool import QueuePool, StaticPool

_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///ci_database.db")

# SQLite connection config (for development/testing)
if _DATABASE_URL.startswith("sqlite"):
    _CONNECT_ARGS = {"check_same_thread": False}
    _POOL_CONFIG = {"poolclass": StaticPool}
# PostgreSQL/MySQL connection config (for production)
else:
    _CONNECT_ARGS = {}
    _POOL_CONFIG = {
        "poolclass": QueuePool,
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,
        "pool_recycle": 3600,
    }

# Create engine with proper configuration
engine = create_engine(
    _DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",
    connect_args=_CONNECT_ARGS,
    **_POOL_CONFIG
)

# Create all tables
Base.metadata.create_all(engine)

# Session factory
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def get_db():
    """Dependency for FastAPI endpoints to get a database session."""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db.rollback()
        raise
    finally:
        db.close()


def get_db_direct():
    """Direct database session for non-FastAPI contexts."""
    return SessionLocal()


# ═══════════════════════════════════════════════════════════════════════════════
# DATABASE INITIALIZATION & TESTING
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("✅ Database model initialization complete")
    print(f"📊 Database URL: {_DATABASE_URL}")
    print(f"💾 Tables created: {len(Base.metadata.tables)} tables")
