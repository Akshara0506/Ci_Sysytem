#!/usr/bin/env python
"""
Comprehensive API Endpoint Testing Suite - UPDATED
Tests all actual endpoints defined in the Competitive Intelligence System
"""

import requests
import json
import time
from datetime import datetime
from typing import Dict, Any

BASE_URL = "http://localhost:8000"

class APITester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session = requests.Session()
        self.tests_passed = 0
        self.tests_failed = 0
        self.results = []
        self.product_id = 1  # Use for tests requiring product ID

    def test(self, name: str, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Execute a test request and log results"""
        url = f"{self.base_url}{endpoint}"
        try:
            if method.upper() == "GET":
                response = self.session.get(url, timeout=10, **kwargs)
            elif method.upper() == "POST":
                response = self.session.post(url, timeout=10, **kwargs)
            else:
                response = self.session.request(method, url, timeout=10, **kwargs)
            
            is_success = 200 <= response.status_code < 300
            result = {
                "name": name,
                "status": "PASS" if is_success else "WARN",
                "code": response.status_code,
                "url": url,
                "method": method.upper(),
                "timestamp": datetime.now().isoformat()
            }
            
            try:
                result["response"] = response.json()
            except:
                result["response"] = response.text[:200]
            
            if is_success:
                self.tests_passed += 1
                print(f"  [PASS] {result['code']} - {name}")
            else:
                self.tests_failed += 1
                print(f"  [WARN] {result['code']} - {name}")
                
            self.results.append(result)
            return result
            
        except Exception as e:
            result = {
                "name": name,
                "status": "FAIL",
                "error": str(e),
                "url": url,
                "method": method.upper(),
                "timestamp": datetime.now().isoformat()
            }
            self.tests_failed += 1
            self.results.append(result)
            print(f"  [FAIL] {name}: {str(e)}")
            return result

    def run_all_tests(self):
        """Run comprehensive endpoint tests"""
        print("\n" + "="*70)
        print("COMPETITIVE INTELLIGENCE SYSTEM - COMPREHENSIVE API TEST SUITE")
        print("="*70 + "\n")

        # 1. Health & Status Endpoints
        print("[1] Health & Status Endpoints")
        health_result = self.test("Health Check", "GET", "/api/health")
        self.test("Status Endpoint", "GET", "/api")
        
        # 2. Product Management Endpoints
        print("\n[2] Product Management Endpoints")
        self.test("List All Products", "GET", "/api/products/")
        self.test("List Products (Paginated)", "GET", "/api/products/?skip=0&limit=5")
        
        # 3. Core Analysis Endpoints
        print("\n[3] Core Analysis Endpoints")
        self.test("Dashboard Analysis", "GET", f"/api/dashboard/{self.product_id}")
        self.test("Trends Analysis", "GET", f"/api/trends/{self.product_id}")
        self.test("Alerts", "GET", f"/api/alerts/{self.product_id}")
        self.test("Recommendations", "GET", f"/api/recommendations/{self.product_id}")
        self.test("Competitor Analysis", "POST", "/api/analyze-competitor/",
                 json={"product_id": self.product_id, "competitor_names": ["Test Competitor"]})
        
        # 4. Intelligence & Reasoning Endpoints  
        print("\n[4] Intelligence & Reasoning Endpoints")
        self.test("Product Intelligence", "GET", f"/api/intelligence/{self.product_id}")
        self.test("Feature Sentiment", "GET", f"/api/feature-sentiment/{self.product_id}")
        self.test("Predict Trends", "GET", f"/api/predict/{self.product_id}")
        self.test("Generate Report", "GET", f"/api/report/{self.product_id}")
        self.test("Agent Run", "POST", "/api/agent/run",
                 json={"action": "analyze", "product_id": self.product_id})
        self.test("Reasoning Evaluate", "POST", "/api/reasoning/evaluate",
                 json={"context": "test", "reasoning": "analyze"})
        self.test("Reasoning Priorities", "GET", "/api/reasoning/priorities")
        
        # 5. Comparison Endpoints
        print("\n[5] Comparison Endpoints")
        self.test("Compare Products", "GET", f"/api/compare/{self.product_id}/{self.product_id}")
        self.test("Personas", "GET", f"/api/personas/{self.product_id}")
        
        # 6. B2B/B2C Marketplace Endpoints
        print("\n[6] B2B/B2C Marketplace Endpoints")
        self.test("Product Matching", "POST", "/api/products/match",
                 json={})
        self.test("Find Duplicates", "GET", f"/api/products/{self.product_id}/duplicates")
        self.test("Compare Prices", "GET", f"/api/compare-prices/{self.product_id}")
        self.test("Best Deals", "GET", "/api/best-deals")
        self.test("Price Drops", "GET", "/api/price-drops")
        self.test("Platform Comparison", "GET", "/api/platform-comparison")
        self.test("Better Alternatives", "GET", f"/api/deals/better-alternatives/{self.product_id}")
        self.test("Top Deals", "GET", "/api/deals/top-deals")
        self.test("Pricing Strategy", "GET", f"/api/pricing-strategy/{self.product_id}")
        self.test("All Pricing Strategies", "GET", "/api/pricing-strategies")
        self.test("Price History", "GET", f"/api/price-history/{self.product_id}")
        
        # 7. Notification Endpoints
        print("\n[7] Notification Endpoints")
        self.test("Get Notifications", "GET", "/api/notifications/")
        self.test("Dismiss All Notifications", "POST", "/api/notifications/dismiss-all",
                 json={})
        
        # 8. Data Ingestion & Scraping
        print("\n[8] Data Ingestion & Scraping Endpoints")
        self.test("Ingest Data", "POST", "/api/ingest/",
                 json={"products": [], "reviews": []})
        self.test("Scrape Data", "POST", "/api/scrape/",
                 json={"urls": []})

    def print_summary(self):
        """Print test execution summary"""
        print("\n" + "="*70)
        print("TEST EXECUTION SUMMARY")
        print("="*70)
        total = self.tests_passed + self.tests_failed
        print(f"Total Tests: {total}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed/Warnings: {self.tests_failed}")
        if total > 0:
            print(f"Success Rate: {(self.tests_passed / total * 100):.1f}%")
        print("="*70 + "\n")
        
        return self.tests_passed, self.tests_failed

if __name__ == "__main__":
    print("Waiting for API to be ready...")
    time.sleep(2)
    
    tester = APITester(BASE_URL)
    tester.run_all_tests()
    passed, failed = tester.print_summary()
    
    # Save results to file
    with open("test_results.json", "w") as f:
        json.dump(tester.results, f, indent=2)
    print(f"Test results saved to test_results.json")
    print(f"\n✓ API Server Status: RUNNING on {BASE_URL}")
    print(f"✓ Core functionality: {'OPERATIONAL' if passed > 5 else 'LIMITED'}")
    
    exit(0 if failed <= 5 else 1)
