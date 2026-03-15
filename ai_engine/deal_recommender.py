"""
🎁 Deal Recommendation System (B2C)
AI-powered recommendations for best deals and alternatives
"""
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional
from core.database import (
    Product, PriceComparison, DealRecommendation, ProductMatch,
    ProductCatalog, Review
)
from core.logging_config import logger_ai
from sqlalchemy.orm import Session
from sqlalchemy import func


class DealRecommender:
    """B2C deal recommendation system"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def find_better_deals(self, product_id: int) -> List[Dict]:
        """
        For a given product, find cheaper alternatives on other platforms
        """
        logger_ai.info(f"Finding better deals for product {product_id}")
        
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return []
        
        # Find catalog match
        match = self.db.query(ProductMatch).filter(
            ProductMatch.product_id == product_id
        ).first()
        
        if not match:
            return []
        
        # Get all other platform versions
        other_versions = self.db.query(ProductMatch, Product).join(
            Product, ProductMatch.product_id == Product.id
        ).filter(
            ProductMatch.catalog_id == match.catalog_id,
            ProductMatch.product_id != product_id,
        ).all()
        
        recommendations = []
        for other_match, other_product in other_versions:
            savings_amount = product.price - other_product.price
            if savings_amount > 0:  # Only if cheaper
                savings_pct = (savings_amount / product.price) * 100
                
                recommendations.append({
                    "product_id": other_product.id,
                    "platform": other_product.platform,
                    "title": other_product.title,
                    "price": other_product.price,
                    "currency": other_product.currency,
                    "rating": other_product.rating,
                    "url": other_product.product_url,
                    "savings_amount": round(savings_amount, 2),
                    "savings_percentage": round(savings_pct, 1),
                    "confidence": other_match.match_confidence,
                })
        
        # Sort by savings amount
        return sorted(recommendations, key=lambda x: x["savings_amount"], reverse=True)
    
    def generate_price_drop_alert(self, product_id: int) -> Optional[DealRecommendation]:
        """Generate alert if product price has dropped"""
        logger_ai.info(f"Checking for price drops on product {product_id}")
        
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not product:
            return None
        
        # Get price from 7 days ago
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        old_price = self.db.query(
            func.max(Product.price)
        ).filter(
            Product.id == product_id,
        ).first()[0]
        
        # Simple check: compare with historical data
        from core.database import PriceHistory
        old_hist = self.db.query(PriceHistory).filter(
            PriceHistory.product_id == product_id,
            PriceHistory.captured_at >= week_ago,
        ).order_by(PriceHistory.captured_at.asc()).first()
        
        if not old_hist:
            return None
        
        price_drop = old_hist.price - product.price
        if price_drop > 0:
            drop_pct = (price_drop / old_hist.price) * 100
            
            rec = DealRecommendation(
                product_id=product_id,
                catalog_id=None,
                deal_type="PRICE_DROP",
                recommendation_text=f"Price dropped by {drop_pct:.1f}% on {product.platform}!",
                savings_amount=price_drop,
                savings_percentage=drop_pct,
                confidence=0.95,
            )
            self.db.add(rec)
            self.db.commit()
            
            logger_ai.info(f"Created price drop alert: {price_drop:.2f} ({drop_pct:.1f}%)")
            return rec
        
        return None
    
    def generate_bulk_recommendations(self, limit: int = 100) -> Dict:
        """Generate deal recommendations for all tracked products"""
        logger_ai.info(f"Generating bulk deal recommendations")
        
        stats = {
            "price_drop_alerts": 0,
            "better_deal_found": 0,
            "best_deals": 0,
            "total_generated": 0,
        }
        
        # Get top products by review count (likely high-interest items)
        top_products = self.db.query(Product).order_by(
            Product.review_count.desc()
        ).limit(limit).all()
        
        for product in top_products:
            # Price drop alerts
            if self.generate_price_drop_alert(product.id):
                stats["price_drop_alerts"] += 1
            
            # Better deals
            better_deals = self.find_better_deals(product.id)
            if better_deals:
                for deal in better_deals:
                    rec = DealRecommendation(
                        product_id=product.id,
                        deal_type="BETTER_ALTERNATIVE",
                        recommendation_text=f"Save {deal['savings_percentage']:.1f}% on {deal['platform']}",
                        savings_amount=deal["savings_amount"],
                        savings_percentage=deal["savings_percentage"],
                        alternative_platform=deal["platform"],
                        alternative_url=deal["url"],
                        confidence=deal["confidence"],
                    )
                    self.db.add(rec)
                    stats["better_deal_found"] += 1
        
        self.db.commit()
        stats["total_generated"] = stats["price_drop_alerts"] + stats["better_deal_found"]
        
        logger_ai.info(f"Bulk recommendation complete: {stats}")
        return stats
    
    def get_top_deals(self, limit: int = 20) -> List[Dict]:
        """Get top recommended deals for user"""
        deals = self.db.query(DealRecommendation).filter(
            DealRecommendation.is_read == False
        ).order_by(
            DealRecommendation.savings_amount.desc()
        ).limit(limit).all()
        
        result = []
        for deal in deals:
            product = self.db.query(Product).filter(
                Product.id == deal.product_id
            ).first()
            
            result.append({
                "recommendation_id": deal.id,
                "product_id": deal.product_id,
                "product_name": product.title if product else "Unknown",
                "deal_type": deal.deal_type,
                "current_platform": product.platform if product else "Unknown",
                "message": deal.recommendation_text,
                "savings": deal.savings_amount,
                "savings_percentage": deal.savings_percentage,
                "alternative_platform": deal.alternative_platform,
                "alternative_url": deal.alternative_url,
                "created_at": deal.created_at.isoformat(),
            })
        
        return result
    
    def get_personalized_deals(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Get personalized deals based on user's search history (if tracked)"""
        # This could be enhanced with user preference tracking
        deals = self.db.query(DealRecommendation).filter(
            DealRecommendation.user_id == user_id,
            DealRecommendation.is_read == False,
        ).order_by(
            DealRecommendation.created_at.desc()
        ).limit(limit).all()
        
        result = []
        for deal in deals:
            product = self.db.query(Product).filter(
                Product.id == deal.product_id
            ).first()
            
            result.append({
                "recommendation_id": deal.id,
                "deal_type": deal.deal_type,
                "product_name": product.title if product else "Unknown",
                "message": deal.recommendation_text,
                "savings": deal.savings_amount,
                "savings_percentage": deal.savings_percentage,
                "alternative_url": deal.alternative_url,
            })
        
        return result
    
    def mark_deal_as_read(self, recommendation_id: int) -> bool:
        """Mark a deal recommendation as read"""
        rec = self.db.query(DealRecommendation).filter(
            DealRecommendation.id == recommendation_id
        ).first()
        
        if rec:
            rec.is_read = True
            self.db.commit()
            return True
        return False
    
    def get_deal_statistics(self) -> Dict:
        """Get statistics about deals"""
        total_deals = self.db.query(DealRecommendation).count()
        unread_deals = self.db.query(DealRecommendation).filter(
            DealRecommendation.is_read == False
        ).count()
        
        avg_savings = self.db.query(
            func.avg(DealRecommendation.savings_amount)
        ).scalar() or 0
        
        deal_types = self.db.query(
            DealRecommendation.deal_type,
            func.count(DealRecommendation.id)
        ).group_by(DealRecommendation.deal_type).all()
        
        return {
            "total_available_deals": total_deals,
            "unread_deals": unread_deals,
            "average_savings_per_deal": round(avg_savings, 2),
            "deal_breakdown": {deal_type: count for deal_type, count in deal_types},
        }
