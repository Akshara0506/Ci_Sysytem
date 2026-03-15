from collections import defaultdict
from datetime import datetime, timedelta, timezone
from sqlalchemy import func

from core.database import PriceHistory, Review, Insight, Alert, Recommendation, Product


class PersonaExtractor:
    """Extracts customer personas from review language patterns."""

    PERSONA_RULES = {
        "Budget Shopper": ["cheap", "price", "value", "affordable", "deal", "discount", "save", "money"],
        "Quality Seeker": ["premium", "quality", "durable", "build", "material", "worth", "excellent"],
        "Tech Enthusiast": ["feature", "spec", "battery", "processor", "performance", "speed", "tech"],
        "Gift Buyer": ["gift", "present", "birthday", "christmas", "gave", "surprise", "son", "daughter"],
        "Professional User": ["work", "office", "professional", "business", "productivity", "meeting"],
    }

    def extract(self, reviews):
        from collections import Counter
        personas = Counter()
        for text in reviews:
            lower = text.lower()
            for persona, keywords in self.PERSONA_RULES.items():
                if any(kw in lower for kw in keywords):
                    personas[persona] += 1
        return dict(personas.most_common())

class TrendAnalyzer:
    def __init__(self, db_session):
        self.db = db_session

    def get_price_history(self, product_id, days=120):
        since = datetime.now(timezone.utc) - timedelta(days=days)
        rows = (
            self.db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id, PriceHistory.captured_at >= since)
            .order_by(PriceHistory.captured_at.asc())
            .all()
        )
        return [
            {
                "captured_at": r.captured_at,
                "price": r.price,
                "currency": r.currency,
            }
            for r in rows
        ]

    def get_sentiment_trend(self, product_id, days=120):
        since = datetime.now(timezone.utc) - timedelta(days=days)
        rows = (
            self.db.query(
                func.date(Review.date_posted),
                func.avg(Review.sentiment_score),
                func.count(Review.id),
            )
            .filter(Review.product_id == product_id, Review.date_posted >= since)
            .group_by(func.date(Review.date_posted))
            .order_by(func.date(Review.date_posted))
            .all()
        )
        return [
            {
                "date": r[0],
                "avg_sentiment": float(r[1]) if r[1] is not None else 0.0,
                "review_count": int(r[2]),
            }
            for r in rows
        ]

    def get_rating_trend(self, product_id, days=120):
        since = datetime.now(timezone.utc) - timedelta(days=days)
        rows = (
            self.db.query(func.date(Review.date_posted), func.avg(Review.rating))
            .filter(Review.product_id == product_id, Review.date_posted >= since)
            .group_by(func.date(Review.date_posted))
            .order_by(func.date(Review.date_posted))
            .all()
        )
        return [
            {"date": r[0], "avg_rating": float(r[1]) if r[1] is not None else 0.0}
            for r in rows
        ]

    def detect_price_drop(self, product_id, threshold_pct=0.08):
        rows = (
            self.db.query(PriceHistory)
            .filter(PriceHistory.product_id == product_id)
            .order_by(PriceHistory.captured_at.desc())
            .limit(2)
            .all()
        )
        if len(rows) < 2:
            return None

        latest, prev = rows[0], rows[1]
        if prev.price and latest.price and prev.price > 0:
            delta_pct = (prev.price - latest.price) / prev.price
            if delta_pct >= threshold_pct:
                return {
                    "previous": prev.price,
                    "current": latest.price,
                    "delta_pct": round(delta_pct * 100, 2),
                }
        return None

    def detect_complaint_spike(self, product_id, window_days=14, spike_ratio=1.5):
        end = datetime.now(timezone.utc)
        start_recent = end - timedelta(days=window_days)
        start_prev = start_recent - timedelta(days=window_days)

        recent = (
            self.db.query(Review)
            .filter(
                Review.product_id == product_id,
                Review.sentiment_label == "NEGATIVE",
                Review.date_posted >= start_recent,
            )
            .all()
        )
        prev = (
            self.db.query(Review)
            .filter(
                Review.product_id == product_id,
                Review.sentiment_label == "NEGATIVE",
                Review.date_posted >= start_prev,
                Review.date_posted < start_recent,
            )
            .all()
        )

        recent_count = len(recent)
        prev_count = len(prev)
        if recent_count < 3:
            return None

        ratio = (recent_count / max(prev_count, 1))
        if ratio >= spike_ratio:
            return {
                "recent": recent_count,
                "previous": prev_count,
                "ratio": round(ratio, 2),
            }
        return None

    def top_complaints(self, product_id, limit=5):
        rows = (
            self.db.query(Review.extracted_complaints)
            .filter(Review.product_id == product_id)
            .all()
        )
        freq = defaultdict(int)
        for (complaints,) in rows:
            if not complaints:
                continue
            for comp in complaints.split(","):
                comp = comp.strip()
                if comp:
                    freq[comp] += 1
        return sorted(freq.items(), key=lambda x: x[1], reverse=True)[:limit]


