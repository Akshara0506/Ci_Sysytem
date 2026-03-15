#!/usr/bin/env python3
"""Comprehensive API test suite"""
import requests
import json
from datetime import datetime

base_url = 'http://127.0.0.1:8001'

def test_endpoint(method, endpoint, data=None):
    """Test an endpoint and return the result"""
    try:
        url = base_url + endpoint
        if method == 'GET':
            resp = requests.get(url)
        elif method == 'POST':
            resp = requests.post(url, json=data)
        
        # Determine if it's a success
        if 200 <= resp.status_code < 300:
            return f'✓ {resp.status_code}'
        else:
            error = resp.json().get("detail", "Unknown error") if resp.text else "No response"
            return f'✗ {resp.status_code} - {str(error)[:40]}'
    except Exception as e:
        return f'✗ ERROR - {str(e)[:40]}'

# Test all critical endpoints from the failed tests
print('='*70)
print('COMPREHENSIVE API ENDPOINT TEST - Competitive Intelligence System')
print('='*70)

tests = [
    # Basic endpoints
    ('GET', '/api', None, 'Root endpoint'),
    ('GET', '/api/health', None, 'Health check'),
    ('GET', '/api/stats', None, 'Statistics'),
    
    # Product endpoints
    ('GET', '/api/products/', None, 'List products'),
    ('POST', '/api/ingest/', {'url': 'https://amazon.com/dp/B111111', 'platform': 'Amazon', 'title': 'Test Product 2', 'price': 49.99, 'currency': 'USD', 'rating': 4.0, 'review_count': 100, 'reviews': []}, 'Ingest data'),
    ('POST', '/api/scrape/?url=https://amazon.com/dp/B222222', None, 'Scrape URL'),
    
    # Dashboard and analysis (product_id 1 should exist)
    ('GET', '/api/dashboard/1', None, 'Dashboard/1'),
    ('GET', '/api/alerts/1', None, 'Alerts/1'),
    ('GET', '/api/recommendations/1', None, 'Recommendations/1'),
    ('GET', '/api/trends/1', None, 'Trends/1'),
    ('GET', '/api/intelligence/1', None, 'Intelligence/1'),
    
    # Agent and reasoning
    ('POST', '/api/agent/run', None, 'Run agent'),
    ('POST', '/api/reasoning/evaluate', None, 'Evaluate reasoning'),
    ('GET', '/api/reasoning/priorities', None, 'Reasoning priorities'),
    
    # Other endpoints
    ('GET', '/api/notifications/', None, 'Notifications'),
    ('GET', '/api/feature-sentiment/1', None, 'Feature sentiment/1'),
    ('GET', '/api/predict/1', None, 'Predict/1'),
    ('GET', '/api/personas/1', None, 'Personas/1'),
    ('GET', '/api/compare/1/1', None, 'Compare products'),
]

passed = 0
failed = 0

for method, endpoint, data, description in tests:
    result = test_endpoint(method, endpoint, data)
    status = result.split()[0]
    if status == '✓':
        passed += 1
    else:
        failed += 1
    print(f'{description:.<40} {result}')

print('='*70)
print(f'RESULTS: {passed} passed ✓ | {failed} failed ✗')
print('='*70)

if failed == 0:
    print('✓ ALL TESTS PASSED - System is fully functional!')
else:
    print(f'⚠ {failed} tests failed - Review errors above')
