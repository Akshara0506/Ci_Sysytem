"""
💰 Price Comparison & Intelligence Engine
Analyzes prices across platforms and identifies best deals
"""
from datetime import datetime, timezone
from typing import List, Dict, Optional
from sqlalchemy import func
from core.database import (
    Product, PriceHistory, PriceComparison, ProductMatch, ProductCatalog
)
from core.logging_config import logger_ai
from sqlalchemy.orm import Session
import statistics
import time
from scraper.amazon import AmazonScraper
from scraper.flipkart import FlipkartScraper


class PriceComparisonEngine:
    """Analyzes and compares prices across platforms"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def compare_by_catalog(self, catalog_id: int) -> Optional[Dict]:
        """
        Get price comparison for a product across all platforms
        Returns: {cheapest, average, range, products_by_platform}
        """
        logger_ai.info(f"Comparing prices for catalog product {catalog_id}")
        
        # Get all platform products for this catalog
        matches = self.db.query(ProductMatch, Product).join(
            Product, ProductMatch.product_id == Product.id
        ).filter(ProductMatch.catalog_id == catalog_id).all()
        
        if not matches:
            return None
        
        platform_prices = {}
        for match, product in matches:
            if product.platform not in platform_prices:
                platform_prices[product.platform] = []
            
            platform_prices[product.platform].append({
                "product_id": product.id,
                "price": product.price,
                "currency": product.currency,
                "rating": product.rating,
                "url": product.product_url,
                "title": product.title,
                "match_confidence": match.match_confidence,
            })
        
        # Find cheapest
        all_prices = []
        cheapest_product = None
        cheapest_price = float('inf')
        
        for platform, products in platform_prices.items():
            for prod in products:
                all_prices.append(prod["price"])
                if prod["price"] < cheapest_price:
                    cheapest_price = prod["price"]
                    cheapest_product = prod
                    cheapest_platform = platform
        
        if not all_prices:
            return None
        
        # Calculate statistics
        avg_price = statistics.mean(all_prices)
        max_price = max(all_prices)
        min_price = min(all_prices)
        price_range = max_price - min_price
        
        # Get catalog info
        catalog = self.db.query(ProductCatalog).filter(
            ProductCatalog.id == catalog_id
        ).first()
        
        comparison = {
            "catalog_id": catalog_id,
            "product_name": catalog.canonical_name if catalog else "Unknown",
            "cheapest_product_id": cheapest_product["product_id"],
            "cheapest_platform": cheapest_platform,
            "cheapest_price": cheapest_price,
            "cheapest_url": cheapest_product["url"],
            "cheapest_rating": cheapest_product["rating"],
            "average_price": round(avg_price, 2),
            "max_price": max_price,
            "min_price": min_price,
            "price_range": round(price_range, 2),
            "savings_potential": round(max_price - min_price, 2),
            "vendor_count": len(platform_prices),
            "platforms": list(platform_prices.keys()),
            "platform_breakdown": {
                platform: {
                    "count": len(prods),
                    "avg_price": round(statistics.mean([p["price"] for p in prods]), 2),
                    "min_price": min([p["price"] for p in prods]),
                    "max_price": max([p["price"] for p in prods]),
                    "products": prods,
                }
                for platform, prods in platform_prices.items()
            },
        }
        
        # Store in database
        self._store_comparison(comparison)
        
        return comparison
    
    def _store_comparison(self, comparison: Dict):
        """Store comparison in PriceComparison table"""
        existing = self.db.query(PriceComparison).filter(
            PriceComparison.catalog_id == comparison["catalog_id"]
        ).first()
        
        if existing:
            existing.cheapest_product_id = comparison["cheapest_product_id"]
            existing.cheapest_platform = comparison["cheapest_platform"]
            existing.cheapest_price = comparison["cheapest_price"]
            existing.cheapest_url = comparison["cheapest_url"]
            existing.average_price = comparison["average_price"]
            existing.max_price = comparison["max_price"]
            existing.min_price = comparison["min_price"]
            existing.price_range = comparison["price_range"]
            existing.savings_potential = comparison["savings_potential"]
            existing.vendor_count = comparison["vendor_count"]
            existing.updated_at = datetime.now(timezone.utc)
            self.db.commit()
        else:
            pc = PriceComparison(
                catalog_id=comparison["catalog_id"],
                cheapest_product_id=comparison["cheapest_product_id"],
                cheapest_platform=comparison["cheapest_platform"],
                cheapest_price=comparison["cheapest_price"],
                cheapest_url=comparison["cheapest_url"],
                average_price=comparison["average_price"],
                max_price=comparison["max_price"],
                min_price=comparison["min_price"],
                price_range=comparison["price_range"],
                savings_potential=comparison["savings_potential"],
                vendor_count=comparison["vendor_count"],
            )
            self.db.add(pc)
            self.db.commit()
    
    def get_best_deals(self, limit: int = 20) -> List[Dict]:
        """Get products with highest savings potential"""
        comparisons = self.db.query(PriceComparison).order_by(
            PriceComparison.savings_potential.desc()
        ).limit(limit).all()
        
        result = []
        for comp in comparisons:
            catalog = self.db.query(ProductCatalog).filter(
                ProductCatalog.id == comp.catalog_id
            ).first()
            
            result.append({
                "catalog_id": comp.catalog_id,
                "product_name": catalog.canonical_name if catalog else "Unknown",
                "cheapest_price": comp.cheapest_price,
                "most_expensive": comp.max_price,
                "savings_potential": comp.savings_potential,
                "savings_percentage": round((comp.savings_potential / comp.max_price * 100), 1) if comp.max_price else 0,
                "cheapest_platform": comp.cheapest_platform,
                "vendors": comp.vendor_count,
                "deal_score": self._calculate_deal_score(comp),
            })
        
        return sorted(result, key=lambda x: x["deal_score"], reverse=True)
    
    @staticmethod
    def _calculate_deal_score(comp) -> float:
        """Calculate deal score (0-100)"""
        # Factor in: savings amount, savings percentage, vendor count
        savings_pct = (comp.savings_potential / comp.max_price * 100) if comp.max_price else 0
        vendor_factor = min(comp.vendor_count / 5.0, 1.0)  # More vendors = better market
        
        score = (savings_pct * 0.6) + (vendor_factor * 40)
        return min(score, 100.0)
    
    def get_price_trends_for_product(self, product_id: int, days: int = 30) -> List[Dict]:
        """Get price history for a specific product"""
        from datetime import timedelta
        since = datetime.now(timezone.utc) - timedelta(days=days)
        
        history = self.db.query(PriceHistory).filter(
            PriceHistory.product_id == product_id,
            PriceHistory.captured_at >= since,
        ).order_by(PriceHistory.captured_at.asc()).all()
        
        result = []
        for entry in history:
            result.append({
                "date": entry.captured_at.isoformat(),
                "price": entry.price,
                "currency": entry.currency,
            })
        
        return result
    
    def detect_price_drops(self, threshold_pct: float = 0.10) -> List[Dict]:
        """
        Detect significant price drops across all products
        threshold_pct: 0.10 = 10% drop threshold
        """
        logger_ai.info(f"Detecting price drops > {threshold_pct*100}%")
        
        # Get latest and previous price for each product
        subquery = self.db.query(
            PriceHistory.product_id,
            PriceHistory.price,
            PriceHistory.captured_at,
            func.row_number().over(
                partition_by=PriceHistory.product_id,
                order_by=PriceHistory.captured_at.desc()
            ).label('rn')
        ).subquery()
        
        latest = self.db.query(
            subquery.c.product_id,
            subquery.c.price
        ).filter(subquery.c.rn == 1).all()
        
        price_drops = []
        for product_id, latest_price in latest:
            # Get previous price
            prev = self.db.query(PriceHistory).filter(
                PriceHistory.product_id == product_id
            ).order_by(PriceHistory.captured_at.desc()).offset(1).first()
            
            if prev and prev.price > 0:
                drop_pct = (prev.price - latest_price) / prev.price
                if drop_pct >= threshold_pct:
                    product = self.db.query(Product).filter(
                        Product.id == product_id
                    ).first()
                    
                    price_drops.append({
                        "product_id": product_id,
                        "product_name": product.title if product else "Unknown",
                        "platform": product.platform if product else "Unknown",
                        "previous_price": prev.price,
                        "current_price": latest_price,
                        "drop_amount": prev.price - latest_price,
                        "drop_percentage": round(drop_pct * 100, 1),
                        "drop_severity": "HIGH" if drop_pct > 0.20 else "MEDIUM",
                    })
        
        return sorted(price_drops, key=lambda x: x["drop_percentage"], reverse=True)
    
    def auto_compare_across_sites(self, product_name: str, search_terms: Optional[str] = None) -> Dict:
        """
        🚀 AUTO-COMPARISON FEATURE
        Automatically scrapes and compares prices across multiple sites.
        
        Args:
            product_name: Product name/query to search for
            search_terms: Additional search terms to refine search
            
        Returns:
            Comparison results across all platforms with best deals
        """
        logger_ai.info(f"🔍 Auto-comparing '{product_name}' across all sites...")
        
        search_query = f"{product_name} {search_terms}" if search_terms else product_name
        site_results = {}
        
        try:
            # 1️⃣ AMAZON SCRAPING
            logger_ai.info(f"📦 Searching Amazon for: {search_query}")
            amazon_scraper = AmazonScraper(use_selenium=False)
            amazon_products = amazon_scraper.search(search_query)
            
            if amazon_products:
                site_results["Amazon"] = [
                    {
                        "title": prod.get("title", "N/A"),
                        "price": prod.get("price", 0),
                        "currency": prod.get("currency", "INR"),
                        "rating": prod.get("rating", 0),
                        "url": prod.get("url", ""),
                        "availability": prod.get("availability", "Unknown"),
                    }
                    for prod in amazon_products[:5]  # Top 5 results
                ]
                logger_ai.info(f"✅ Amazon: Found {len(site_results['Amazon'])} products")
            else:
                logger_ai.warning("⚠️ Amazon: No products found")
            
            time.sleep(1)  # Rate limiting
            
            # 2️⃣ FLIPKART SCRAPING
            logger_ai.info(f"📦 Searching Flipkart for: {search_query}")
            flipkart_scraper = FlipkartScraper(use_selenium=False)
            flipkart_products = flipkart_scraper.search(search_query)
            
            if flipkart_products:
                site_results["Flipkart"] = [
                    {
                        "title": prod.get("title", "N/A"),
                        "price": prod.get("price", 0),
                        "currency": prod.get("currency", "INR"),
                        "rating": prod.get("rating", 0),
                        "url": prod.get("url", ""),
                        "availability": prod.get("availability", "Unknown"),
                    }
                    for prod in flipkart_products[:5]  # Top 5 results
                ]
                logger_ai.info(f"✅ Flipkart: Found {len(site_results['Flipkart'])} products")
            else:
                logger_ai.warning("⚠️ Flipkart: No products found")
            
        except Exception as e:
            logger_ai.error(f"❌ Error during scraping: {str(e)}")
            return {
                "status": "error",
                "message": f"Scraping failed: {str(e)}",
                "product_name": product_name,
            }
        
        # 3️⃣ ANALYZE & COMPARE
        if not site_results:
            return {
                "status": "no_results",
                "message": "No products found across sites",
                "product_name": product_name,
            }
        
        all_prices = []
        platform_stats = {}
        best_deals = []
        
        for platform, products in site_results.items():
            prices = [p["price"] for p in products if p["price"] > 0]
            
            if prices:
                platform_stats[platform] = {
                    "product_count": len(products),
                    "min_price": round(min(prices), 2),
                    "max_price": round(max(prices), 2),
                    "avg_price": round(sum(prices) / len(prices), 2),
                }
                all_prices.extend(prices)
                
                # Track best deal from this platform
                best_product = min(products, key=lambda x: x["price"])
                best_deals.append({
                    "platform": platform,
                    "price": best_product["price"],
                    "title": best_product["title"],
                    "rating": best_product["rating"],
                    "url": best_product["url"],
                })
        
        # Calculate overall statistics
        comparison_result = {
            "status": "success",
            "product_name": product_name,
            "search_query": search_query,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "platforms_searched": list(site_results.keys()),
            "total_products_found": sum(len(v) for v in site_results.values()),
            
            # Price Statistics
            "price_analysis": {
                "cheapest_price": round(min(all_prices), 2),
                "most_expensive": round(max(all_prices), 2),
                "average_price": round(sum(all_prices) / len(all_prices), 2),
                "price_range": round(max(all_prices) - min(all_prices), 2),
                "currency": "INR",
            },
            
            # Platform breakdown
            "platform_breakdown": platform_stats,
            
            # Best deals per platform
            "best_deals": sorted(best_deals, key=lambda x: x["price"]),
            
            # Overall recommendation
            "recommendation": {
                "best_platform": best_deals[0]["platform"] if best_deals else "N/A",
                "best_price": best_deals[0]["price"] if best_deals else 0,
                "best_url": best_deals[0]["url"] if best_deals else "",
                "savings_vs_most_expensive": round(max(all_prices) - best_deals[0]["price"], 2) if best_deals else 0,
                "savings_percentage": round(
                    ((max(all_prices) - best_deals[0]["price"]) / max(all_prices) * 100), 1
                ) if best_deals and max(all_prices) > 0 else 0,
            },
            
            # Detailed site results
            "detailed_results": site_results,
        }
        
        logger_ai.info(f"✅ Comparison complete! Best deal: {comparison_result['recommendation']['best_platform']} at ₹{comparison_result['recommendation']['best_price']}")
        
        return comparison_result
    
    def get_platform_comparison(self) -> Dict:
        """Compare metrics across platforms"""
        products_by_platform = self.db.query(
            Product.platform,
            func.count(Product.id).label('product_count'),
            func.avg(Product.price).label('avg_price'),
            func.avg(Product.rating).label('avg_rating'),
        ).group_by(Product.platform).all()
        
        result = {}
        for platform, count, avg_price, avg_rating in products_by_platform:
            result[platform] = {
                "products_tracked": count,
                "average_price": round(avg_price, 2) if avg_price else 0,
                "average_rating": round(avg_rating, 1) if avg_rating else 0,
            }
        
        return result
