# 🚀 Quick Start - B2B/B2C Price Intelligence Features

## 5-Minute Setup

### 1. Start the API
```bash
cd c:\Users\HP\Downloads\ci_system
uvicorn api.main:app --reload
```

### 2. Open Swagger Docs
```
http://localhost:8000/docs
```

---

## 🎯 Quick Examples

### For B2C Users - Find Best Deals

**Get Top 10 Deals:**
```bash
curl "http://localhost:8000/api/best-deals?limit=10"
```

**Response:**
```json
{
  "count": 8,
  "deals": [
    {
      "product_title": "Premium Wireless Headphones",
      "best_price": 75.99,
      "average_price": 84.50,
      "savings": 8.51,
      "savings_percentage": 10.08,
      "platform": "Flipkart",
      "deal_score": 87.5
    }
  ]
}
```

**Get Better Alternative for a Product:**
```bash
curl "http://localhost:8000/api/deals/better-alternatives/123"
```

**Response:**
```json
{
  "product_id": 123,
  "alternatives_found": 2,
  "alternatives": [
    {
      "alternative_platform": "Flipkart",
      "alternative_price": 75.99,
      "current_price": 99.99,
      "savings": 24.00,
      "alternative_url": "https://flipkart.com/..."
    }
  ]
}
```

**Find All Price Drops (10%+):**
```bash
curl "http://localhost:8000/api/price-drops?threshold_pct=0.10"
```

---

### For B2B Sellers - Optimize Pricing

**Get AI Strategy for Product:**
```bash
curl "http://localhost:8000/api/pricing-strategy/123"
```

**Response:**
```json
{
  "product_id": 123,
  "strategy": {
    "type": "COMPETITIVE",
    "current_price": 99.99,
    "recommended_price": 97.99,
    "market_trend": "STABLE",
    "demand_level": "HIGH",
    "expected_roi": 12.5,
    "confidence": 0.85,
    "rationale": "Market is competitive with high demand. Slight price reduction maintains market share."
  }
}
```

**Generate Strategies for All Products:**
```bash
curl -X POST "http://localhost:8000/api/pricing-strategies/generate"
```

**Get Top Strategies by ROI:**
```bash
curl "http://localhost:8000/api/pricing-strategies"
```

---

### Product Matching - Find Duplicates Across Platforms

**Match All Products (Deduplication):**
```bash
curl -X POST "http://localhost:8000/api/products/match"
```

**Response:**
```json
{
  "status": "completed",
  "statistics": {
    "total_processed": 250,
    "matches_found": 180,
    "new_catalog_entries": 70
  },
  "message": "Matched 250 products"
}
```

**Get All Versions of a Product:**
```bash
curl "http://localhost:8000/api/products/123/duplicates"
```

---

### Price Comparison - Cross-Platform Analysis

**Compare Prices for a Product:**
```bash
curl "http://localhost:8000/api/compare-prices/45"
```

**Response:**
```json
{
  "status": "success",
  "comparison": {
    "catalog_id": 45,
    "cheapest_price": 75.99,
    "cheapest_platform": "Flipkart",
    "average_price": 84.50,
    "platforms": [
      {
        "platform": "Amazon",
        "price": 89.99,
        "vendor_rating": 4.7
      },
      {
        "platform": "Flipkart",
        "price": 75.99,
        "vendor_rating": 4.5
      }
    ]
  }
}
```

**Compare All Platforms:**
```bash
curl "http://localhost:8000/api/platform-comparison"
```

---

## 📊 API Endpoint Summary

| Group | Endpoint | Method | Purpose |
|-------|----------|--------|---------|
| **Matching** | `/products/match` | POST | Bulk deduplication |
| | `/products/{id}/duplicates` | GET | Find duplicates |
| **Comparison** | `/compare-prices/{id}` | GET | Cross-platform analysis |
| | `/best-deals` | GET | Find best deals |
| | `/price-drops` | GET | Detect price cuts |
| | `/platform-comparison` | GET | Compare platforms |
| **B2C Deals** | `/deals/better-alternatives/{id}` | GET | Better options |
| | `/deals/top-deals` | GET | Top deals |
| | `/deals/user/{user_id}` | GET | Personal deals |
| | `/deals/{id}/read` | POST | Mark as read |
| | `/deals/statistics` | GET | Deal stats |
| | `/deals/generate` | POST | Generate all |
| **B2B Strategy** | `/pricing-strategy/{id}` | GET | Get strategy |
| | `/pricing-strategies` | GET | List all |
| | `/pricing-strategies/generate` | POST | Generate all |
| **Trends** | `/price-history/{id}` | GET | 30-day history |

---

## 🎓 API Response Examples

