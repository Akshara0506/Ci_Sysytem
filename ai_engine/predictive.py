"""
📈 Predictive Analytics Engine
Forecasts rating trends, sentiment trends, and price movements
using lightweight statistical models optimized for small datasets.
"""
import math
from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy import func

from core.database import Review, PriceHistory


class TrendPredictor:
    """
    Uses linear regression + weighted moving averages for prediction.
    Designed for small datasets (10-100 data points).
    """

    @staticmethod
    def _linear_regression(points):
        """Simple OLS regression. points = [(x, y), ...]"""
        n = len(points)
        if n < 2:
            return 0, points[0][1] if points else 0
        sx = sum(p[0] for p in points)
        sy = sum(p[1] for p in points)
        sxy = sum(p[0] * p[1] for p in points)
        sxx = sum(p[0] ** 2 for p in points)
        denom = n * sxx - sx * sx
        if denom == 0:
            return 0, sy / n
        slope = (n * sxy - sx * sy) / denom
        intercept = (sy - slope * sx) / n
        return slope, intercept

    @staticmethod
    def _weighted_avg(values, window=5):
        """Exponentially weighted moving average."""
        if not values:
            return 0
        weights = [math.exp(i * 0.3) for i in range(len(values[-window:]))]
        total_w = sum(weights)
        return sum(v * w for v, w in zip(values[-window:], weights)) / total_w if total_w else 0

    def predict_ratings(self, db, product_id, future_days=30):
        """Predict future rating trend."""
        reviews = db.query(Review).filter(
            Review.product_id == product_id
        ).order_by(Review.date_posted.asc()).all()

        if len(reviews) < 5:
            return {"forecast": [], "trend": "INSUFFICIENT_DATA", "confidence": "LOW"}

        # Group by week
        weekly = defaultdict(list)
        for r in reviews:
            if r.date_posted:
                week_key = r.date_posted.strftime("%Y-W%U")
                weekly[week_key].append(r.rating or 0)

        weekly_avgs = [(i, sum(v) / len(v)) for i, (k, v) in enumerate(sorted(weekly.items()))]
        if len(weekly_avgs) < 3:
            return {"forecast": [], "trend": "INSUFFICIENT_DATA", "confidence": "LOW"}

        slope, intercept = self._linear_regression(weekly_avgs)
        last_x = weekly_avgs[-1][0]

        forecast = []
        for i in range(1, future_days // 7 + 1):
            pred = max(0, min(5, slope * (last_x + i) + intercept))
            forecast.append({
                "week_offset": i,
                "predicted_rating": round(pred, 2),
            })

        trend = "IMPROVING" if slope > 0.02 else "DECLINING" if slope < -0.02 else "STABLE"
        confidence = "HIGH" if len(weekly_avgs) > 8 else "MEDIUM" if len(weekly_avgs) > 4 else "LOW"

        current_avg = self._weighted_avg([w[1] for w in weekly_avgs])

        return {
            "current_weighted_avg": round(current_avg, 2),
            "slope_per_week": round(slope, 4),
            "trend": trend,
            "confidence": confidence,
            "forecast": forecast,
            "why_it_matters": self._trend_insight(trend, slope, current_avg),
        }

    def predict_sentiment(self, db, product_id, future_days=30):
        """Predict future sentiment trend."""
        reviews = db.query(Review).filter(
            Review.product_id == product_id
        ).order_by(Review.date_posted.asc()).all()

        if len(reviews) < 5:
            return {"forecast": [], "trend": "INSUFFICIENT_DATA"}

        weekly = defaultdict(list)
        for r in reviews:
            if r.date_posted and r.sentiment_score is not None:
                week_key = r.date_posted.strftime("%Y-W%U")
                weekly[week_key].append(r.sentiment_score)

        weekly_avgs = [(i, sum(v) / len(v)) for i, (k, v) in enumerate(sorted(weekly.items()))]
        if len(weekly_avgs) < 3:
            return {"forecast": [], "trend": "INSUFFICIENT_DATA"}

        slope, intercept = self._linear_regression(weekly_avgs)
        last_x = weekly_avgs[-1][0]

        forecast = []
        for i in range(1, future_days // 7 + 1):
            pred = max(-1, min(1, slope * (last_x + i) + intercept))
            forecast.append({"week_offset": i, "predicted_sentiment": round(pred, 3)})

        trend = "IMPROVING" if slope > 0.01 else "DECLINING" if slope < -0.01 else "STABLE"

        return {
            "current_weighted_avg": round(self._weighted_avg([w[1] for w in weekly_avgs]), 3),
            "slope_per_week": round(slope, 4),
            "trend": trend,
            "forecast": forecast,
        }

    def predict_price(self, db, product_id, future_days=30):
        """Predict future price movements."""
        prices = db.query(PriceHistory).filter(
            PriceHistory.product_id == product_id
        ).order_by(PriceHistory.captured_at.asc()).all()

        current_price = prices[-1].price if prices else 0

        if len(prices) < 3:
            return {
                "current_price": current_price,
                "forecast": [],
                "trend": "INSUFFICIENT_DATA",
            }

        points = [(i, p.price) for i, p in enumerate(prices) if p.price]
        if len(points) < 3:
            return {
                "current_price": current_price,
                "forecast": [],
                "trend": "INSUFFICIENT_DATA",
            }

        slope, intercept = self._linear_regression(points)
        last_x = points[-1][0]

        forecast = []
        for i in range(1, future_days // 7 + 1):
            pred = max(0, slope * (last_x + i) + intercept)
            forecast.append({"week_offset": i, "predicted_price": round(pred, 2)})

        trend = "INCREASING" if slope > 0.5 else "DECREASING" if slope < -0.5 else "STABLE"

        return {
            "current_price": current_price,
            "slope_per_point": round(slope, 2),
            "trend": trend,
            "forecast": forecast,
        }

    @staticmethod
    def _trend_insight(trend, slope, current):
        if trend == "IMPROVING":
            return f"Rating is improving at +{abs(slope):.3f}/week. Competitor is fixing issues — act now before they recover."
        elif trend == "DECLINING":
            return f"Rating declining at {slope:.3f}/week from {current:.1f}. This competitor is weakening — prime opportunity window."
        else:
            return f"Rating stable at {current:.1f}. No major shifts detected — compete on differentiation, not timing."
