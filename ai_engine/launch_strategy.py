"""
🚀 Product Launch Strategy Engine
Generates strategic recommendations for new product launches based on keywords.
Analyzes existing competitor data to provide actionable launch strategies.
"""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import func

from core.database import Product, Review, PriceHistory
from ai_engine.market_intelligence import (
    FeatureSentimentAnalyzer, FeatureGapAnalyzer,
    CustomerVoiceAnalyzer, FEATURE_KEYWORDS, _POS, _NEG,
)


class ProductLaunchAdvisor:
    """Generates strategic recommendations for launching a new product based on keywords."""

    def __init__(self, db: Session):
        self.db = db

    def analyze(self, keywords: str) -> dict:
        """
        Main entry point. Accepts a keywords string,
        finds relevant competitors, and generates a full launch strategy.
        """
        keyword_list = [k.strip().lower() for k in keywords.split() if k.strip()]
        if not keyword_list:
            return {"error": "No keywords provided", "recommendations": []}

        # Step 1: Find relevant competitor products
        matched_products = self._find_relevant_products(keyword_list)

        if not matched_products:
            return self._generate_no_data_strategy(keyword_list)

        # Step 2: Gather competitor intelligence
        competitor_intel = self._gather_competitor_intel(matched_products)

        # Step 3: Generate strategic recommendations
        recommendations = self._generate_recommendations(keyword_list, competitor_intel)

        # Step 4: Calculate overall launch readiness score
        readiness_score = self._calculate_readiness_score(competitor_intel, recommendations)

        return {
            "keywords": keywords,
            "keywords_parsed": keyword_list,
            "competitors_found": len(matched_products),
            "competitor_summary": [
                {
                    "id": p.id,
                    "title": p.title,
                    "platform": p.platform,
                    "price": p.price,
                    "rating": p.rating,
                    "review_count": p.review_count,
                }
                for p in matched_products[:8]
            ],
            "launch_readiness_score": readiness_score,
            "recommendations": recommendations,
            "market_snapshot": competitor_intel.get("market_snapshot", {}),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    # ─── STEP 1: Find relevant products ─────────────────────────────────────

    def _find_relevant_products(self, keywords: list) -> list:
        """Search existing products whose titles match any of the keywords."""
        all_products = self.db.query(Product).all()
        scored = []

        for product in all_products:
            title_lower = (product.title or "").lower()
            match_count = sum(1 for kw in keywords if kw in title_lower)
            if match_count > 0:
                scored.append((match_count, product))

        # Sort by relevance (most keyword matches first)
        scored.sort(key=lambda x: x[0], reverse=True)
        return [p for _, p in scored[:20]]

    # ─── STEP 2: Gather competitor intelligence ──────────────────────────────

    def _gather_competitor_intel(self, products: list) -> dict:
        """Aggregate market data from matched competitor products."""
        all_reviews = []
        prices = []
        ratings = []
        platforms = Counter()

        for product in products:
            reviews = self.db.query(Review).filter(Review.product_id == product.id).all()
            all_reviews.extend(reviews)
            if product.price and product.price > 0:
                prices.append(product.price)
            if product.rating and product.rating > 0:
                ratings.append(product.rating)
            platforms[product.platform] += 1

        # Sentiment distribution
        sentiment_counts = {"POSITIVE": 0, "NEGATIVE": 0, "NEUTRAL": 0}
        complaint_freq = Counter()
        for r in all_reviews:
            label = (r.sentiment_label or "NEUTRAL").upper()
            if label in sentiment_counts:
                sentiment_counts[label] += 1
            if r.extracted_complaints:
                for c in r.extracted_complaints.split(","):
                    c = c.strip()
                    if c:
                        complaint_freq[c] += 1

        # Feature sentiment
        fsa = FeatureSentimentAnalyzer()
        feature_sentiment = fsa.analyze(all_reviews)

        # Feature gaps
        fga = FeatureGapAnalyzer()
        feature_gaps = fga.analyze(all_reviews)

        # Customer voice
        cva = CustomerVoiceAnalyzer()
        customer_voice = cva.analyze(all_reviews)

        # Price stats
        avg_price = round(sum(prices) / len(prices), 2) if prices else 0
        min_price = round(min(prices), 2) if prices else 0
        max_price = round(max(prices), 2) if prices else 0

        # Rating stats
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else 0

        # Negative ratio
        total_reviews = len(all_reviews)
        neg_ratio = round(sentiment_counts["NEGATIVE"] / total_reviews * 100, 1) if total_reviews else 0

        return {
            "products": products,
            "all_reviews": all_reviews,
            "total_reviews": total_reviews,
            "sentiment_counts": sentiment_counts,
            "neg_ratio": neg_ratio,
            "complaint_freq": complaint_freq,
            "feature_sentiment": feature_sentiment,
            "feature_gaps": feature_gaps,
            "customer_voice": customer_voice,
            "platforms": dict(platforms),
            "market_snapshot": {
                "avg_price": avg_price,
                "min_price": min_price,
                "max_price": max_price,
                "avg_rating": avg_rating,
                "total_competitors": len(products),
                "total_reviews_analyzed": total_reviews,
                "negative_review_pct": neg_ratio,
                "platforms": dict(platforms),
                "top_complaints": complaint_freq.most_common(5),
            },
        }

    # ─── STEP 3: Generate recommendations ────────────────────────────────────

    def _generate_recommendations(self, keywords: list, intel: dict) -> list:
        """Generate 6 strategic recommendation categories."""
        recommendations = []

        recommendations.append(self._positioning_strategy(intel))
        recommendations.append(self._pricing_strategy(intel))
        recommendations.append(self._marketing_strategy(keywords, intel))
        recommendations.append(self._differentiation_strategy(intel))
        recommendations.append(self._target_audience_strategy(intel))
        recommendations.append(self._timing_strategy(intel))

        return recommendations

    def _positioning_strategy(self, intel: dict) -> dict:
        """How to position the product vs competitors."""
        neg_ratio = intel["neg_ratio"]
        feature_sentiment = intel.get("feature_sentiment", {})

        # Find competitor weak spots
        weak_features = [
            f for f, data in feature_sentiment.items()
            if data.get("score", 0) < -0.1
        ]
        strong_features = [
            f for f, data in feature_sentiment.items()
            if data.get("score", 0) > 0.3
        ]

        if neg_ratio > 35:
            positioning = "QUALITY DISRUPTOR"
            description = (
                f"Competitors have a {neg_ratio}% negative review rate — there's a massive opportunity "
                f"to enter as the reliable, quality-first alternative."
            )
            score = min(int(neg_ratio * 1.5), 100)
        elif neg_ratio > 20:
            positioning = "PREMIUM CHALLENGER"
            description = (
                f"Moderate competitor dissatisfaction ({neg_ratio}% negative). "
                f"Position as a premium option that addresses known pain points."
            )
            score = min(int(neg_ratio * 2), 85)
        elif weak_features:
            positioning = "FEATURE CHAMPION"
            description = (
                f"Competitors struggle with: {', '.join(weak_features[:3])}. "
                f"Position your product as the solution to these specific pain points."
            )
            score = 70
        else:
            positioning = "VALUE INNOVATOR"
            description = (
                "Competitor landscape is relatively strong. Position through innovation, "
                "unique bundling, or exceptional post-purchase experience."
            )
            score = 50

        actions = []
        if weak_features:
            actions.append(f"Emphasize superiority in: {', '.join(weak_features[:3])}")
        if strong_features:
            actions.append(f"Match competitor strengths in: {', '.join(strong_features[:2])}")
        actions.append(f"Use '{positioning.lower()}' messaging in all product listings")
        if neg_ratio > 25:
            actions.append("Include satisfaction guarantee to differentiate from unreliable competitors")

        return {
            "category": "🎯 Positioning Strategy",
            "category_key": "positioning",
            "positioning_type": positioning,
            "description": description,
            "score": score,
            "confidence": "HIGH" if neg_ratio > 25 or weak_features else "MEDIUM",
            "actions": actions,
        }

    def _pricing_strategy(self, intel: dict) -> dict:
        """Recommend optimal price range and strategy."""
        snapshot = intel["market_snapshot"]
        avg_price = snapshot["avg_price"]
        min_price = snapshot["min_price"]
        max_price = snapshot["max_price"]
        avg_rating = snapshot["avg_rating"]
        neg_ratio = intel["neg_ratio"]

        if avg_price == 0:
            return {
                "category": "💰 Pricing Strategy",
                "category_key": "pricing",
                "pricing_type": "MARKET ENTRY",
                "description": "Insufficient competitor pricing data to generate specific recommendations.",
                "score": 30,
                "confidence": "LOW",
                "actions": ["Conduct manual market research before setting price"],
            }

        # Determine pricing approach
        if neg_ratio > 30 and avg_rating < 3.8:
            pricing_type = "COMPETITIVE PREMIUM"
            recommended_range = (round(avg_price * 0.95, 2), round(avg_price * 1.15, 2))
            description = (
                f"Competitors are struggling (avg rating: {avg_rating}★, {neg_ratio}% negative). "
                f"Price at or slightly above market average to signal quality confidence."
            )
            score = 85
        elif avg_rating > 4.2:
            pricing_type = "VALUE PENETRATION"
            recommended_range = (round(avg_price * 0.80, 2), round(avg_price * 0.95, 2))
            description = (
                f"Strong competitor ratings ({avg_rating}★). Enter with competitive pricing "
                f"to attract trial purchases, then build reputation."
            )
            score = 70
        else:
            pricing_type = "MARKET MATCH"
            recommended_range = (round(avg_price * 0.90, 2), round(avg_price * 1.05, 2))
            description = (
                f"Moderate competitive landscape. Price competitively near the market average "
                f"of {avg_price:.2f} while offering clear value differentiation."
            )
            score = 65

        actions = [
            f"Set launch price between {recommended_range[0]:.2f} – {recommended_range[1]:.2f}",
            f"Competitor price range: {min_price:.2f} to {max_price:.2f} (avg: {avg_price:.2f})",
        ]
        if pricing_type == "VALUE PENETRATION":
            actions.append("Consider limited-time launch discount of 10-15% to build initial reviews")
        actions.append("Monitor competitor price movements weekly for the first 3 months")

        return {
            "category": "💰 Pricing Strategy",
            "category_key": "pricing",
            "pricing_type": pricing_type,
            "recommended_range": recommended_range,
            "market_average": avg_price,
            "description": description,
            "score": score,
            "confidence": "HIGH" if len(intel.get("products", [])) >= 3 else "MEDIUM",
            "actions": actions,
        }

    def _marketing_strategy(self, keywords: list, intel: dict) -> dict:
        """Key marketing messages based on competitor weaknesses."""
        complaints = intel["complaint_freq"]
        feature_gaps = intel.get("feature_gaps", [])
        neg_ratio = intel["neg_ratio"]

        top_complaints = complaints.most_common(5)
        top_gaps = feature_gaps[:3] if feature_gaps else []

        messages = []
        if top_complaints:
            complaint_terms = [c[0] for c in top_complaints[:3]]
            messages.append(
                f"Address competitor pain points in ad copy: {', '.join(complaint_terms)}"
            )

        if top_gaps:
            gap_features = [g["feature"] for g in top_gaps]
            messages.append(
                f"Highlight superiority in unmet expectations: {', '.join(gap_features)}"
            )

        if neg_ratio > 25:
            messages.append(
                "Use 'reliability guarantee' and 'built to last' messaging — competitor reviews show quality concerns"
            )

        messages.append(
            f"Use keywords in SEO/SEM campaigns: {', '.join(keywords[:5])}"
        )
        messages.append(
            "Create comparison content showing advantages vs top competitors"
        )

        score = min(30 + len(top_complaints) * 10 + len(top_gaps) * 10, 95)

        return {
            "category": "📢 Marketing Strategy",
            "category_key": "marketing",
            "description": (
                f"Competitor landscape reveals {len(top_complaints)} recurring complaint themes "
                f"and {len(top_gaps)} feature gaps that can be converted into persuasive marketing angles."
            ),
            "top_competitor_complaints": [
                {"complaint": c, "frequency": f} for c, f in top_complaints
            ],
            "feature_gaps_to_exploit": [
                {"feature": g["feature"], "gap_score": g["gap_score"]} for g in top_gaps
            ],
            "score": score,
            "confidence": "HIGH" if top_complaints else "MEDIUM",
            "actions": messages,
        }

    def _differentiation_strategy(self, intel: dict) -> dict:
        """Features to prioritize for competitive advantage."""
        feature_sentiment = intel.get("feature_sentiment", {})
        feature_gaps = intel.get("feature_gaps", [])

        # Features competitors are weakest in
        weak_features = sorted(
            [
                (f, data)
                for f, data in feature_sentiment.items()
                if data.get("score", 0) < 0
            ],
            key=lambda x: x[1].get("score", 0),
        )

        # Features with highest unmet demand
        high_gap_features = [g for g in feature_gaps if g.get("gap_score", 0) >= 40]

        actions = []
        priority_features = []

        for feature, data in weak_features[:3]:
            score_val = data.get("score", 0)
            actions.append(
                f"Invest in superior {feature} — competitor score: {score_val:.2f} "
                f"({data.get('negative', 0)} negative mentions)"
            )
            priority_features.append(feature)

        for gap in high_gap_features[:3]:
            if gap["feature"] not in priority_features:
                actions.append(
                    f"Address unmet '{gap['feature']}' demand (gap score: {gap['gap_score']})"
                )
                priority_features.append(gap["feature"])

        if not actions:
            actions.append("Focus on overall polish and user experience — no major feature gaps detected")
            actions.append("Consider innovative features not yet offered by competitors")

        score = min(30 + len(weak_features) * 15 + len(high_gap_features) * 10, 95)

        return {
            "category": "🔧 Product Differentiation",
            "category_key": "differentiation",
            "priority_features": priority_features[:5],
            "description": (
                f"Analysis found {len(weak_features)} features where competitors underperform "
                f"and {len(high_gap_features)} unmet customer expectations. "
                f"These are your highest-ROI R&D investments."
            ),
            "score": score,
            "confidence": "HIGH" if weak_features or high_gap_features else "LOW",
            "actions": actions,
        }

    def _target_audience_strategy(self, intel: dict) -> dict:
        """Identify target buyer segments from competitor data."""
        customer_voice = intel.get("customer_voice", {})
        motivations = customer_voice.get("motivations", [])
        emotions = customer_voice.get("emotions", [])

        segments = []
        actions = []

        # Derive segments from purchase motivations
        motivation_map = {
            "Price-Driven": {
                "segment": "Budget-Conscious Buyers",
                "description": "Price-sensitive customers actively comparing options",
                "strategy": "Emphasize value proposition and competitive pricing",
            },
            "Research-Driven": {
                "segment": "Informed Decision Makers",
                "description": "Customers who research extensively before purchase",
                "strategy": "Create detailed comparison content and spec sheets",
            },
            "First-Time Buyer": {
                "segment": "New Market Entrants",
                "description": "First-time buyers in this product category",
                "strategy": "Provide beginner-friendly guides and easy onboarding",
            },
            "Replacement": {
                "segment": "Upgrade Seekers",
                "description": "Customers replacing a broken or outdated product",
                "strategy": "Highlight durability and long-term value",
            },
            "Gift Purchase": {
                "segment": "Gift Shoppers",
                "description": "Buyers purchasing as gifts for others",
                "strategy": "Offer gift packaging and ensure premium unboxing experience",
            },
            "Brand Loyalty": {
                "segment": "Brand Enthusiasts",
                "description": "Loyal customers of competitor brands",
                "strategy": "Create targeted switch campaigns with side-by-side comparisons",
            },
        }

        for m in motivations:
            motive = m.get("motivation", "")
            if motive in motivation_map:
                info = motivation_map[motive]
                segments.append({
                    "name": info["segment"],
                    "description": info["description"],
                    "size_indicator": f"{m.get('pct', 0)}% of competitor reviews",
                })
                actions.append(f"{info['segment']}: {info['strategy']}")

        # Frustration-driven segment
        frustration = next((e for e in emotions if e.get("emotion") == "Frustration"), None)
        if frustration and frustration.get("count", 0) >= 2:
            segments.append({
                "name": "Dissatisfied Switchers",
                "description": "Frustrated competitor customers actively seeking alternatives",
                "size_indicator": f"{frustration.get('pct', 0)}% express frustration",
            })
            actions.append("Dissatisfied Switchers: Run targeted ads to competitor product pages with 'better alternative' messaging")

        if not segments:
            segments.append({
                "name": "General Market",
                "description": "Broad consumer base in this product category",
                "size_indicator": "Insufficient data for segmentation",
            })
            actions.append("Conduct focused customer research before launch to identify primary segments")

        score = min(30 + len(segments) * 15, 90)

        return {
            "category": "👥 Target Audience",
            "category_key": "audience",
            "segments": segments,
            "description": (
                f"Identified {len(segments)} distinct buyer segments from competitor review analysis. "
                f"Each segment requires tailored messaging and channel strategy."
            ),
            "score": score,
            "confidence": "HIGH" if len(segments) >= 3 else "MEDIUM",
            "actions": actions,
        }

    def _timing_strategy(self, intel: dict) -> dict:
        """Market timing signals based on review trends and pricing."""
        products = intel.get("products", [])
        total_reviews = intel.get("total_reviews", 0)
        neg_ratio = intel["neg_ratio"]
        avg_rating = intel["market_snapshot"]["avg_rating"]

        # Check recent price trends
        price_declining = False
        price_rising = False
        for product in products[:5]:
            price_history = (
                self.db.query(PriceHistory)
                .filter(PriceHistory.product_id == product.id)
                .order_by(PriceHistory.captured_at.desc())
                .limit(5)
                .all()
            )
            if len(price_history) >= 2:
                latest = price_history[0].price
                oldest = price_history[-1].price
                if oldest and latest < oldest * 0.95:
                    price_declining = True
                elif oldest and latest > oldest * 1.05:
                    price_rising = True

        # Determine timing recommendation
        if neg_ratio > 30 and price_declining:
            timing = "LAUNCH NOW — WINDOW OPEN"
            description = (
                "Competitors are under pressure: declining prices combined with high negative sentiment. "
                "This is the optimal time to enter the market."
            )
            score = 95
            urgency = "HIGH"
        elif neg_ratio > 20:
            timing = "FAVORABLE — ACT SOON"
            description = (
                f"Moderate competitor weakness ({neg_ratio}% negative reviews). "
                f"Market conditions favor a new entrant within the next 1-2 months."
            )
            score = 75
            urgency = "MEDIUM"
        elif price_rising:
            timing = "PRICE OPPORTUNITY"
            description = (
                "Competitor prices are rising, creating room for a competitively priced entry. "
                "Launch before competitors stabilize pricing."
            )
            score = 70
            urgency = "MEDIUM"
        else:
            timing = "STRATEGIC PREPARATION"
            description = (
                "Market is stable with no immediate disruption signals. "
                "Use this time to perfect your product and build pre-launch buzz."
            )
            score = 50
            urgency = "LOW"

        actions = [
            f"Market timing assessment: {timing}",
            f"Current competitor landscape: {len(products)} products, avg rating {avg_rating}★",
        ]
        if urgency in ("HIGH", "MEDIUM"):
            actions.append("Prioritize speed-to-market over feature completeness")
            actions.append("Start pre-launch marketing campaigns immediately")
        else:
            actions.append("Focus on building a superior product before launch")
            actions.append("Build email waitlist and early-adopter community")

        return {
            "category": "📅 Launch Timing",
            "category_key": "timing",
            "timing_signal": timing,
            "urgency": urgency,
            "description": description,
            "score": score,
            "confidence": "HIGH" if total_reviews > 20 else "MEDIUM",
            "actions": actions,
        }

    # ─── STEP 4: Readiness score ─────────────────────────────────────────────

    def _calculate_readiness_score(self, intel: dict, recommendations: list) -> int:
        """Overall launch readiness score (0-100)."""
        scores = [r.get("score", 50) for r in recommendations]
        if not scores:
            return 50
        return round(sum(scores) / len(scores))

    # ─── Fallback: no competitor data found ──────────────────────────────────

    def _generate_no_data_strategy(self, keywords: list) -> dict:
        """Generate basic recommendations when no competitor data exists."""
        return {
            "keywords": " ".join(keywords),
            "keywords_parsed": keywords,
            "competitors_found": 0,
            "competitor_summary": [],
            "launch_readiness_score": 40,
            "recommendations": [
                {
                    "category": "📊 Data Collection Required",
                    "category_key": "data_needed",
                    "description": (
                        f"No existing competitor data found for keywords: {', '.join(keywords)}. "
                        f"Add competitor products first by scanning their URLs using the 'Track Product' feature."
                    ),
                    "score": 40,
                    "confidence": "LOW",
                    "actions": [
                        "Use 'Scan & Analyze' to add competitor products matching your keywords",
                        "Search Amazon/Flipkart for products related to your keywords",
                        "Add at least 3-5 competitors for meaningful strategic analysis",
                        "Re-run this analysis after adding competitor data",
                    ],
                }
            ],
            "market_snapshot": {},
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