### Best Deals Response
```json
{
  "count": 15,
  "deals": [
    {
      "catalog_id": 45,
      "product_title": "Premium Wireless Headphones",
      "best_price": 75.99,
      "average_price": 84.50,
      "savings": 8.51,
      "savings_percentage": 10.08,
      "platform": "Flipkart",
      "deal_score": 87.5
    }
  ]
}
```

### Pricing Strategy Response
```json
{
  "product_id": 123,
  "strategy": {
    "type": "COMPETITIVE",
    "current_price": 99.99,
    "recommended_price": 97.99,
    "market_trend": "STABLE",
    "demand_level": "HIGH",
    "expected_roi": 12.5,
    "confidence": 0.85,
    "rationale": "Market competitive with high demand. Slight reduction maintains share."
  }
}
```

### Price Comparison Response
```json
{
  "status": "success",
  "comparison": {
    "catalog_id": 45,
    "cheapest_price": 75.99,
    "cheapest_platform": "Flipkart",
    "average_price": 84.50,
    "max_price": 99.99,
    "price_range": 24.00,
    "vendor_count": 3,
    "savings_potential": 23.50
  }
}
```

---

## ⚙️ Query Parameters

### Pagination/Limits
```bash
GET /api/best-deals?limit=20              # Default: 20
GET /api/deals/top-deals?limit=10         # Default: 10
GET /api/pricing-strategies?limit=50      # Default: 50
```

### Filters
```bash
GET /api/price-drops?threshold_pct=0.10   # Default: 0.10 (10%)
GET /api/price-history/{id}?days=30       # Default: 30
GET /api/deals/user/{user_id}?limit=10   # User-specific
```

---

## 🔧 Common Use Cases

### Scenario 1: Consumer Shopping
1. Call `/api/compare-prices/{catalog_id}` → Get all prices
2. Call `/api/deals/better-alternatives/{product_id}` → Find cheaper
3. Redirect user to cheapest platform

### Scenario 2: B2B Pricing Optimization
1. Call `/api/pricing-strategy/{product_id}` → Get recommendation
2. Show strategy type + recommended price + ROI
3. Seller applies new price
4. System tracks ROI impact

### Scenario 3: Deal Aggregation
1. Call `/api/deals/generate` (nightly)
2. System generates all recommendations into DB
3. Mobile app fetches `/api/deals/top-deals`
4. Users see top 20 recommendations

### Scenario 4: Platform Comparison
1. Call `/api/platform-comparison` → Get metrics
2. Show average prices per platform
3. Show vendor count per platform
4. Guide users to cheapest platform

---

## 📈 Parameters & Configuration

### Deal Scoring
```
deal_score = (savings_percentage × 0.6) + (vendor_factor × 40)
Max: 100
Example: 15% savings on 4.5★ vendor = (15×0.6) + (4.5×8) = 45 score
```

### Matching Confidence
```
ASIN Match: 1.0 (100%)
Hash Match: 0.95 (95%)
Fuzzy Match: 0.75 (75%)
New Entry: Pass-through (create new catalog entry)
```

### B2B Strategy ROI
```
ROI = (volume_change% × 0.3) + (price_change% × 0.7) × demand_multiplier
Demand elasticity: 0.8
Example: -2% price might increase volume 2.4%, net ROI = +0.5%
```

---

## 🐛 Troubleshooting

### Endpoint Not Found
```
Error: 404 Not Found
Solution: Check endpoint path and method (POST vs GET)
```

### Database Error
```
Error: 500 Internal Server Error
Solution: Ensure database tables exist (run: python core/database.py)
```

### No Results
```
Issue: Empty response array
Solution: Ensure products exist in database first
```

---

## 📚 Full Documentation

- **Complete Reference**: [B2B_B2C_API.md](B2B_B2C_API.md)
- **Implementation Report**: [PHASE2_SUMMARY.md](PHASE2_SUMMARY.md)
- **README**: [README.md](README.md)
- **Interactive Docs**: `/docs` (Swagger)
- **Alternative Docs**: `/redoc` (ReDoc)

---

## ✅ Success Checklist

- [ ] API server started
- [ ] `/docs` page loading
- [ ] Can call `/api/best-deals`
- [ ] Can call `/api/pricing-strategy/1`
- [ ] Can call `/api/compare-prices/1`
- [ ] Got JSON responses back
- [ ] Familiar with 3-4 endpoints
- [ ] Read B2B_B2C_API.md

---

## 🎯 Next Steps

1. **Try the endpoints** - Use Swagger UI at `/docs`
2. **Read the guide** - [B2B_B2C_API.md](B2B_B2C_API.md)
3. **Integrate B2C** - Use deal endpoints in your app
4. **Integrate B2B** - Use pricing strategy in seller dashboard
5. **Monitor performance** - Check `/api/health`

---

**System Status**: ✅ All 16 endpoints live and functional
**Version**: 3.1.0
**Last Updated**: January 2024
