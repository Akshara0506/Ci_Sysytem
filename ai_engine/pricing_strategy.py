"""
📊 B2B Pricing Strategy Engine
AI-powered pricing recommendations for sellers
"""
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
from sqlalchemy import func
from core.database import (
    Product, PriceHistory, Review, PricingStrategy, PriceComparison,
    ProductMatch, ProductCatalog, DemandPattern
)
from core.logging_config import logger_ai
from sqlalchemy.orm import Session
import statistics


class PricingStrategyEngine:
    """B2B intelligent pricing recommendation system"""
    
    STRATEGY_TYPES = {
        "COMPETITIVE": {
            "description": "Match competitor pricing to maintain market share",
            "price_adjustment": -0.02,  # 2% below market average
            "use_when": "High competition, price-sensitive market",
        },
        "PREMIUM": {
            "description": "Position as premium option with better quality/service",
            "price_adjustment": 0.10,  # 10% above market
            "use_when": "Strong reviews, unique features, high demand",
        },
        "VALUE": {
            "description": "Undercut competitors but maintain margins",
            "price_adjustment": -0.05,  # 5% below market
            "use_when": "Established brand, moderate demand",
        },
        "PENETRATION": {
            "description": "Aggressive pricing to gain market share",
            "price_adjustment": -0.15,  # 15% below market
            "use_when": "New product, low demand, need to build volume",
        },
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def generate_strategy(self, product_id: int) -> Optional[PricingStrategy]:
        """Generate optimal pricing strategy for a product"""
        logger_ai.info(f"Generating pricing strategy for product {product_id}")
        
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None
        
        # Get competitor prices
        match = self.db.query(ProductMatch).filter(
            ProductMatch.product_id == product_id
        ).first()
        
        if not match:
            return None
        
        comparison = self.db.query(PriceComparison).filter(
            PriceComparison.catalog_id == match.catalog_id
        ).first()
        
        # Get demand metrics
        sentiment = self._get_sentiment_score(product_id)
        demand = self._calculate_demand_score(product_id)
        trend = self._get_market_trend(match.catalog_id)
        
        # Determine strategy
        strategy_type = self._determine_strategy_type(
            sentiment=sentiment,
            demand=demand,
            trend=trend,
            comparison=comparison,
        )
        
        # Calculate recommended price
        if comparison:
            market_avg = comparison.average_price
            adjustment = self.STRATEGY_TYPES[strategy_type]["price_adjustment"]
            recommended_price = market_avg * (1 + adjustment)
        else:
            recommended_price = product.price
        
        # Calculate potential ROI
        roi = self._calculate_roi_impact(
            product_id,
            product.price,
            recommended_price,
            demand,
        )
        
        # Check if strategy already exists
        strategy = self.db.query(PricingStrategy).filter(PricingStrategy.product_id == product_id).first()
        if strategy:
            strategy.strategy_type = strategy_type
            strategy.recommended_price = round(recommended_price, 2)
            strategy.competitor_avg_price = comparison.average_price if comparison else product.price
            strategy.market_trend = trend
            strategy.demand_level = demand
            strategy.rationale = self._generate_rationale(
                strategy_type, sentiment, demand, trend, comparison
            )
            strategy.potential_roi = roi
            strategy.confidence = 0.85
        else:
            strategy = PricingStrategy(
                product_id=product_id,
                strategy_type=strategy_type,
                recommended_price=round(recommended_price, 2),
                competitor_avg_price=comparison.average_price if comparison else product.price,
                market_trend=trend,
                demand_level=demand,
                rationale=self._generate_rationale(
                    strategy_type, sentiment, demand, trend, comparison
                ),
                potential_roi=roi,
                confidence=0.85,  # Confidence score
            )
            self.db.add(strategy)
            
        self.db.commit()
        
        logger_ai.info(f"Strategy generated: {strategy_type}, ROI: {roi:.1f}%")
        return strategy
    
    def _determine_strategy_type(self, sentiment: float, demand: str,
                                  trend: str, comparison) -> str:
        """Determine best strategy based on market conditions"""
        
        # High sentiment + rising demand = PREMIUM
        if sentiment > 0.6 and demand in ["HIGH", "MEDIUM"]:
            return "PREMIUM"
        
        # Low sentiment + rising demand = PENETRATION
        if sentiment < 0.3 and demand == "HIGH":
            return "PENETRATION"
        
        # Stable/declining demand = COMPETITIVE
        if trend in ["STABLE", "DECLINING"]:
            return "COMPETITIVE"
        
        # Default: VALUE
        return "VALUE"
    
    def _get_sentiment_score(self, product_id: int) -> float:
        """Get average sentiment for product"""
        sentiments = self.db.query(Review.sentiment_score).filter(
            Review.product_id == product_id,
            Review.sentiment_score.isnot(None),
        ).all()
        
        if sentiments:
            scores = [s[0] for s in sentiments]
            return statistics.mean(scores)
        return 0.0
    
    def _calculate_demand_score(self, product_id: int) -> str:
        """Calculate demand level based on review velocity and ratings"""
        
        # Review velocity (reviews per week)
        two_weeks_ago = datetime.now(timezone.utc) - timedelta(days=14)
        recent_reviews = self.db.query(Review).filter(
            Review.product_id == product_id,
            Review.date_posted >= two_weeks_ago,
        ).count()
        
        reviews_per_week = recent_reviews / 2.0
        
        # Average rating
        avg_rating = self.db.query(
            func.avg(Review.rating)
        ).filter(Review.product_id == product_id).scalar() or 3.0
        
        product = self.db.query(Product).filter(Product.id == product_id).first()
        rating_factor = product.rating / 5.0 if product.rating else 0.6
        
        # Combine factors
        demand_score = (reviews_per_week * rating_factor) + (avg_rating / 10.0)
        
        if demand_score > 5:
            return "HIGH"
        elif demand_score > 2:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _get_market_trend(self, catalog_id: int) -> str:
        """Determine if market trend is rising, stable, or declining"""
        
        # Get recent price trend
        days_30 = datetime.now(timezone.utc) - timedelta(days=30)
        
        prices = self.db.query(
            PriceHistory.captured_at,
            func.avg(PriceHistory.price)
        ).filter(
            PriceHistory.product_id in self.db.query(Product.id).filter(
                Product.id in self.db.query(ProductMatch.product_id).filter(
                    ProductMatch.catalog_id == catalog_id
                )
            ),
            PriceHistory.captured_at >= days_30,
        ).group_by(PriceHistory.captured_at).order_by(
            PriceHistory.captured_at
        ).all()
        
        if len(prices) < 2:
            return "STABLE"
        
        # Simple trend: compare first and last avg prices
        first_price = prices[0][1] if prices[0][1] else 0
        last_price = prices[-1][1] if prices[-1][1] else 0
        
        if first_price == 0 or last_price == 0:
            return "STABLE"
        
        change_pct = (last_price - first_price) / first_price
        
        if change_pct > 0.03:  # 3% increase
            return "RISING"
        elif change_pct < -0.03:  # 3% decrease
            return "DECLINING"
        else:
            return "STABLE"
    
    def _calculate_roi_impact(self, product_id: int, current_price: float,
                               recommended_price: float, demand: str) -> float:
        """Estimate ROI impact of price change"""
        
        price_change_pct = ((recommended_price - current_price) / current_price * 100) if current_price else 0
        
        # Demand elasticity (assume 0.8 - typical for e-commerce)
        elasticity = 0.8
        
        # Expected volume change
        volume_change_pct = -elasticity * price_change_pct
        
        # Demand multiplier
        demand_multiplier = {"HIGH": 1.2, "MEDIUM": 1.0, "LOW": 0.8}[demand]
        
        # Estimate ROI
        # ROI = (new_margin * new_volume - old_margin * old_volume) / (old_margin * old_volume)
        # Simplified: ROI from volume change + margin change
        roi = (volume_change_pct * 0.3) + (price_change_pct * 0.7) * demand_multiplier
        
        return round(roi, 1)
    
    def _generate_rationale(self, strategy: str, sentiment: float, demand: str,
                           trend: str, comparison) -> str:
        """Generate explanation for pricing strategy"""
        
        parts = []
        
        if strategy == "PREMIUM" and sentiment > 0.6:
            parts.append("Strong customer sentiment supports premium positioning")
        
        if demand == "HIGH":
            parts.append(f"High demand ({trend} trend) allows room for premium pricing")
        elif demand == "LOW":
            parts.append("Low demand requires competitive pricing to drive volume")
        
        if comparison and comparison.vendor_count > 3:
            parts.append(f"Market has {comparison.vendor_count} strong competitors - price competitively")
        
        if trend == "RISING":
            parts.append("Market prices rising - good opportunity to increase prices")
        elif trend == "DECLINING":
            parts.append("Market prices declining - match Competition to retain customers")
        
        return " ".join(parts) if parts else "Market conditions stable - maintain current strategy"
    
    def get_all_strategies(self) -> List[Dict]:
        """Get all pricing strategies"""
        strategies = self.db.query(PricingStrategy).order_by(
            PricingStrategy.potential_roi.desc()
        ).all()
        
        result = []
        for strat in strategies:
            product = self.db.query(Product).filter(Product.id == strat.product_id).first()
            
            result.append({
                "product_id": strat.product_id,
                "product_name": product.title if product else "Unknown",
                "current_price": product.price if product else 0,
                "recommended_price": strat.recommended_price,
                "price_change_pct": round(
                    ((strat.recommended_price - (product.price if product else 0)) / 
                     (product.price if product and product.price > 0 else 1)) * 100, 1
                ),
                "strategy": strat.strategy_type,
                "market_trend": strat.market_trend,
                "demand": strat.demand_level,
                "expected_roi": strat.potential_roi,
                "rationale": strat.rationale,
                "confidence": strat.confidence,
            })
        
        return result
    
    def generate_bulk_strategies(self, limit: int = None) -> Dict:
        """Generate strategies for all products"""
        logger_ai.info("Generating bulk pricing strategies")
        
        products = self.db.query(Product).all()
        if limit:
            products = products[:limit]
        
        stats = {
            "total_generated": 0,
            "strategies_by_type": {},
            "avg_roi_impact": 0,
        }
        
        generated_rois = []
        for product in products:
            try:
                strategy = self.generate_strategy(product.id)
                if strategy:
                    stats["total_generated"] += 1
                    strategy_type = strategy.strategy_type
                    stats["strategies_by_type"][strategy_type] = \
                        stats["strategies_by_type"].get(strategy_type, 0) + 1
                    generated_rois.append(strategy.potential_roi)
            except Exception as e:
                logger_ai.error(f"Error generating strategy for {product.id}: {str(e)}")
        
        if generated_rois:
            stats["avg_roi_impact"] = round(statistics.mean(generated_rois), 1)
        
        logger_ai.info(f"Bulk strategy generation complete: {stats}")
        return stats
