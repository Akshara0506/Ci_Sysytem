"""
🧹 Database Maintenance & Cleanup Utilities
Handles cache invalidation, old notification cleanup, and data archival
"""

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from core.database import Notification, get_db_direct
from core.logging_config import logger_db
from core.config import settings


class DatabaseMaintenance:
    """Handles database maintenance operations"""
    
    @staticmethod
    def cleanup_old_notifications(db: Session = None, days: int = None) -> int:
        """
        Delete old notifications that have expired.
        
        Args:
            db: Database session
            days: How many days to retain (default from settings)
            
        Returns:
            Number of notifications deleted
        """
        if db is None:
            db = get_db_direct()
        
        days = days or settings.NOTIFICATION_RETENTION_DAYS
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
        
        try:
            deleted = db.query(Notification)\
                .filter(Notification.created_at < cutoff_date)\
                .delete()
            
            db.commit()
            
            if deleted > 0:
                logger_db.info(f"✅ Cleaned up {deleted} old notifications (older than {days} days)")
            
            return deleted
        except Exception as e:
            db.rollback()
            logger_db.error(f"❌ Error cleaning up notifications: {e}")
            return 0
        finally:
            if db:
                db.close()
    
    @staticmethod
    def cleanup_expired_notifications(db: Session = None) -> int:
        """
        Delete notifications that have explicit expiry times set.
        
        Args:
            db: Database session
            
        Returns:
            Number of notifications deleted
        """
        if db is None:
            db = get_db_direct()
        
        try:
            now = datetime.now(timezone.utc)
            deleted = db.query(Notification)\
                .filter(
                    Notification.expires_at.isnot(None),
                    Notification.expires_at < now
                )\
                .delete()
            
            db.commit()
            
            if deleted > 0:
                logger_db.info(f"✅ Cleaned up {deleted} expired notifications")
            
            return deleted
        except Exception as e:
            db.rollback()
            logger_db.error(f"❌ Error cleaning up expired notifications: {e}")
            return 0
        finally:
            if db:
                db.close()
    
    @staticmethod
    def mark_old_notifications_read(db: Session = None, days: int = 7) -> int:
        """
        Automatically mark very old unread notifications as read.
        
        Args:
            db: Database session
            days: Age threshold in days
            
        Returns:
            Number of notifications updated
        """
        if db is None:
            db = get_db_direct()
        
        try:
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)
            updated = db.query(Notification)\
                .filter(
                    Notification.is_read == False,
                    Notification.created_at < cutoff_date
                )\
                .update({"is_read": True})
            
            db.commit()
            
            if updated > 0:
                logger_db.info(f"✅ Marked {updated} old unread notifications as read")
            
            return updated
        except Exception as e:
            db.rollback()
            logger_db.error(f"❌ Error marking old notifications: {e}")
            return 0
        finally:
            if db:
                db.close()
    
    @staticmethod
    def get_database_stats(db: Session = None) -> dict:
        """
        Get comprehensive database statistics.
        
        Args:
            db: Database session
            
        Returns:
            Dictionary with database stats
        """
        if db is None:
            db = get_db_direct()
        
        try:
            from core.database import (
                Product, Review, Insight, Alert, Recommendation,
                Notification, PriceHistory, Alert
            )
            
            stats = {
                "products": db.query(Product).count(),
                "reviews": db.query(Review).count(),
                "insights": db.query(Insight).count(),
                "alerts": db.query(Alert).count(),
                "recommendations": db.query(Recommendation).count(),
                "notifications": db.query(Notification).count(),
                "price_history_records": db.query(PriceHistory).count(),
                "unread_notifications": db.query(Notification).filter(Notification.is_read == False).count(),
            }
            
            logger_db.debug(f"Database stats: {stats}")
            return stats
        except Exception as e:
            logger_db.error(f"❌ Error getting database stats: {e}")
            return {}
        finally:
            if db:
                db.close()


class CacheInvalidationManager:
    """Manages cache invalidation strategies"""
    
    @staticmethod
    def invalidate_product_cache(cache_manager, product_id: int):
        """Invalidate cache for a specific product"""
        try:
            from core.cache import dashboard_cache, intelligence_cache, prediction_cache
            
            prefix = f"product_{product_id}"
            dashboard_cache.invalidate(prefix)
            intelligence_cache.invalidate(prefix)
            prediction_cache.invalidate(prefix)
            
            logger_db.debug(f"Invalidated cache for product {product_id}")
        except Exception as e:
            logger_db.warning(f"Error invalidating product cache: {e}")
    
    @staticmethod
    def invalidate_all_caches():
        """Clear all caches"""
        try:
            from core.cache import dashboard_cache, intelligence_cache, prediction_cache
            
            dashboard_cache.clear()
            intelligence_cache.clear()
            prediction_cache.clear()
            
            logger_db.info("✅ Cleared all caches")
        except Exception as e:
            logger_db.warning(f"Error clearing caches: {e}")
    
    @staticmethod
    def get_cache_stats() -> dict:
        """Get cache statistics"""
        try:
            from core.cache import dashboard_cache, intelligence_cache, prediction_cache
            
            return {
                "dashboard": dashboard_cache.stats(),
                "intelligence": intelligence_cache.stats(),
                "prediction": prediction_cache.stats(),
            }
        except Exception as e:
            logger_db.warning(f"Error getting cache stats: {e}")
            return {}


# Scheduled maintenance task that should be called periodically
async def run_maintenance_tasks():
    """
    Run all database maintenance tasks.
    This should be called on a schedule (e.g., once per day).
    """
    logger_db.info("🧹 Running database maintenance tasks...")
    
    try:
        # Clean up old notifications
        if settings.NOTIFICATION_CLEANUP_ENABLED:
            DatabaseMaintenance.cleanup_old_notifications(
                days=settings.NOTIFICATION_RETENTION_DAYS
            )
            DatabaseMaintenance.cleanup_expired_notifications()
            DatabaseMaintenance.mark_old_notifications_read(days=7)
        
        # Get and log stats
        stats = DatabaseMaintenance.get_database_stats()
        logger_db.info(f"📊 Database stats after cleanup: {stats}")
        
        logger_db.info("✅ Maintenance tasks completed")
    except Exception as e:
        logger_db.error(f"❌ Error running maintenance tasks: {e}")
