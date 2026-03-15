# 🚀 AUTO-COMPARISON FEATURE

## Overview
The **Auto-Comparison Feature** automatically scrapes and compares prices across multiple e-commerce platforms (Amazon, Flipkart) for any product. This provides consumers with instant price comparison and the best deal recommendation.

---

## ✨ Key Features

### 1. **Multi-Site Scraping**
- 📦 Automatically searches Amazon and Flipkart
- 🔍 Returns top 5 products for each platform
- ⚡ Rate-limited requests to avoid blocking

### 2. **Comprehensive Price Analysis**
- 💰 Tracks cheapest, most expensive, and average prices
- 📊 Calculates price range and savings potential
- 🏆 Identifies platform with best deal

### 3. **Smart Recommendation**
- ⭐ Recommends best platform to buy from
- 💵 Shows exact savings amount and percentage
- 🔗 Provides direct product links

### 4. **Detailed Breakdown**
- 🏪 Platform-level statistics
- 📈 Per-platform min/max/avg prices
- 📋 Complete product listings with ratings

---

## 🔧 Implementation

### Files Modified/Created

#### 1. **ai_engine/price_comparison.py**
Added `auto_compare_across_sites()` method:
```python
def auto_compare_across_sites(
    self, 
    product_name: str, 
    search_terms: Optional[str] = None
) -> Dict:
    """Automatically scrapes and compares prices across multiple sites"""
```

#### 2. **scraper/amazon.py**
Added `search()` method for Amazon product search:
```python
def search(self, product_name: str) -> list:
    """Search Amazon for products and return top results"""
```

#### 3. **scraper/flipkart.py**
Added `search()` method for Flipkart product search:
```python
def search(self, product_name: str) -> list:
    """Search Flipkart for products and return top results"""
```

#### 4. **api/b2b_b2c_endpoints.py**
Added REST API endpoint:
```python
@router.get("/auto-compare")
def auto_compare_across_sites(
    product_name: str,
    search_terms: Optional[str] = None,
    db: Session = Depends(get_db)
)
```

#### 5. **test_auto_comparison.py**
Created test script with example usage patterns

---

## 📡 API Usage

### REST Endpoint

**Endpoint:** `GET /api/auto-compare`

**Parameters:**
- `product_name` (required): Product to search for
- `search_terms` (optional): Additional search terms to refine results

**Example:**
```bash
# Search for iPhone 14
GET /api/auto-compare?product_name=iPhone%2014

# Search with refinement
GET /api/auto-compare?product_name=iPhone&search_terms=14%20256GB
```

**Response Format:**
```json
{
  "status": "success",
  "product_name": "iPhone 14",
  "search_query": "iPhone 14",
  "timestamp": "2026-03-15T10:30:00+00:00",
  "platforms_searched": ["Amazon", "Flipkart"],
  "total_products_found": 10,
  
  "price_analysis": {
    "cheapest_price": 79999,
    "most_expensive": 89999,
    "average_price": 84999,
    "price_range": 10000,
    "currency": "INR"
  },
  
  "platform_breakdown": {
    "Amazon": {
      "product_count": 5,
      "min_price": 79999,
      "max_price": 88999,
      "avg_price": 84499
    },
    "Flipkart": {
      "product_count": 5,
      "min_price": 81999,
      "max_price": 89999,
      "avg_price": 85999
    }
  },
  
  "best_deals": [
    {
      "platform": "Amazon",
      "price": 79999,
      "title": "iPhone 14 256GB",
      "rating": 4.5,
      "url": "https://www.amazon.in/..."
    },
    {
      "platform": "Flipkart",
      "price": 81999,
      "title": "Apple iPhone 14 256GB",
      "rating": 4.3,
      "url": "https://www.flipkart.com/..."
    }
  ],
  
  "recommendation": {
    "best_platform": "Amazon",
    "best_price": 79999,
    "best_url": "https://www.amazon.in/...",
    "savings_vs_most_expensive": 10000,
    "savings_percentage": 11.1
  },
  
  "detailed_results": {
    "Amazon": [...],
    "Flipkart": [...]
  }
}
```

