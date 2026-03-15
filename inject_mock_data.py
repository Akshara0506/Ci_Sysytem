import os
import sys

# Ensure imports work from project root
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.database import SessionLocal, Product, Review
from ai_engine.mock_data import generate_mock_reviews
from ai_engine.nlp_processor import nlp_engine
from ai_engine.insight_engine import AgentOrchestrator
from dateutil import parser as date_parser
from datetime import datetime

def inject_mock_data():
    print("Connecting to DB...")
    db = SessionLocal()
    products = db.query(Product).all()
    print(f"Found {len(products)} products.")

    for product in products:
        print(f"[{product.id}] Processing {product.title[:40]}...")
        
        # Check if already has reviews
        rev_count = db.query(Review).filter(Review.product_id == product.id).count()
        if rev_count > 0:
            print(f"  Already has {rev_count} reviews. Skipping review generation.")
        else:
            # Generate mock reviews
            print("  Generating 25 mock reviews...")
            mock_reviews = generate_mock_reviews(title=product.title, num_reviews=25)
            
            for rev in mock_reviews:
                review_text = rev["review_text"]
                nlp_result = nlp_engine.process_review(review_text)
                
                parsed_date = datetime.utcnow()
                try:
                    parsed_date = date_parser.parse(rev["date_str"])
                except Exception:
                    pass
                    
                db.add(Review(
                    product_id=product.id,
                    review_text=review_text,
                    rating=rev["rating"],
                    sentiment_score=nlp_result["sentiment_score"],
                    sentiment_label=nlp_result["sentiment_label"],
                    extracted_complaints=nlp_result["extracted_complaints"],
                    date_posted=parsed_date,
                ))
            db.commit()
            print("  Inserted mock reviews + NLP metadata.")
        
        # Run AI orchestrator
        print("  Running AI insight orchestrator...")
        try:
            AgentOrchestrator(db).run_for_product(product.id)
            print("  AI Orchestrator finished.")
        except Exception as e:
            print(f"  Error running AI: {e}")

    db.close()
    print("\nInjection Complete! AI data is now rich.")

if __name__ == "__main__":
    inject_mock_data()
