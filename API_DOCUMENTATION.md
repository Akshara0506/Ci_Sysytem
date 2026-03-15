# 🧠 Competitive Intelligence System - API Documentation

## Overview

The Competitive Intelligence System is a powerful AI-driven platform for tracking competitors, analyzing customer sentiment, detecting market opportunities, and generating strategic recommendations.

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- SQLite3 (or PostgreSQL for production)
- Chrome/ChromeDriver (for Selenium scraping)

### Installation

```bash
# 1. Clone and setup
cd ci_system
python -m venv .venv
.venv\Scripts\Activate  # Windows
source .venv/bin/activate  # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Initialize database
python core/database.py

# 4. Start API server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# 5. Access
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
```

---

## 📋 API Endpoints

### Core Product Management

#### **GET /api/products/**
Get all tracked products
```json
Response:
[
  {
    "id": 1,
    "platform": "Amazon",
    "title": "Product Name",
    "price": 99.99,
    "rating": 4.5,
    "review_count": 123
  }
]
```

#### **POST /api/scrape/**
Trigger scraping for a new product
```
Query Parameters:
- url (string, required): Product URL

Response:
{
  "status": "queued",
  "message": "Scraping and analysis job started",
  "url": "https://amazon.com/..."
}
```

#### **POST /api/ingest/**
Manually ingest product and review data
```json
Request Body:
{
  "product": {
    "platform": "Amazon",
    "url": "https://...",
    "title": "Product",
    "price": 99.99,
    "rating": 4.5,
    "review_count": 50
  },
  "reviews": [
    {
      "text": "Great product!",
      "rating": 5,
      "date": "2024-01-15"
    }
  ]
}
```

---

### Dashboard & Analytics

#### **GET /api/dashboard/{product_id}**
Get comprehensive product dashboard with metrics, trends, and sentiment
```
Response includes:
- Product basic info
- Sentiment distribution (positive/negative/neutral counts)
- Top complaints detected
- Price history trend
- Sentiment trend over time
- Rating trend
- Recent insights, alerts, recommendations
```

#### **GET /api/trends/{product_id}**
Get price, sentiment, and rating trends
```json
Response:
{
  "price_history": [
    {"captured_at": "2024-01-01", "price": 99.99},
    ...
  ],
  "sentiment_trend": [
    {"date": "2024-01-01", "avg_sentiment": 0.5, "review_count": 10},
    ...
  ],
  "rating_trend": [
    {"date": "2024-01-01", "avg_rating": 4.5},
    ...
  ]
}
```

#### **GET /api/compare/{product_a_id}/{product_b_id}**
Compare two products side-by-side
```json
Response:
{
  "product_a": {...},
  "product_b": {...},
  "sentiment_a": {"POSITIVE": 80, "NEGATIVE": 10, "NEUTRAL": 10},
  "sentiment_b": {"POSITIVE": 60, "NEGATIVE": 30, "NEUTRAL": 10},
  "complaints_a": {"battery": 5, "shipping": 3},
  "complaints_b": {"quality": 8, "shipping": 4},
  "reviews_count_a": 100,
  "reviews_count_b": 120
}
```

---

### AI Intelligence & Insights

#### **GET /api/intelligence/{product_id}**
Get full AI competition intelligence report
```json
Response includes:
- Feature-level sentiment breakdown
- Competitor weaknesses detected
- Feature gap analysis
- Customer voice intelligence
- Market opportunities
- Strategic recommendations
- Overall opportunity score (0-100)
```

#### **GET /api/feature-sentiment/{product_id}**
Get feature-level sentiment analysis
```json
Response:
{
  "product_id": 1,
  "features": {
    "Battery & Charging": {
      "positive": 45,
      "negative": 5,
      "neutral": 10,
      "score": 0.8,
      "sentiment_pct": 90,
      "quotes": ["Amazing battery life!", ...]
    },
    ...
  }
}
```

#### **GET /api/personas/{product_id}**
Extract customer personas from reviews
```json
Response:
{
  "product_id": 1,
  "personas": {
    "Budget Shopper": 25,
    "Quality Seeker": 18,
    "Tech Enthusiast": 12
  },
  "total_reviews": 100
}
```

---

### Predictive Analytics

#### **GET /api/predict/{product_id}**
Get trend predictions for rating, sentiment, and price
```json
Response:
{
  "rating": {
    "current_weighted_avg": 4.5,
    "trend": "IMPROVING",
    "confidence": "HIGH",
    "forecast": [
      {"week_offset": 1, "predicted_rating": 4.55},
      ...
    ]
  },
  "sentiment": {
    "current_weighted_avg": 0.65,
    "trend": "STABLE",
    "forecast": [...]
  },
  "price": {
    "current_price": 99.99,
    "trend": "DECREASING",
    "forecast": [...]
  }
}
```

---

### Alerts & Recommendations

#### **GET /api/alerts/{product_id}**
Get all alerts for a product
```json
Response:
[
  {
    "id": 1,
    "alert_type": "PRICE_DROP",
    "severity": "HIGH",
    "message": "Price dropped 15%",
    "created_at": "2024-01-15T10:30:00Z"
  }
]
```

#### **GET /api/recommendations/{product_id}**
Get strategic recommendations
```json
Response:
[
  {
    "id": 1,
    "recommendation_text": "Improve battery messaging",
    "rationale": "Top complaint signal: battery",
    "created_at": "2024-01-15T10:30:00Z"
  }
]
```

---

### AI Orchestration

