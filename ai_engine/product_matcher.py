"""
🔍 Product Matching & Deduplication Engine
Identifies the same product across multiple platforms using multiple strategies
"""
import hashlib
import re
from typing import List, Dict, Tuple
from difflib import SequenceMatcher
from core.database import Product, ProductCatalog, ProductMatch
from core.logging_config import logger_ai
from sqlalchemy.orm import Session


class ProductMatcher:
    """
    Multi-strategy product matching:
    1. ASIN matching (Amazon-specific identifiers)
    2. Hash matching (normalized title fuzzy match)
    3. Levenshtein distance (similarity scoring)
    4. Brand + model matching
    """
    
    def __init__(self, db: Session):
        self.db = db
        self.min_match_threshold = 0.75  # 75% similarity required
    
    @staticmethod
    def normalize_product_title(title: str) -> str:
        """Normalize product title for matching"""
        # Remove special characters, extra spaces
        title = title.lower().strip()
        title = re.sub(r'[^\w\s]', ' ', title)
        title = re.sub(r'\s+', ' ', title)
        
        # Remove common retail noise
        noise_words = [
            'new', 'sealed', 'boxed', 'factory', 'original',
            'bestseller', 'limited', 'edition', 'version', 'model',
            'for', 'in', 'on', 'by', 'with'
        ]
        words = title.split()
        words = [w for w in words if w not in noise_words and len(w) > 2]
        
        return ' '.join(words)
    
    @staticmethod
    def generate_product_hash(title: str) -> str:
        """Generate hash of normalized title"""
        normalized = ProductMatcher.normalize_product_title(title)
        return hashlib.sha256(normalized.encode()).hexdigest()[:16]
    
    @staticmethod
    def extract_asin(product_url: str) -> str:
        """Extract Amazon ASIN from URL"""
        match = re.search(r'/dp/([A-Z0-9]{10})', product_url)
        return match.group(1) if match else None
    
    @staticmethod
    def extract_ean(title: str) -> str:
        """Try to extract EAN/UPC from title"""
        ean_match = re.search(r'\b(\d{12,14})\b', title)
        return ean_match.group(1) if ean_match else None
    
    @staticmethod
    def similarity_score(str1: str, str2: str) -> float:
        """Calculate similarity between two strings (0.0-1.0)"""
        return SequenceMatcher(None, str1, str2).ratio()
    
    def match_product(self, product: Product) -> Tuple[bool, float, int]:
        """
        Try to match a product to existing catalog.
        Returns: (matched: bool, confidence: float, catalog_id: int)
        """
        logger_ai.info(f"Matching product: {product.title[:50]}")
        
        # Strategy 1: ASIN matching (highest confidence)
        if product.platform.lower() == "amazon":
            asin = self.extract_asin(product.product_url)
            if asin:
                existing = self.db.query(ProductCatalog).filter(
                    ProductCatalog.asin == asin
                ).first()
                if existing:
                    logger_ai.info(f"✓ ASIN match found: {existing.id}")
                    return True, 1.0, existing.id
        
        # Strategy 2: Hash-based matching (exact normalized title)
        product_hash = self.generate_product_hash(product.title)
        existing = self.db.query(ProductCatalog).filter(
            ProductCatalog.generic_hash == product_hash
        ).first()
        if existing:
            logger_ai.info(f"✓ Hash match found: {existing.id}")
            return True, 0.95, existing.id
        
        # Strategy 3: Fuzzy title matching
        normalized_title = self.normalize_product_title(product.title)
        candidates = self.db.query(ProductCatalog).all()
        
        best_match = None
        best_score = 0.0
        
        for candidate in candidates:
            candidate_normalized = self.normalize_product_title(candidate.canonical_name)
            score = self.similarity_score(normalized_title, candidate_normalized)
            
            if score > best_score and score > self.min_match_threshold:
                best_score = score
                best_match = candidate
        
        if best_match:
            logger_ai.info(f"✓ Fuzzy match found: {best_match.id} (score: {best_score:.2f})")
            return True, best_score, best_match.id
        
        # No match found - create new catalog entry
        logger_ai.info(f"⚠ No match found, creating new catalog entry")
        new_catalog = ProductCatalog(
            canonical_name=product.title,
            brand=self._extract_brand(product.title),
            category=None,
            asin=self.extract_asin(product.product_url) if product.platform.lower() == "amazon" else None,
            ean=self.extract_ean(product.title),
            generic_hash=product_hash,
        )
        self.db.add(new_catalog)
        self.db.commit()
        self.db.refresh(new_catalog)
        
        return False, 0.0, new_catalog.id
    
    @staticmethod
    def _extract_brand(title: str) -> str:
        """Try to extract brand from title"""
        # Common brands
        brands = [
            'Apple', 'Samsung', 'Sony', 'LG', 'Xiaomi', 'OnePlus', 'Google',
            'Amazon', 'Microsoft', 'HP', 'Dell', 'Lenovo', 'ASUS', 'Nokia',
            'Motorola', 'Canon', 'Nikon', 'GoPro', 'Fitbit', 'Philips',
            'Dyson', 'Shark', 'Bose', 'JBL', 'Sennheiser', 'Beats'
        ]
        for brand in brands:
            if brand.lower() in title.lower():
                return brand
        return None
    
    def link_product_to_catalog(self, product: Product, catalog_id: int, 
                               matched: bool, confidence: float):
        """Create ProductMatch entry linking platform product to catalog"""
        match_method = "ASIN" if matched and confidence == 1.0 else \
                      "HASH" if matched and confidence == 0.95 else \
                      "TITLE" if matched else "NEW"
        
        product_match = ProductMatch(
            product_id=product.id,
            catalog_id=catalog_id,
            match_confidence=confidence,
            match_method=match_method,
        )
        self.db.add(product_match)
        self.db.commit()
        logger_ai.info(f"Linked product {product.id} to catalog {catalog_id} ({match_method}: {confidence:.2f})")