---

## 🐍 Python Usage

### Using PriceComparisonEngine Directly

```python
from ai_engine.price_comparison import PriceComparisonEngine
from core.database import get_db

# Initialize
db = next(get_db())
engine = PriceComparisonEngine(db)

# Auto-compare
result = engine.auto_compare_across_sites(
    product_name="iPhone 14",
    search_terms="256GB"
)

# Access results
print(f"Best Deal: {result['recommendation']['best_platform']}")
print(f"Best Price: ₹{result['recommendation']['best_price']}")
print(f"Savings: {result['recommendation']['savings_percentage']}%")
```

---

## 🧪 Testing

### Run Test Script
```bash
python test_auto_comparison.py
```

**Example Output:**
```
======================================================================
🚀 TESTING AUTO-COMPARISON FEATURE
======================================================================

======================================================================
🔍 Searching for: iPhone 14
======================================================================

✅ COMPARISON SUCCESSFUL
📊 Product: iPhone 14
🌐 Platforms: Amazon, Flipkart
📦 Total Products Found: 10

💰 PRICE ANALYSIS:
  • Cheapest: ₹79999
  • Most Expensive: ₹89999
  • Average: ₹84999
  • Range: ₹10000

🏪 PLATFORM BREAKDOWN:
  Amazon:
    - Products: 5
    - Min: ₹79999 | Max: ₹88999 | Avg: ₹84499
  Flipkart:
    - Products: 5
    - Min: ₹81999 | Max: ₹89999 | Avg: ₹85999

🏆 BEST DEALS:
  1. Amazon: ₹79999 (Rating: 4.5)
     iPhone 14 256GB...
  2. Flipkart: ₹81999 (Rating: 4.3)
     Apple iPhone 14 256GB...

⭐ RECOMMENDATION:
  • Best Platform: Amazon
  • Best Price: ₹79999
  • You Save: ₹10000 (11.1%)
  • Link: https://www.amazon.in/...

======================================================================
✅ AUTO-COMPARISON TEST COMPLETE
======================================================================
```

---

## 🔐 Error Handling

The feature handles various error scenarios:

```json
{
  "status": "no_results",
  "message": "No products found across sites",
  "product_name": "XYZ Product"
}
```

**Common Errors:**
- `no_results`: No products found on any platform
- `error`: Scraping failed (network issues, blocking, etc.)
- HTTP 500: Internal server error

---

## 📈 Performance

- **Response Time**: ~3-5 seconds per comparison (depending on network)
- **Concurrency**: Supports parallel requests with rate limiting
- **Accuracy**: Depends on website structure; CSS selectors may need updates

---

## 🛡️ Best Practices

### 1. **Rate Limiting**
- Built-in delays between requests
- Respects robots.txt guidelines
- Rotating user agents

### 2. **Error Recovery**
- Automatic retries on failure
- Graceful degradation if one site fails
- Detailed error logging

### 3. **Data Validation**
- Filters out invalid prices (₹0)
- Validates product URLs
- Checks rating accuracy

---

## 🚀 Future Enhancements

1. **More Platforms**: Add Myntra, Ajio, Big Basket, etc.
2. **Real-Time Updates**: Cache products for 1 hour
3. **Price Alerts**: Notify users when prices drop
4. **Historical Tracking**: Store price history for trends
5. **Alternative Products**: Recommend similar products with better prices
6. **Mobile App Integration**: Push notifications for deals

---

## 📝 Notes

- Scraping respects rate limits and website policies
- CSS selectors may need updates if websites change layout
- Works best with primary keywords (avoid very specific queries)
- Results are sorted by price (lowest first)

---

## 🔗 Related Features

- Price Comparison Engine: `compare_by_catalog()`
- Best Deals: `get_best_deals()`
- Price Drops Detection: `detect_price_drops()`
- Deal Recommendations: `DealRecommender`

---

**Created:** March 15, 2026  
**Status:** ✅ Active  
**Version:** 1.0