#### **POST /api/agent/run**
Run AI orchestrator on all products
```json
Response:
{
  "message": "Agent run completed",
  "results": {
    "1": {
      "insights_created": 3,
      "recommendations_created": 2,
      "alerts_created": 1
    },
    ...
  }
}
```

#### **POST /api/reasoning/evaluate**
Run strategic reasoning engine
```json
Response:
{
  "evaluated_count": 5,
  "results": [
    {
      "product_id": 1,
      "product_title": "Product Name",
      "opportunity_score": 75,
      "top_weakness": "COMPLAINT_SPIKE",
      "top_opportunity": "Price Positioning",
      "best_strategy": "Improve Quality Messaging"
    },
    ...
  ]
}
```

#### **GET /api/reasoning/priorities**
Get prioritized strategic actions
```
Query Parameters:
- max_results (integer, default: 10)

Response:
{
  "total_actions": 25,
  "top_actions": [
    {
      "type": "ALERT",
      "priority": "HIGH",
      "product_id": 1,
      "action": "Price dropped 20%"
    },
    ...
  ]
}
```

---

### Notifications

#### **GET /api/notifications/**
Get all notifications
```json
Response:
[
  {
    "id": 1,
    "type": "INSIGHT",
    "severity": "INFO",
    "title": "New Insight",
    "message": "Competitor sentiment declined",
    "is_read": false,
    "created_at": "2024-01-15T10:30:00Z"
  }
]
```

#### **POST /api/notifications/{notif_id}/dismiss**
Mark notification as read

#### **POST /api/notifications/dismiss-all**
Mark all notifications as read

#### **GET /api/notifications/stream**
Stream real-time notifications via Server-Sent Events
```
Connect to endpoint and receive real-time updates:
event: notification
data: {"id": 1, "type": "ALERT", ...}
```

---

### Monitoring

#### **POST /api/monitor/start**
Start background monitoring of products
```json
Request:
{
  "interval_minutes": 30
}

Response:
{
  "status": "monitoring_started",
  "interval_minutes": 30
}
```

#### **POST /api/monitor/stop**
Stop background monitoring

---

## 🔑 Key Concepts

### Sentiment Analysis
- **POSITIVE** (score > 0.05): Favorable customer feedback
- **NEGATIVE** (score < -0.05): Unfavorable customer feedback
- **NEUTRAL** (-0.05 ≤ score ≤ 0.05): Neutral or mixed sentiment

### Alert Severity
- **HIGH**: Immediate action needed (e.g., competitor price drop >10%)
- **MEDIUM**: Monitor closely (e.g., complaint spike)
- **LOW**: Informational

### Opportunity Score
- 0-25: Low opportunity
- 26-50: Moderate opportunity
- 51-75: High opportunity
- 76-100: Critical opportunity (highest priority)

---

## 🧠 AI Features

### 1. Sentiment Analysis
Uses VADER (Valence Aware Dictionary and sEntiment Reasoner) for fast, accurate sentiment scoring

### 2. Complaint Extraction
Heuristic-based complaint detection + KeyBERT for nuanced issue identification

### 3. Feature-Level Analysis
Maps reviews to 12+ product features (battery, durability, build quality, etc.)

### 4. Trend Prediction
Linear regression + weighted moving averages for 30-day forecasts

### 5. Market Intelligence
- Weakness detection from complaint patterns
- Feature gap analysis
- Customer emotional drivers
- Strategic opportunity scoring

### 6. Autonomous Reasoning
Rule-based agent that:
- Detects price drops and complaint spikes
- Generates insights and recommendations
- Prioritizes actions by impact

---

## 🔐 Error Handling

All endpoints return appropriate HTTP status codes:

- **200 OK**: Success
- **400 Bad Request**: Invalid input
- **404 Not Found**: Resource not found
- **500 Internal Server Error**: Server error

Error responses include detail:
```json
{
  "detail": "Product not found"
}
```

---

## 📊 Performance Tips

1. **Cache Results**: Most endpoints cache their results for 30-60 minutes
2. **Batch Operations**: Use `/api/agent/run` instead of individual analysis
3. **Pagination**: For large result sets, use pagination parameters
4. **Background Tasks**: Long operations run asynchronously

---

## 🚀 Advanced Usage

### Custom Intelligence Reports

```python
# Example: Get deep intelligence for a product
import requests

product_id = 1
response = requests.get(f"http://localhost:8000/api/intelligence/{product_id}")
intel = response.json()

print(f"Opportunity Score: {intel['overall_opportunity_score']}/100")
print(f"Top Weakness: {intel['weaknesses'][0]['signal']}")
print(f"Best Strategy: {intel['strategies'][0]['recommendation']}")
```

### Monitoring Workflow

```python
# 1. Add product
requests.post("http://localhost:8000/api/scrape/?url=...")

# 2. Wait for scrape to complete (check notifications)
requests.get("http://localhost:8000/api/notifications/")

# 3. Get intelligence
requests.get(f"http://localhost:8000/api/intelligence/{product_id}")

# 4. Run reasoning
requests.post("http://localhost:8000/api/reasoning/evaluate")

# 5. Get priorities
requests.get("http://localhost:8000/api/reasoning/priorities")
```

---

## 📝 Support & Questions

For issues or questions, please refer to:
- Technical Documentation: See README.md
- API Tests: See test_mock.py
- Mock Data: See ai_engine/mock_data.py

---

**Version**: 3.0.0  
**Last Updated**: 2024-01-15  
**Status**: Production Ready ✅