class InsightEngine:
    def __init__(self, db_session):
        self.db = db_session
        self.trends = TrendAnalyzer(db_session)

    def _insight_exists(self, product_id, insight_type, lookback_hours=12):
        since = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
        return (
            self.db.query(Insight)
            .filter(
                Insight.product_id == product_id,
                Insight.insight_type == insight_type,
                Insight.created_at >= since,
            )
            .first()
            is not None
        )

    def generate_insights(self, product_id):
        created = []

        price_drop = self.trends.detect_price_drop(product_id)
        complaints = self.trends.top_complaints(product_id, limit=1)
        top_complaint = complaints[0][0] if complaints else None
        complaint_spike = self.trends.detect_complaint_spike(product_id)

        if price_drop and top_complaint and not self._insight_exists(product_id, "PRICE_DROP"):
            text = (
                f"Competitor price dropped by {price_drop['delta_pct']}%. "
                f"Top complaint remains {top_complaint}."
            )
            insight = Insight(
                product_id=product_id,
                insight_type="PRICE_DROP",
                insight_text=text,
                actionable_recommendation=(
                    f"Emphasize superior {top_complaint} quality while highlighting stable pricing."
                ),
            )
            self.db.add(insight)
            created.append(insight)

        if complaint_spike and not self._insight_exists(product_id, "COMPLAINT_SPIKE"):
            text = (
                "Negative review volume spiked in the last two weeks. "
                f"Recent: {complaint_spike['recent']} vs prior: {complaint_spike['previous']}."
            )
            insight = Insight(
                product_id=product_id,
                insight_type="COMPLAINT_SPIKE",
                insight_text=text,
                actionable_recommendation="Investigate common complaints and prioritize fixes in listings.",
            )
            self.db.add(insight)
            created.append(insight)

        if price_drop and complaint_spike and not self._insight_exists(product_id, "STRATEGY_SIGNAL"):
            text = (
                "Competitor price cut follows a surge in negative reviews. "
                "Likely discounting to offset complaint pressure."
            )
            insight = Insight(
                product_id=product_id,
                insight_type="STRATEGY_SIGNAL",
                insight_text=text,
                actionable_recommendation=(
                    "Differentiate with quality guarantees and highlight reliability in ads."
                ),
            )
            self.db.add(insight)
            created.append(insight)

        self.db.commit()
        return created


class RecommendationEngine:
    def __init__(self, db_session):
        self.db = db_session
        self.trends = TrendAnalyzer(db_session)

    def _recommendation_exists(self, product_id, lookback_hours=12):
        since = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
        return (
            self.db.query(Recommendation)
            .filter(Recommendation.product_id == product_id, Recommendation.created_at >= since)
            .first()
            is not None
        )

    def generate_recommendations(self, product_id):
        if self._recommendation_exists(product_id):
            return []

        recs = []
        top_complaints = self.trends.top_complaints(product_id, limit=3)
        price_drop = self.trends.detect_price_drop(product_id)

        if price_drop:
            recs.append(
                (
                    "Consider a limited 5% price adjustment to stay competitive during the drop.",
                    f"Competitor price fell {price_drop['delta_pct']}% recently.",
                )
            )

        if top_complaints:
            main = top_complaints[0][0]
            recs.append(
                (
                    f"Improve {main} messaging and highlight stronger performance in marketing copy.",
                    f"Top complaint signal: {main}.",
                )
            )

        if not recs:
            recs.append(
                (
                    "Maintain price and emphasize current strengths in ads.",
                    "No urgent competitor signals detected in recent windows.",
                )
            )

        created = []
        for text, rationale in recs:
            rec = Recommendation(
                product_id=product_id,
                recommendation_text=text,
                rationale=rationale,
            )
            self.db.add(rec)
            created.append(rec)

        self.db.commit()
        return created


class AlertEngine:
    def __init__(self, db_session):
        self.db = db_session
        self.trends = TrendAnalyzer(db_session)

    def _alert_exists(self, product_id, alert_type, lookback_hours=6):
        since = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
        return (
            self.db.query(Alert)
            .filter(
                Alert.product_id == product_id,
                Alert.alert_type == alert_type,
                Alert.created_at >= since,
            )
            .first()
            is not None
        )

    def generate_alerts(self, product_id):
        created = []
        price_drop = self.trends.detect_price_drop(product_id)
        if price_drop and not self._alert_exists(product_id, "PRICE_DROP"):
            alert = Alert(
                product_id=product_id,
                alert_type="PRICE_DROP",
                severity="HIGH",
                message=f"Price dropped {price_drop['delta_pct']}% (now {price_drop['current']}).",
            )
            self.db.add(alert)
            created.append(alert)

        complaint_spike = self.trends.detect_complaint_spike(product_id)
        if complaint_spike and not self._alert_exists(product_id, "COMPLAINT_SPIKE"):
            alert = Alert(
                product_id=product_id,
                alert_type="COMPLAINT_SPIKE",
                severity="MEDIUM",
                message=(
                    "Negative review volume spiked. "
                    f"Recent: {complaint_spike['recent']} vs prior: {complaint_spike['previous']}."
                ),
            )
            self.db.add(alert)
            created.append(alert)

        self.db.commit()
        return created


class AgentOrchestrator:
    def __init__(self, db_session):
        self.db = db_session
        self.insights = InsightEngine(db_session)
        self.recommendations = RecommendationEngine(db_session)
        self.alerts = AlertEngine(db_session)

    def run_for_product(self, product_id):
        insights = self.insights.generate_insights(product_id)
        recs = self.recommendations.generate_recommendations(product_id)
        alerts = self.alerts.generate_alerts(product_id)
        return {
            "insights": insights,
            "recommendations": recs,
            "alerts": alerts,
        }

    def run_all(self):
        products = self.db.query(Product).all()
        results = {}
        for product in products:
            results[product.id] = self.run_for_product(product.id)
        return results
