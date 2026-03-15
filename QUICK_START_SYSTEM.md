# 🚀 QUICK START - Competitive Intelligence System

## System is RUNNING ✓

**API Server**: http://127.0.0.1:8000  
**Status**: All systems operational (21/21 tests passing)

---

## 30-Second Quick Start

### 1️⃣ Access the API Documentation
Open in browser:
```
http://127.0.0.1:8000/docs
```
This shows all available endpoints with interactive testing.

### 2️⃣ Ingest Your First Product
Use the `/api/ingest/` endpoint with this example:

```json
{
  "url": "https://amazon.com/dp/B08EXAMPLE",
  "platform": "Amazon",
  "title": "Product Name",
  "price": 99.99,
  "currency": "USD",
  "rating": 4.5,
  "review_count": 150,
  "reviews": []
}
```

### 3️⃣ View Dashboard
```
GET /api/dashboard/1
```
Returns: Full market analysis dashboard with AI insights

### 4️⃣ Get Competitor Analysis
```
POST /api/analyze-competitor/
{
  "product_id": 1
}
```
Analyzes cross-platform competitors automatically

---

## Key Endpoints

### Data Ingestion
| Endpoint | Purpose |
|----------|---------|
| `POST /api/ingest/` | Ingest product data |
| `POST /api/scrape/?url=...` | Scrape product URLs |

### Analysis & Insights
| Endpoint | Purpose |
|----------|---------|
| `GET /api/dashboard/{id}` | Full dashboard analysis |
| `GET /api/intelligence/{id}` | Market intelligence |
| `GET /api/trends/{id}` | Price & sentiment trends |
| `GET /api/predict/{id}` | Predictive analysis |

### Comparison & Strategy
| Endpoint | Purpose |
|----------|---------|
| `GET /api/compare/{a}/{b}` | Compare two products |
| `POST /api/analyze-competitor/` | Cross-platform analysis |
| `GET /api/reasoning/priorities` | Strategic priorities |

### Data Retrieval
| Endpoint | Purpose |
|----------|---------|
| `GET /api/products/` | List all products |
| `GET /api/alerts/{id}` | Get alerts |
| `GET /api/recommendations/{id}` | Get recommendations |
| `GET /api/notifications/` | Get notifications |

---

## Python Example

```python
import requests

base_url = 'http://127.0.0.1:8000'

# 1. Ingest a product
product_data = {
    'url': 'https://amazon.com/dp/B123456',
    'platform': 'Amazon',
    'title': 'Wireless Headphones Pro',
    'price': 149.99,
    'currency': 'USD',
    'rating': 4.7,
    'review_count': 523,
    'reviews': []
}

resp = requests.post(f'{base_url}/api/ingest/', json=product_data)
print(f"Ingested: {resp.json()}")

# 2. Get dashboard analysis
resp = requests.get(f'{base_url}/api/dashboard/1')
dashboard = resp.json()
print(f"Sentiment: {dashboard['sentiment_distribution']}")
print(f"Top complaints: {dashboard['top_complaints']}")

# 3. Get trending insights
resp = requests.get(f'{base_url}/api/intelligence/1')
intelligence = resp.json()
print(f"Insights: {intelligence}")

# 4. Analyze competitors
resp = requests.post(f'{base_url}/api/analyze-competitor/', 
                     json={'product_id': 1})
print(f"Rival analysis: {resp.json()}")
```

---

## What the System Does

### 🔍 Product Intelligence
- Scrapes product data from Amazon, Flipkart
- Extracts and analyzes customer reviews
- Performs sentiment analysis on reviews
- Identifies common complaints and issues
- Tracks price changes over time

### 💡 AI-Powered Insights
- Detects market opportunities
- Identifies pricing anomalies
- Predicts trend movements
- Generates strategic recommendations
- Compares with competitors automatically

### 📊 Real-Time Analytics
- Live price monitoring
- Sentiment trend tracking
- Alert generation
- Strategic reasoning engine
- Automated strategy generation

---

## Common Use Cases

### Use Case 1: Monitor Competitor Pricing
```bash
# Ingest competitor products
curl -X POST http://127.0.0.1:8000/api/ingest/ \
  -H "Content-Type: application/json" \
  -d '{"url":"...", "platform":"Amazon", ...}'

# Get price trends
curl http://127.0.0.1:8000/api/trends/1
```

### Use Case 2: Find Market Gaps
```bash
# Analyze product
curl http://127.0.0.1:8000/api/intelligence/1

# Get strategic recommendations
curl http://127.0.0.1:8000/api/reasoning/priorities
```

### Use Case 3: Optimal Pricing Strategy
```bash
# Get pricing recommendations
curl http://127.0.0.1:8000/api/reasoning/priorities?max_results=5
```

---

## Testing the System

A comprehensive test suite is included:

```bash
# Run API tests
python test_api.py

# Run system verification
python verify_system.py
```

Both scripts show real-time results and detailed status.

---

## System Architecture

```
Browser Extension ──┐
    Chrome/Firefox  │
                    ↓
         ┌──────────────────┐
         │   FastAPI (8000) │
         │   Main.py        │
         └────────┬─────────┘
                  │
        ┌─────────┴─────────┬──────────┐
        ↓                   ↓          ↓
    ┌─────────┐      ┌──────────┐  ┌──────────┐
    │ Scraper │      │ NLP      │  │AI Engine │
    │ Module  │      │ Processor│  │ Reasoning│
    └────┬────┘      └──────┬───┘  └────┬─────┘
         │                  │           │
         └──────────┬───────┴───────────┘
                    ↓
            ┌──────────────────┐
            │ SQLite Database  │
            │ (ci_database.db) │
            └──────────────────┘
```

---

## Troubleshooting

### Server not responding?
```bash
# Check if port 8000 is in use
netstat -ano | findstr :8000

# Kill existing process
taskkill /F /PID <pid>

# Restart
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### Database errors?
```bash
# Delete old database (system will recreate)
del ci_database.db

# Restart server
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

---

## Documentation

- **Full Report**: `SYSTEM_COMPLETION_REPORT.md`
- **API Docs**: http://127.0.0.1:8000/docs
- **Interactive API**: http://127.0.0.1:8000/redoc

---

## Next Steps

✓ System is fully operational  
✓ All endpoints tested and working  
✓ Database schema verified  
✓ AI engines responding  

Ready to:
- Start analyzing competitor products
- Generate market insights
- Track pricing strategies
- Identify opportunities

**Start using the system now!** 🚀

Generated: 2026-03-15
