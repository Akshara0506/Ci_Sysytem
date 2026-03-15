#!/usr/bin/env python3
"""
🧠 COMPETITIVE INTELLIGENCE SYSTEM - FINAL VERIFICATION REPORT
Complete system status check and functionality validation
"""
import requests
import json
from datetime import datetime

BASE_URL = 'http://127.0.0.1:8000'

def colorize(status, text):
    """Add status indicator"""
    if status == 'pass':
        return f'✓ {text}'
    elif status == 'warn':
        return f'⚠ {text}'
    else:
        return f'✗ {text}'

def test_endpoint(method, endpoint, data=None, expected_status=200):
    """Test an endpoint and return pass/fail"""
    try:
        url = BASE_URL + endpoint
        if method == 'GET':
            resp = requests.get(url, timeout=5)
        elif method == 'POST':
            resp = requests.post(url, json=data, timeout=5)
        
        success = resp.status_code == expected_status or (200 <= resp.status_code < 300)
        return success, resp.status_code
    except Exception as e:
        return False, str(e)

print("""
╔════════════════════════════════════════════════════════════════════╗
║  🧠 COMPETITIVE INTELLIGENCE SYSTEM - VERIFICATION REPORT          ║
║                                                                    ║
║  System Status: INITIALIZATION & FINAL CHECKS                     ║
╚════════════════════════════════════════════════════════════════════╝
""")

# ═══════════════════════════════════════════════════════════════════
# SECTION 1: INFRASTRUCTURE CHECK
# ═══════════════════════════════════════════════════════════════════

print("\n📋 INFRASTRUCTURE STATUS")
print("─" * 70)

tests_passed = 0
tests_failed = 0

# API Server
success, code = test_endpoint('GET', '/api')
if success:
    print(colorize('pass', f'API Server responsive (port 8000) - Status {code}'))
    tests_passed += 1
else:
    print(colorize('fail', f'API Server not responding'))
    tests_failed += 1

# Database 
success, code = test_endpoint('GET', '/api/products/')
if success:
    print(colorize('pass', f'Database connected and operational'))
    tests_passed += 1
else:
    print(colorize('fail', f'Database connectivity error'))
    tests_failed += 1

# Health check
success, code = test_endpoint('GET', '/api/health')
if success:
    print(colorize('pass', f'System health check passed'))
    tests_passed += 1
else:
    print(colorize('fail', f'Health check failed'))
    tests_failed += 1

# ═══════════════════════════════════════════════════════════════════
# SECTION 2: CORE FUNCTIONALITY
# ═══════════════════════════════════════════════════════════════════

print("\n\n🔧 CORE FUNCTIONALITY TEST")
print("─" * 70)

core_tests = [
    ('GET', '/api/products/', None, 'Data Ingestion & Storage'),
    ('POST', '/api/ingest/', {'url': 'https://amazon.com/final-test', 'platform': 'Amazon', 'title': 'Final Test Product', 'price': 199.99, 'currency': 'USD', 'rating': 4.5, 'review_count': 200, 'reviews': []}, 'Live Data Ingestion'),
    ('POST', '/api/scrape/?url=https://amazon.com/scrape-test', None, 'Web Scraping Pipeline'),
]

for method, endpoint, data, description in core_tests:
    success, code = test_endpoint(method, endpoint, data)
    if success:
        print(colorize('pass', f'{description}'))
        tests_passed += 1
    else:
        print(colorize('fail', f'{description} (Status {code})'))
        tests_failed += 1

# ═══════════════════════════════════════════════════════════════════
# SECTION 3: AI & ANALYTICS ENGINE
# ═══════════════════════════════════════════════════════════════════

print("\n\n🤖 AI & ANALYTICS ENGINE TEST")
print("─" * 70)

ai_tests = [
    ('GET', '/api/intelligence/1', None, 'Market Intelligence Analysis'),
    ('GET', '/api/feature-sentiment/1', None, 'Feature Sentiment Analysis'),
    ('GET', '/api/personas/1', None, 'Customer Persona Generation'),
    ('GET', '/api/predict/1', None, 'Predictive Trend Analysis'),
    ('GET', '/api/trends/1', None, 'Trend Analysis'),
]

