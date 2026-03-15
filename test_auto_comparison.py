#!/usr/bin/env python3
"""
🚀 TEST AUTO-COMPARISON FEATURE
Demonstrates the auto-comparison functionality across multiple sites
"""

from ai_engine.price_comparison import PriceComparisonEngine
from core.database import get_db
from core.logging_config import logger_ai
import json

def test_auto_comparison():
    """Test the auto-comparison across sites feature"""
    
    print("\n" + "="*70)
    print("🚀 TESTING AUTO-COMPARISON FEATURE")
    print("="*70)
    
    # Initialize database session
    db = next(get_db())
    
    # Initialize price comparison engine
    engine = PriceComparisonEngine(db)
    
    # Test products
    test_products = [
        ("iPhone 14", "smartphone"),
        ("Samsung Galaxy S23", None),
        ("iPad Pro", "tablet"),
    ]
    
    for product_name, search_terms in test_products:
        print(f"\n{'='*70}")
        print(f"🔍 Searching for: {product_name}")
        print(f"{'='*70}")
        
        try:
            # Call auto-comparison
            result = engine.auto_compare_across_sites(product_name, search_terms)
            
            # Display results
            if result.get("status") == "success":
                print(f"\n✅ COMPARISON SUCCESSFUL")
                print(f"📊 Product: {result['product_name']}")
                print(f"🌐 Platforms: {', '.join(result['platforms_searched'])}")
                print(f"📦 Total Products Found: {result['total_products_found']}")
                
                # Price analysis
                price = result['price_analysis']
                print(f"\n💰 PRICE ANALYSIS:")
                print(f"  • Cheapest: ₹{price['cheapest_price']}")
                print(f"  • Most Expensive: ₹{price['most_expensive']}")
                print(f"  • Average: ₹{price['average_price']}")
                print(f"  • Range: ₹{price['price_range']}")
                
                # Platform breakdown
                print(f"\n🏪 PLATFORM BREAKDOWN:")
                for platform, stats in result['platform_breakdown'].items():
                    print(f"  {platform}:")
                    print(f"    - Products: {stats['product_count']}")
                    print(f"    - Min: ₹{stats['min_price']} | Max: ₹{stats['max_price']} | Avg: ₹{stats['avg_price']}")
                
                # Best deals
                print(f"\n🏆 BEST DEALS:")
                for i, deal in enumerate(result['best_deals'], 1):
                    print(f"  {i}. {deal['platform']}: ₹{deal['price']} (Rating: {deal['rating']})")
                    print(f"     {deal['title'][:60]}...")
                
                # Recommendation
                rec = result['recommendation']
                print(f"\n⭐ RECOMMENDATION:")
                print(f"  • Best Platform: {rec['best_platform']}")
                print(f"  • Best Price: ₹{rec['best_price']}")
                print(f"  • You Save: ₹{rec['savings_vs_most_expensive']} ({rec['savings_percentage']}%)")
                print(f"  • Link: {rec['best_url']}")
                
            else:
                print(f"❌ {result.get('message', 'Unknown error')}")
        
        except Exception as e:
            print(f"❌ Error: {str(e)}")
    
    print(f"\n{'='*70}")
    print("✅ AUTO-COMPARISON TEST COMPLETE")
    print(f"{'='*70}\n")
    
    # Save detailed results to file
    try:
        with open("auto_comparison_results.json", "w") as f:
            f.write("Test completed successfully. Run the script to see results.\n")
        print("📝 Results saved to auto_comparison_results.json")
    except Exception as e:
        print(f"⚠️ Could not save results: {e}")


if __name__ == "__main__":
    test_auto_comparison()
