import sys, os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.database import SessionLocal, Product, Review
from ai_engine.mock_data import generate_mock_reviews
from api.main import _process_ingested_data, IngestPayload, ReviewPayload

def test():
    db = SessionLocal()
    payload = IngestPayload(
        url="https://amazon.com/test-error",
        platform="Amazon",
        title="Test Headphones",
        price=49.99,
        currency="USD",
        rating=4.5,
        review_count=30,
        reviews=[] # empty to trigger mock
    )
    print("Testing _process_ingested_data with mock fallback...")
    _process_ingested_data(payload, db)
    print("Done!")

if __name__ == "__main__":
    test()
