"""
🛍️ B2C & B2B API Endpoints
Cross-platform price comparison, deal recommendations, and pricing strategies
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from core.database import SessionLocal, get_db
from core.logging_config import logger_api
from ai_engine.product_matcher import ProductMatcher, BulkProductMatcher
from ai_engine.price_comparison import PriceComparisonEngine
from ai_engine.deal_recommender import DealRecommender
from ai_engine.pricing_strategy import PricingStrategyEngine


router = APIRouter(prefix="/api", tags=["B2B & B2C"])


# ═══════════════════════════════════════════════════════════════════════════════
# PRODUCT MATCHING & DEDUPLICATION
# ═══════════════════════════════════════════════════════════════════════════════

@router.post("/products/match")
def match_all_products(db: Session = Depends(get_db)):
    """Match all unmatched products across platforms"""
    try:
        logger_api.info("Starting product matching")
        matcher = BulkProductMatcher(db)
        stats = matcher.match_all_products()
        return {
            "status": "completed",
            "statistics": stats,
            "message": f"Matched {stats['total_processed']} products"
        }
    except Exception as e:
        logger_api.error(f"Error matching products: {str(e)}")
        raise HTTPException(status_code=500, detail="Product matching failed")


@router.get("/products/{product_id}/duplicates")
def get_product_duplicates(product_id: int, db: Session = Depends(get_db)):
    """Get all platform versions of a product"""
    try:
        from core.database import ProductMatch
        
        match = db.query(ProductMatch).filter(ProductMatch.product_id == product_id).first()
        if not match:
            raise HTTPException(status_code=404, detail="Product not found")
        
        matcher = BulkProductMatcher(db)
        duplicates = matcher.get_product_duplicates(match.catalog_id)
        
        logger_api.info(f"Found {len(duplicates)} versions of product {product_id}")
        return {
            "product_id": product_id,
            "catalog_id": match.catalog_id,
            "duplicate_count": len(duplicates),
            "versions": duplicates
        }
    except HTTPException:
        raise
    except Exception as e:
        logger_api.error(f"Error getting duplicates: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get product duplicates")


# ═══════════════════════════════════════════════════════════════════════════════
# PRICE COMPARISON (B2C)
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/compare-prices/{catalog_id}")
def compare_prices_across_platforms(catalog_id: int, db: Session = Depends(get_db)):
    """Get price comparison for a product across all platforms"""
    try:
        logger_api.info(f"Comparing prices for catalog {catalog_id}")
        engine = PriceComparisonEngine(db)
        comparison = engine.compare_by_catalog(catalog_id)
        
        if not comparison:
            raise HTTPException(status_code=404, detail="No products found for this catalog")
        
        return {
            "status": "success",
            "comparison": comparison
        }
    except HTTPException:
        raise
    except Exception as e:
        logger_api.error(f"Error comparing prices: {str(e)}")
        raise HTTPException(status_code=500, detail="Price comparison failed")


@router.get("/best-deals")
def get_best_deals(limit: int = 20, db: Session = Depends(get_db)):
    """Get products with highest savings potential (B2C)"""
    try:
        logger_api.info(f"Fetching top {limit} deals")
        engine = PriceComparisonEngine(db)
        deals = engine.get_best_deals(limit=limit)
        
        return {
            "count": len(deals),
            "deals": deals
        }
    except Exception as e:
        logger_api.error(f"Error getting best deals: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get deals")


@router.get("/price-drops")
def detect_price_drops(threshold_pct: float = 0.10, db: Session = Depends(get_db)):
    """Detect significant price drops across all products"""
    try:
        logger_api.info(f"Detecting price drops > {threshold_pct*100}%")
        engine = PriceComparisonEngine(db)
        drops = engine.detect_price_drops(threshold_pct=threshold_pct)
        
        return {
            "count": len(drops),
            "threshold_percentage": threshold_pct * 100,
            "price_drops": drops
        }
    except Exception as e:
        logger_api.error(f"Error detecting price drops: {str(e)}")
        raise HTTPException(status_code=500, detail="Price drop detection failed")


@router.get("/auto-compare")
def auto_compare_across_sites(
    product_name: str,
    search_terms: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    🚀 AUTO-COMPARISON FEATURE
    Automatically scrape and compare prices across multiple e-commerce sites.
    
    Args:
        product_name: Product to search for (e.g., "iPhone 14")
        search_terms: Optional additional search terms (e.g., "512GB")
        
    Returns:
        Price comparison across Amazon, Flipkart with best deal recommendation
    """
    try:
        logger_api.info(f"🔍 Auto-comparing: {product_name}")
        engine = PriceComparisonEngine(db)
        comparison = engine.auto_compare_across_sites(product_name, search_terms)
        
        if comparison.get("status") != "success":
            raise HTTPException(status_code=404, detail=comparison.get("message", "No results found"))
        
        logger_api.info(f"✅ Auto-comparison complete: {product_name}")
        return comparison
    
    except HTTPException:
        raise
    except Exception as e:
        logger_api.error(f"❌ Auto-comparison error: {str(e)}")
        raise HTTPException(status_code=500, detail="Auto-comparison failed")


@router.get("/platform-comparison")
def compare_platforms(db: Session = Depends(get_db)):
    """Compare metrics across e-commerce platforms"""
    try:
        logger_api.info("Comparing platform metrics")
        engine = PriceComparisonEngine(db)
        comparison = engine.get_platform_comparison()
        
        return {
            "platforms": comparison
        }
    except Exception as e:
        logger_api.error(f"Error comparing platforms: {str(e)}")
        raise HTTPException(status_code=500, detail="Platform comparison failed")


