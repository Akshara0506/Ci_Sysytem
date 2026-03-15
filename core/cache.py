"""
💾 Intelligent Caching System with LRU eviction and TTL
"""
import threading
import time
from typing import Any, Dict, Optional
from collections import OrderedDict
from core.logging_config import logger_cache


class CacheManager:
    """Thread-safe cache with LRU eviction and TTL support."""
    
    def __init__(self, max_size: int = 1000, default_ttl: int = 3600):
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.cache: OrderedDict = OrderedDict()
        self.expiry: Dict[str, float] = {}
        self.lock = threading.RLock()
        self.hits = 0
        self.misses = 0
        
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Store a value with optional TTL (seconds)."""
        with self.lock:
            ttl = ttl or self.default_ttl
            expiry_time = time.time() + ttl
            
            # Remove if exists to update position
            if key in self.cache:
                del self.cache[key]
            
            # Evict oldest items if at capacity
            while len(self.cache) >= self.max_size:
                evicted_key = self.cache.popitem(last=False)[0]
                self.expiry.pop(evicted_key, None)
                logger_cache.debug(f"Evicted cache key: {evicted_key}")
            
            self.cache[key] = value
            self.expiry[key] = expiry_time
            logger_cache.debug(f"Cached key: {key} (TTL: {ttl}s)")
    
    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value if it exists and hasn't expired."""
        with self.lock:
            if key not in self.cache:
                self.misses += 1
                return None
            
            # Check expiry
            if key in self.expiry and time.time() > self.expiry[key]:
                del self.cache[key]
                del self.expiry[key]
                self.misses += 1
                logger_cache.debug(f"Cache expired: {key}")
                return None
            
            # Move to end (LRU)
            self.cache.move_to_end(key)
            self.hits += 1
            return self.cache[key]
    
    def clear(self):
        """Clear all cache entries."""
        with self.lock:
            size_before = len(self.cache)
            self.cache.clear()
            self.expiry.clear()
            logger_cache.info(f"Cleared {size_before} cache entries")
    
    def invalidate(self, pattern: str):
        """Invalidate all keys matching a pattern (prefix match)."""
        with self.lock:
            keys_to_delete = [k for k in self.cache if k.startswith(pattern)]
            for key in keys_to_delete:
                del self.cache[key]
                self.expiry.pop(key, None)
            logger_cache.debug(f"Invalidated {len(keys_to_delete)} cache entries with pattern: {pattern}")
    
    def stats(self) -> Dict:
        """Return cache statistics."""
        total = self.hits + self.misses
        hit_rate = self.hits / total * 100 if total > 0 else 0
        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_pct": round(hit_rate, 2),
            "total_requests": total,
        }


# Global cache instances
dashboard_cache = CacheManager(max_size=500, default_ttl=1800)  # 30 min TTL
intelligence_cache = CacheManager(max_size=500, default_ttl=3600)  # 1 hour TTL
prediction_cache = CacheManager(max_size=500, default_ttl=3600)  # 1 hour TTL