class BulkProductMatcher:
    """Batch match multiple products efficiently"""
    
    def __init__(self, db: Session):
        self.db = db
        self.matcher = ProductMatcher(db)
    
    def match_all_products(self) -> Dict:
        """Match all unmatched products"""
        # Get products not yet matched
        unmatched_products = self.db.query(Product).outerjoin(
            ProductMatch, Product.id == ProductMatch.product_id
        ).filter(ProductMatch.id.is_(None)).all()
        
        logger_ai.info(f"Matching {len(unmatched_products)} unmatched products")
        
        stats = {
            "total_processed": 0,
            "new_matches": 0,
            "existing_matches": 0,
            "errors": 0,
        }
        
        for product in unmatched_products:
            try:
                matched, confidence, catalog_id = self.matcher.match_product(product)
                self.matcher.link_product_to_catalog(product, catalog_id, matched, confidence)
                
                stats["total_processed"] += 1
                if matched:
                    stats["existing_matches"] += 1
                else:
                    stats["new_matches"] += 1
                    
            except Exception as e:
                logger_ai.error(f"Error matching product {product.id}: {str(e)}")
                stats["errors"] += 1
        
        logger_ai.info(f"Bulk match complete: {stats}")
        return stats
    
    def get_product_duplicates(self, catalog_id: int) -> List[Dict]:
        """Get all platform representations of a catalog product"""
        matches = self.db.query(ProductMatch, Product).join(
            Product, ProductMatch.product_id == Product.id
        ).filter(ProductMatch.catalog_id == catalog_id).all()
        
        result = []
        for match, product in matches:
            result.append({
                "product_id": product.id,
                "platform": product.platform,
                "title": product.title,
                "price": product.price,
                "currency": product.currency,
                "rating": product.rating,
                "url": product.product_url,
                "match_confidence": match.match_confidence,
                "match_method": match.match_method,
            })
        
        return result