# ═══════════════════════════════════════════════════════════════════════════════
# DEAL RECOMMENDATIONS (B2C)
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/deals/better-alternatives/{product_id}")
def find_better_deals(product_id: int, db: Session = Depends(get_db)):
    """Find cheaper alternatives on other platforms (B2C)"""
    try:
        logger_api.info(f"Finding deals for product {product_id}")
        recommender = DealRecommender(db)
        alternatives = recommender.find_better_deals(product_id)
        
        return {
            "product_id": product_id,
            "alternatives_found": len(alternatives),
            "alternatives": alternatives
        }
    except Exception as e:
        logger_api.error(f"Error finding alternatives: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to find alternatives")


@router.get("/deals/top-deals")
def get_top_deals(limit: int = 20, db: Session = Depends(get_db)):
    """Get top recommended deals for consumers (B2C)"""
    try:
        logger_api.info(f"Fetching top {limit} recommendations")
        recommender = DealRecommender(db)
        deals = recommender.get_top_deals(limit=limit)
        
        return {
            "count": len(deals),
            "deals": deals
        }
    except Exception as e:
        logger_api.error(f"Error getting deals: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get deals")


@router.get("/deals/user/{user_id}")
def get_user_deals(user_id: str, limit: int = 10, db: Session = Depends(get_db)):
    """Get personalized deals for a user (B2C)"""
    try:
        logger_api.info(f"Fetching deals for user {user_id}")
        recommender = DealRecommender(db)
        deals = recommender.get_personalized_deals(user_id, limit=limit)
        
        return {
            "user_id": user_id,
            "count": len(deals),
            "deals": deals
        }
    except Exception as e:
        logger_api.error(f"Error getting user deals: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get user deals")


@router.post("/deals/{recommendation_id}/read")
def mark_as_read(recommendation_id: int, db: Session = Depends(get_db)):
    """Mark a deal recommendation as read"""
    try:
        recommender = DealRecommender(db)
        success = recommender.mark_deal_as_read(recommendation_id)
        
        if not success:
            raise HTTPException(status_code=404, detail="Deal not found")
        
        return {"status": "marked as read"}
    except HTTPException:
        raise
    except Exception as e:
        logger_api.error(f"Error marking deal: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update recommendation")


@router.get("/deals/statistics")
def get_deal_statistics(db: Session = Depends(get_db)):
    """Get deal recommendation statistics"""
    try:
        recommender = DealRecommender(db)
        stats = recommender.get_deal_statistics()
        
        return stats
    except Exception as e:
        logger_api.error(f"Error getting statistics: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get statistics")


@router.post("/deals/generate")
def generate_deal_recommendations(db: Session = Depends(get_db)):
    """Generate deal recommendations for all products (B2C)"""
    try:
        logger_api.info("Generating deal recommendations")
        recommender = DealRecommender(db)
        stats = recommender.generate_bulk_recommendations()
        
        return {
            "status": "completed",
            "statistics": stats
        }
    except Exception as e:
        logger_api.error(f"Error generating recommendations: {str(e)}")
        raise HTTPException(status_code=500, detail="Recommendation generation failed")


# ═══════════════════════════════════════════════════════════════════════════════
# PRICING STRATEGY (B2B)
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/pricing-strategy/{product_id}")
def get_pricing_strategy(product_id: int, db: Session = Depends(get_db)):
    """Get AI-recommended pricing strategy for a product (B2B)"""
    try:
        logger_api.info(f"Getting strategy for product {product_id}")
        engine = PricingStrategyEngine(db)
        strategy = engine.generate_strategy(product_id)
        
        if not strategy:
            raise HTTPException(status_code=404, detail="Could not generate strategy")
        
        return {
            "product_id": product_id,
            "strategy": {
                "type": strategy.strategy_type,
                "current_price": strategy.recommended_price,  
                "recommended_price": strategy.recommended_price,
                "market_trend": strategy.market_trend,
                "demand_level": strategy.demand_level,
                "expected_roi": strategy.potential_roi,
                "confidence": strategy.confidence,
                "rationale": strategy.rationale,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger_api.error(f"Error getting strategy: {str(e)}")
        raise HTTPException(status_code=500, detail="Strategy generation failed")


@router.get("/pricing-strategies")
def get_all_strategies(db: Session = Depends(get_db)):
    """Get all pricing strategies (B2B)"""
    try:
        logger_api.info("Fetching all strategies")
        engine = PricingStrategyEngine(db)
        strategies = engine.get_all_strategies()
        
        return {
            "count": len(strategies),
            "strategies": strategies
        }
    except Exception as e:
        logger_api.error(f"Error getting strategies: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get strategies")


@router.post("/pricing-strategies/generate")
def generate_all_strategies(limit: Optional[int] = None, db: Session = Depends(get_db)):
    """Generate pricing strategies for all products (B2B)"""
    try:
        logger_api.info(f"Generating strategies for all products")
        engine = PricingStrategyEngine(db)
        stats = engine.generate_bulk_strategies(limit=limit)
        
        return {
            "status": "completed",
            "statistics": stats
        }
    except Exception as e:
        logger_api.error(f"Error generating strategies: {str(e)}")
        raise HTTPException(status_code=500, detail="Strategy generation failed")


# ═══════════════════════════════════════════════════════════════════════════════
# DEMAND & TREND ANALYSIS
# ═══════════════════════════════════════════════════════════════════════════════

@router.get("/price-history/{product_id}")
def get_price_history(product_id: int, days: int = 30, db: Session = Depends(get_db)):
    """Get price history for a product"""
    try:
        engine = PriceComparisonEngine(db)
        history = engine.get_price_trends_for_product(product_id, days=days)
        
        return {
            "product_id": product_id,
            "days": days,
            "history_points": len(history),
            "history": history
        }
    except Exception as e:
        logger_api.error(f"Error getting price history: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get price history")
