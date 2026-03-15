"""
⚡ Quick Health Check & Statistics Endpoint
Provides comprehensive system status and statistics
"""
from fastapi import HTTPException, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from core.database import SessionLocal, Product, Review, Insight, Alert, Recommendation, Notification
from core.cache import dashboard_cache, intelligence_cache, prediction_cache


def register_health_endpoints(app):
    """Register health check and stats endpoints"""
    
    @app.get("/api/health")
    def health_check():
        """Full health check with DB counts — consumed by the frontend sidebar."""
        db = SessionLocal()
        try:
            product_count = db.query(Product).count()
            review_count = db.query(Review).count()
            insight_count = db.query(Insight).count()
            alert_count = db.query(Alert).count()
            notif_count = db.query(Notification).filter(Notification.is_read == False).count()

            # Import monitor state from main module (lazy to avoid circular import)
            monitor_running = False
            try:
                from api.main import _monitor_thread
                monitor_running = _monitor_thread is not None and _monitor_thread.is_alive()
            except Exception:
                pass

            return {
                "status": "healthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "version": "3.0.0",
                "products_tracked": product_count,
                "reviews_analyzed": review_count,
                "insights_generated": insight_count,
                "alerts_active": alert_count,
                "unread_notifications": notif_count,
                "monitor_active": monitor_running,
            }
        finally:
            db.close()
    
    @app.get("/api/stats")
    def get_system_stats():
        """Get comprehensive system statistics"""
        db = SessionLocal()
        try:
            # Basic counts
            product_count = db.query(Product).count()
            review_count = db.query(Review).count()
            insight_count = db.query(Insight).count()
            alert_count = db.query(Alert).count()
            recommendation_count = db.query(Recommendation).count()
            
            # Cache stats
            dashboard_stats = dashboard_cache.stats()
            intelligence_stats = intelligence_cache.stats()
            prediction_stats = prediction_cache.stats()
            
            return {
                "status": "ok",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "data": {
                    "products_tracked": product_count,
                    "total_reviews_analyzed": review_count,
                    "insights_generated": insight_count,
                    "alerts_created": alert_count,
                    "recommendations_made": recommendation_count,
                },
                "cache": {
                    "dashboard": dashboard_stats,
                    "intelligence": intelligence_stats,
                    "predictions": prediction_stats,
                    "total_cached_items": (
                        dashboard_stats["size"] +
                        intelligence_stats["size"] +
                        prediction_stats["size"]
                    ),
                },
                "average_cache_hit_rate": round(
                    (dashboard_stats["hit_rate_pct"] +
                     intelligence_stats["hit_rate_pct"] +
                     prediction_stats["hit_rate_pct"]) / 3,
                    2
                ),
            }
        finally:
            db.close()