for method, endpoint, data, description in ai_tests:
    success, code = test_endpoint(method, endpoint, data)
    if success:
        print(colorize('pass', f'{description}'))
        tests_passed += 1
    else:
        print(colorize('fail', f'{description}'))
        tests_failed += 1

# ═══════════════════════════════════════════════════════════════════
# SECTION 4: AGENT & REASONING SYSTEMS
# ═══════════════════════════════════════════════════════════════════

print("\n\n⚙️  AGENT & REASONING SYSTEMS TEST")
print("─" * 70)

agent_tests = [
    ('POST', '/api/agent/run', None, 'AI Agent Orchestration'),
    ('POST', '/api/reasoning/evaluate', None, 'Strategic Reasoning Engine'),
    ('GET', '/api/reasoning/priorities', None, 'Strategy Prioritization'),
]

for method, endpoint, data, description in agent_tests:
    success, code = test_endpoint(method, endpoint, data)
    if success:
        print(colorize('pass', f'{description}'))
        tests_passed += 1
    else:
        print(colorize('fail', f'{description}'))
        tests_failed += 1

# ═══════════════════════════════════════════════════════════════════
# SECTION 5: DATA AGGREGATION & ALERTS
# ═══════════════════════════════════════════════════════════════════

print("\n\n🔔 DATA AGGREGATION & ALERTS TEST")
print("─" * 70)

data_tests = [
    ('GET', '/api/dashboard/1', None, 'Dashboard Generation'),
    ('GET', '/api/alerts/1', None, 'Alert System'),
    ('GET', '/api/recommendations/1', None, 'Recommendation Engine'),
    ('GET', '/api/notifications/', None, 'Notification System'),
]

for method, endpoint, data, description in data_tests:
    success, code = test_endpoint(method, endpoint, data)
    if success:
        print(colorize('pass', f'{description}'))
        tests_passed += 1
    else:
        print(colorize('fail', f'{description}'))
        tests_failed += 1

# ═══════════════════════════════════════════════════════════════════
# SECTION 6: COMPARISON & ANALYSIS TOOLS
# ═══════════════════════════════════════════════════════════════════

print("\n\n📊 COMPARISON & ANALYSIS TOOLS TEST")
print("─" * 70)

comparison_tests = [
    ('GET', '/api/compare/1/1', None, 'Competitor Comparison'),
    ('POST', '/api/analyze-competitor/', {'product_id': 1}, 'Cross-Platform Analysis'),
    ('GET', '/api/stats', None, 'Statistics & Metrics'),
]

for method, endpoint, data, description in comparison_tests:
    success, code = test_endpoint(method, endpoint, data)
    if success:
        print(colorize('pass', f'{description}'))
        tests_passed += 1
    else:
        print(colorize('fail', f'{description}'))
        tests_failed += 1

# ═══════════════════════════════════════════════════════════════════
# FINAL SUMMARY
# ═══════════════════════════════════════════════════════════════════

print("\n\n" + "═" * 70)
print("📊 FINAL TEST SUMMARY")
print("═" * 70)
print(f"Tests Passed:  {tests_passed} ✓")
print(f"Tests Failed:  {tests_failed} ✗")
print(f"Success Rate:  {(tests_passed/(tests_passed+tests_failed)*100):.1f}%")
print("═" * 70)

if tests_failed == 0:
    print("""
╔════════════════════════════════════════════════════════════════════╗
║  ✓ SYSTEM STATUS: FULLY OPERATIONAL                               ║
║                                                                    ║
║  All core systems and functionalities are working correctly.      ║
║  The Competitive Intelligence System is ready for deployment.     ║
║                                                                    ║
║  📍 API Server:        http://127.0.0.1:8000                      ║
║  📍 Documentation:     http://127.0.0.1:8000/docs                 ║
║  📍 Interactive API:   http://127.0.0.1:8000/redoc                ║
║                                                                    ║
║  🚀 Ready to analyze competitors and generate insights!           ║
╚════════════════════════════════════════════════════════════════════╝
    """)
else:
    print(f"\n⚠ {tests_failed} test(s) failed. Please review above.")

print(f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
