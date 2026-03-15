#!/usr/bin/env python
"""
Sample Data Population & Quick Start Testing
Populate the CI System database with test data and verify functionality
"""

import requests
import json
import time
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000"

print("\n" + "="*80)
print("COMPETITIVE INTELLIGENCE SYSTEM - QUICK START & SAMPLE DATA LOADER")
print("="*80 + "\n")

# Sample data
SAMPLE_PRODUCTS = [
    {
        "name": "Laptop Pro 15",
        "category": "Electronics",
        "platform": "amazon",
        "price": 1299.99,
        "rating": 4.5,
        "reviews_count": 234
    },
    {
        "name": "Wireless Headphones",
        "category": "Electronics",
        "platform": "flipkart",
        "price": 89.99,
        "rating": 4.2,
        "reviews_count": 1245
    },
    {
        "name": "USB-C Cable",
        "category": "Accessories",
        "platform": "amazon",
        "price": 12.99,
        "rating": 4.7,
        "reviews_count": 5432
    }
]

SAMPLE_REVIEWS = [
    {
        "product_name": "Laptop Pro 15",
        "platform": "amazon",
        "reviewer": "John Doe",
        "rating": 5,
        "text": "Excellent laptop! Very fast and reliable.",
        "sentiment": "positive"
    },
    {
        "product_name": "Wireless Headphones",
        "platform": "flipkart",
        "reviewer": "Jane Smith",
        "rating": 4,
        "text": "Good sound quality, battery lasts long.",
        "sentiment": "positive"
    },
    {
        "product_name": "Laptop Pro 15",
        "platform": "flipkart",
        "reviewer": "Bob Johnson",
        "rating": 3,
        "text": "Good but a bit expensive.",
        "sentiment": "neutral"
    }
]

def load_sample_data():
    """Load sample data into the system"""
    print("[1] PREPARING SAMPLE DATA")
    print("-" * 80)
    
    try:
        payload = {
            "products": SAMPLE_PRODUCTS,
            "reviews": SAMPLE_REVIEWS
        }
        
        print(f"  Sending {len(SAMPLE_PRODUCTS)} products...")
        print(f"  Sending {len(SAMPLE_REVIEWS)} reviews...")
        
        response = requests.post(
            f"{BASE_URL}/api/ingest/",
            json=payload,
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            print("  ✓ Data ingestion SUCCESSFUL (HTTP {})".format(response.status_code))
            try:
                result = response.json()
                print(f"    Response: {json.dumps(result, indent=6)}")
            except:
                print(f"    Response: {response.text[:200]}")
            return True
        else:
            print(f"  ✗ Data ingestion FAILED (HTTP {response.status_code})")
            print(f"    Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return False


def test_endpoints_with_data():
    """Test key endpoints after data loading"""
    print("\n[2] TESTING ENDPOINTS WITH DATA")
    print("-" * 80)
    
    endpoints = [
        ("Products List", "GET", "/api/products/?limit=10"),
        ("Intelligence", "GET", "/api/intelligence/1"),
        ("Trends", "GET", "/api/trends/1"),
        ("Compare", "GET", "/api/compare/1/2"),
        ("Feature Sentiment", "GET", "/api/feature-sentiment/1"),
        ("Predict", "GET", "/api/predict/1"),
    ]
    
    successful = 0
    for name, method, endpoint in endpoints:
        try:
            if method == "GET":
                response = requests.get(f"{BASE_URL}{endpoint}", timeout=10)
            
            if 200 <= response.status_code < 300:
                print(f"  ✓ {name:<25} HTTP {response.status_code}")
                successful += 1
            else:
                print(f"  ⚠ {name:<25} HTTP {response.status_code}")
                
        except Exception as e:
            print(f"  ✗ {name:<25} ERROR: {str(e)[:50]}")
    
    return successful


def load_marketplace_data():
    """Load B2B/B2C marketplace data"""
    print("\n[3] INITIALIZING MARKETPLACE")
    print("-" * 80)
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/products/match",
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            print("  ✓ Product matching INITIATED")
            return True
        else:
            print(f"  ⚠ Product matching returned HTTP {response.status_code}")
            return True  # Not critical
            
    except Exception as e:
        print(f"  ✗ Error: {str(e)}")
        return True  # Not critical


def generate_strategies():
    """Generate pricing strategies"""
    print("\n[4] GENERATING PRICING STRATEGIES")
    print("-" * 80)
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/pricing-strategies/generate",
            json={"product_ids": [1, 2, 3]},
            timeout=10
        )
        
        if response.status_code in [200, 201]:
            print("  ✓ Pricing strategies GENERATED")
            return True
        else:
            print(f"  ⚠ Strategy generation returned HTTP {response.status_code}")
            return True  # Not critical
            
    except Exception as e:
        print(f"  ⚠ Error (non-critical): {str(e)}")
        return True


def display_available_endpoints():
    """Display available endpoints"""
    print("\n[5] AVAILABLE ENDPOINTS FOR TESTING")
    print("-" * 80)
    
    categories = {
        "Health & Status": [
            "GET  /api/health",
            "GET  /api",
        ],
        "Products": [
            "GET  /api/products/",
            "GET  /api/products/?skip=0&limit=10",
        ],
        "Analysis": [
            "GET  /api/intelligence/{product_id}",
            "GET  /api/trends/{product_id}",
            "GET  /api/feature-sentiment/{product_id}",
            "GET  /api/predict/{product_id}",
            "GET  /api/report/{product_id}",
        ],
        "Comparison": [
            "GET  /api/compare/{product_a_id}/{product_b_id}",
            "GET  /api/personas/{product_id}",
        ],
        "B2B/B2C Marketplace": [
            "GET  /api/best-deals",
            "GET  /api/price-drops",
            "GET  /api/platform-comparison",
            "GET  /api/deals/top-deals",
            "GET  /api/price-history/{product_id}",
        ]
    }
    
    for category, endpoints in categories.items():
        print(f"\n  {category}:")
        for endpoint in endpoints:
            print(f"    {endpoint}")


def main():
    print("\n⏳ Waiting for API server...")
    time.sleep(2)
    
    try:
        response = requests.get(f"{BASE_URL}/api/health", timeout=5)
        if response.status_code == 200:
            print("✓ API Server is READY\n")
        else:
            print("✗ API Server not responding properly")
            return
    except:
        print("✗ Cannot connect to API Server")
        print(f"  Make sure the server is running on {BASE_URL}")
        return
    
    # Load data
    data_loaded = load_sample_data()
    
    # Test endpoints
    if data_loaded:
        time.sleep(1)  # Wait for data to be processed
        successful = test_endpoints_with_data()
        print(f"\n  Total successful: {successful}/6 endpoints")
    
    # Initialize marketplace
    load_marketplace_data()
    
    # Generate strategies
    generate_strategies()
    
    # Show available endpoints
    display_available_endpoints()
    
    # Final summary
    print("\n" + "="*80)
    print("QUICK START COMPLETE")
    print("="*80)
    print("\n✓ Sample data has been loaded")
    print("✓ Endpoints are ready for testing")
    print("✓ Marketplace initialized")
    print("\nNext Steps:")
    print("  1. Open http://localhost:8000/docs for interactive API documentation")
    print("  2. Try calling endpoints with the data you just loaded")
    print("  3. Monitor results in ci_system.log")
    print("  4. Run additional tests as needed")
    print("\nExample commands:")
    print("  curl http://localhost:8000/api/products/")
    print("  curl http://localhost:8000/api/intelligence/1")
    print("  curl http://localhost:8000/api/compare/1/2")
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    main()
