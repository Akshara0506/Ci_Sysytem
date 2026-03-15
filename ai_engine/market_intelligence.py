"""
🧠 Market Intelligence Engine — The Strategic AI Brain
Advanced analysis: competitor weakness detection, feature gap analysis,
customer voice intelligence, market opportunity scoring, and strategy generation.
"""

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from sqlalchemy import func
import re
import math

from core.database import Product, Review, PriceHistory, Insight, Alert, Recommendation, ProductMatch


# ═══════════════════════════════════════════════════════════════════════════════
# FEATURE-LEVEL SENTIMENT ANALYZER
# ═══════════════════════════════════════════════════════════════════════════════

FEATURE_KEYWORDS = {
    "Battery & Charging": ["battery", "charge", "charging", "power", "drain", "life", "mah"],
    "Build Quality": ["build", "quality", "durable", "material", "plastic", "metal", "premium", "sturdy", "fragile", "broke", "crack"],
    "Sound & Audio": ["sound", "audio", "bass", "treble", "volume", "noise", "cancellation", "mic", "microphone", "speaker"],
    "Comfort & Fit": ["comfort", "comfortable", "fit", "ear", "tight", "loose", "weight", "lightweight", "heavy", "padding"],
    "Performance": ["fast", "slow", "lag", "speed", "performance", "smooth", "responsive", "processor", "ram"],
    "Display & Screen": ["display", "screen", "resolution", "bright", "color", "oled", "amoled", "hdr"],
    "Camera": ["camera", "photo", "picture", "video", "zoom", "lens", "selfie", "portrait"],
    "Connectivity": ["bluetooth", "wifi", "connection", "pairing", "range", "signal", "disconnect", "latency"],
    "Value for Money": ["price", "value", "worth", "expensive", "cheap", "affordable", "overpriced", "money"],
    "Durability": ["durable", "lasted", "broke", "broken", "wear", "tear", "scratch", "waterproof", "water"],
    "Shipping & Packaging": ["shipping", "delivery", "package", "box", "arrived", "late", "damaged", "fast delivery"],
    "Customer Service": ["service", "support", "warranty", "refund", "return", "replacement", "response"],
}

# Simple positive/negative word sets for fast scoring
_POS = {"great", "excellent", "amazing", "awesome", "love", "perfect", "fantastic", "wonderful",
        "best", "good", "nice", "happy", "impressed", "reliable", "sturdy", "comfortable",
        "beautiful", "premium", "solid", "fast", "smooth", "crisp", "clear", "brilliant",
        "superb", "outstanding", "exceptional", "delighted", "recommend", "satisfied"}
_NEG = {"bad", "terrible", "awful", "worst", "hate", "poor", "broken", "cheap", "disappointing",
        "waste", "defective", "useless", "horrible", "slow", "cracked", "flimsy", "uncomfortable",
        "regret", "refund", "return", "died", "stopped", "loud", "overheating", "laggy", "glitch",
        "bug", "trash", "junk", "garbage", "pathetic", "fail", "failed", "worse"}


class FeatureSentimentAnalyzer:
    """Break down sentiment by product feature category."""

    def analyze(self, reviews):
        """Returns {feature: {positive, negative, neutral, score, mentions, sample_quotes}}"""
        results = {}
        for feature, keywords in FEATURE_KEYWORDS.items():
            pos = neg = neu = 0
            quotes = []
            for rev in reviews:
                text = (rev.review_text or "").lower()
                if not any(kw in text for kw in keywords):
                    continue
                # Quick sentiment for this review
                words = set(text.split())
                p = len(words & _POS)
                n = len(words & _NEG)
                if p > n:
                    pos += 1
                elif n > p:
                    neg += 1
                else:
                    neu += 1
                if len(quotes) < 3:
                    quotes.append(rev.review_text[:120])

            total = pos + neg + neu
            if total == 0:
                continue
            score = round((pos - neg) / total, 3)
            results[feature] = {
                "positive": pos, "negative": neg, "neutral": neu,
                "total": total, "score": score,
                "sentiment_pct": round(pos / total * 100),
                "quotes": quotes,
            }
        return results


# ═══════════════════════════════════════════════════════════════════════════════
# COMPETITOR WEAKNESS DETECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class WeaknessDetector:
    """Detects competitor vulnerabilities from review patterns."""

    def __init__(self, db):
        self.db = db

    def detect(self, product_id):
        weaknesses = []
        reviews = self.db.query(Review).filter(Review.product_id == product_id).all()
        product = self.db.query(Product).filter(Product.id == product_id).first()
        if not reviews or not product:
            return weaknesses

        neg_reviews = [r for r in reviews if r.sentiment_label == "NEGATIVE"]
        total = len(reviews)
        neg_pct = len(neg_reviews) / total * 100 if total else 0

        # 1. High negative ratio
        if neg_pct > 30:
            weaknesses.append({
                "type": "HIGH_NEGATIVITY",
                "severity": "HIGH",
                "signal": f"{neg_pct:.0f}% of reviews are negative ({len(neg_reviews)}/{total})",
                "why_it_matters": "A negative review ratio above 30% signals significant product quality issues. Dissatisfied customers are actively searching for alternatives.",
                "strategy": "Position your product as the reliable alternative. Emphasize quality guarantees in marketing copy.",
                "opportunity_score": min(int(neg_pct * 1.5), 100),
            })

        # 2. Feature-level weaknesses
        fsa = FeatureSentimentAnalyzer()
        feature_sent = fsa.analyze(reviews)
        for feature, data in feature_sent.items():
            if data["score"] < -0.3 and data["total"] >= 3:
                weaknesses.append({
                    "type": "FEATURE_WEAKNESS",
                    "severity": "HIGH" if data["score"] < -0.5 else "MEDIUM",
                    "signal": f"'{feature}' has {data['negative']} negative mentions (sentiment: {data['score']:.2f})",
                    "why_it_matters": f"Customers are actively complaining about {feature}. This is the #1 driver of negative reviews for this feature category.",
                    "strategy": f"Highlight your superior {feature.lower()} in product listings and ads. Use customer quotes as social proof.",
                    "opportunity_score": min(int(abs(data["score"]) * 100), 100),
                    "quotes": data.get("quotes", []),
                })

        # 3. Rating decline
        price_rows = self.db.query(PriceHistory).filter(
            PriceHistory.product_id == product_id
        ).order_by(PriceHistory.captured_at.desc()).limit(5).all()

        if len(price_rows) >= 2:
            latest = price_rows[0].price
            oldest = price_rows[-1].price
            if oldest and latest < oldest * 0.92:
                drop_pct = (1 - latest / oldest) * 100
                weaknesses.append({
                    "type": "PRICE_DROP",
                    "severity": "HIGH",
                    "signal": f"Price dropped {drop_pct:.1f}% (from {oldest:.2f} to {latest:.2f})",
                    "why_it_matters": "Rapid price reduction often indicates declining sales or an attempt to offset negative reviews. The competitor is in defensive mode.",
                    "strategy": "Maintain your current pricing to signal quality confidence. Alternatively, match the discount temporarily to capture price-sensitive buyers.",
                    "opportunity_score": min(int(drop_pct * 3), 100),
                })

        # 4. Complaint spikes
        complaint_freq = Counter()
        for r in neg_reviews:
            if r.extracted_complaints:
                for c in r.extracted_complaints.split(","):
                    c = c.strip()
                    if c:
                        complaint_freq[c] += 1
        for topic, count in complaint_freq.most_common(3):
            if count >= 3:
                weaknesses.append({
                    "type": "COMPLAINT_CLUSTER",
                    "severity": "MEDIUM",
                    "signal": f"'{topic}' appears in {count} negative reviews",
                    "why_it_matters": f"Repeated complaints about '{topic}' mean this is a systemic product issue, not an isolated incident. Customers may actively search for alternatives.",
                    "strategy": f"Create content addressing '{topic}' — comparison posts, videos showing your product's {topic} superiority.",
                    "opportunity_score": min(count * 15, 100),
                })

        weaknesses.sort(key=lambda w: w["opportunity_score"], reverse=True)
        return weaknesses


# ═══════════════════════════════════════════════════════════════════════════════
# FEATURE GAP ANALYZER
# ═══════════════════════════════════════════════════════════════════════════════

class FeatureGapAnalyzer:
    """Compares customer expectations vs competitor delivery."""

    EXPECTATION_SIGNALS = {
        "wish", "hope", "want", "need", "should", "could", "expected",
        "would be nice", "missing", "lacks", "no option", "doesn't have",
        "if only", "why not", "improve", "add", "update",
    }

    def analyze(self, reviews):
        gaps = []
        expectation_texts = []

        for rev in reviews:
            text = (rev.review_text or "").lower()
            if any(sig in text for sig in self.EXPECTATION_SIGNALS):
                expectation_texts.append(rev.review_text)

                # Match to features
                for feature, keywords in FEATURE_KEYWORDS.items():
                    if any(kw in text for kw in keywords):
                        gaps.append(feature)

        gap_freq = Counter(gaps)
        results = []
        for feature, count in gap_freq.most_common(8):
            results.append({
                "feature": feature,
                "gap_mentions": count,
                "gap_score": min(count * 20, 100),
                "insight": f"Customers express unmet expectations around '{feature}' ({count} mentions).",
                "why_it_matters": f"Customers are telling you exactly what they want. '{feature}' improvements would directly address {count} frustrated buyers.",
                "recommendation": f"Prioritize {feature.lower()} in product development and highlight it in marketing to capture this demand.",
            })

        return results


# ═══════════════════════════════════════════════════════════════════════════════
# CUSTOMER VOICE INTELLIGENCE
# ═══════════════════════════════════════════════════════════════════════════════

class CustomerVoiceAnalyzer:
    """Deep language pattern analysis for emotional drivers and hidden frustrations."""

    EMOTION_PATTERNS = {
        "Frustration": ["frustrated", "annoying", "annoyed", "irritating", "ridiculous", "unacceptable", "tired of", "fed up", "sick of"],
        "Delight": ["love", "amazing", "impressed", "delighted", "blown away", "exceeded", "pleasantly surprised", "thrilled"],
        "Disappointment": ["disappointed", "let down", "expected more", "not worth", "waste of money", "overrated", "underwhelmed"],
        "Trust Issues": ["fake", "scam", "fraud", "misleading", "not as described", "different from", "false advertising", "deceptive"],
        "Urgency": ["immediately", "right away", "as soon as", "urgent", "asap", "critical", "need now"],
        "Loyalty": ["again", "repurchase", "loyal", "always buy", "switched from", "never going back", "fan for life", "recommend to everyone"],
    }

    MOTIVATION_PATTERNS = {
        "Gift Purchase": ["gift", "present", "birthday", "christmas", "for my", "gave it to"],
        "Replacement": ["replace", "replacement", "old one broke", "upgrade from", "switched from"],
        "First-Time Buyer": ["first time", "never tried", "new to", "just got", "finally bought"],
        "Brand Loyalty": ["always buy", "loyal", "fan of", "love this brand"],
        "Price-Driven": ["on sale", "deal", "discount", "cheap", "affordable", "budget"],
        "Research-Driven": ["compared", "after research", "reviews said", "watched videos", "read about"],
    }

    def analyze(self, reviews):
        emotions = defaultdict(int)
        motivations = defaultdict(int)
        emotion_quotes = defaultdict(list)

        for rev in reviews:
            text = (rev.review_text or "").lower()
            for emotion, patterns in self.EMOTION_PATTERNS.items():
                if any(p in text for p in patterns):
                    emotions[emotion] += 1
                    if len(emotion_quotes[emotion]) < 2:
                        emotion_quotes[emotion].append(rev.review_text[:150])

            for motive, patterns in self.MOTIVATION_PATTERNS.items():
                if any(p in text for p in patterns):
                    motivations[motive] += 1

        total = len(reviews) or 1
        emotion_results = [
            {
                "emotion": k, "count": v, "pct": round(v / total * 100, 1),
                "quotes": emotion_quotes.get(k, []),
                "why_it_matters": self._emotion_insight(k, v, total),
            }
            for k, v in sorted(emotions.items(), key=lambda x: -x[1])
        ]
        motivation_results = [
            {"motivation": k, "count": v, "pct": round(v / total * 100, 1)}
            for k, v in sorted(motivations.items(), key=lambda x: -x[1])
        ]
        return {"emotions": emotion_results, "motivations": motivation_results}

    @staticmethod
    def _emotion_insight(emotion, count, total):
        pct = round(count / total * 100, 1)
        insights = {
            "Frustration": f"{pct}% express frustration — these are customers on the verge of switching brands. Target them with reliability messaging.",
            "Delight": f"{pct}% express delight — leverage these as testimonial sources and referral program candidates.",
            "Disappointment": f"{pct}% feel let down — expectations were set too high. Competitor may face returns and negative word-of-mouth.",
            "Trust Issues": f"{pct}% question authenticity — this signals a major brand trust crisis. Position yourself as the transparent alternative.",
            "Urgency": f"{pct}% show urgency in purchasing — these are high-intent buyers. Fast delivery messaging would resonate.",
            "Loyalty": f"{pct}% show brand loyalty — this is the competitor's strongest asset. Harder to convert but high-value targets.",
        }
        return insights.get(emotion, f"{pct}% of reviews show this pattern.")


# ═══════════════════════════════════════════════════════════════════════════════
# MARKET OPPORTUNITY DETECTOR
# ═══════════════════════════════════════════════════════════════════════════════

class OpportunityDetector:
    """Identifies business opportunities from market signals."""

    def detect(self, weaknesses, feature_gaps, customer_voice, b2b_strategy=None, b2c_comparison=None, product=None):
        opportunities = []

        # From weaknesses
        for w in weaknesses:
            if w["opportunity_score"] >= 50:
                opportunities.append({
                    "title": f"Exploit {w['type'].replace('_', ' ').title()}",
                    "score": w["opportunity_score"],
                    "source": "Competitor Weakness",
                    "description": w["signal"],
                    "strategy": w["strategy"],
                    "why_it_matters": w["why_it_matters"],
                    "priority": "HIGH" if w["opportunity_score"] >= 70 else "MEDIUM",
                })

        # From feature gaps
        for gap in feature_gaps:
            if gap["gap_score"] >= 40:
                opportunities.append({
                    "title": f"Fill {gap['feature']} Gap",
                    "score": gap["gap_score"],
                    "source": "Unmet Customer Need",
                    "description": gap["insight"],
                    "strategy": gap["recommendation"],
                    "why_it_matters": gap["why_it_matters"],
                    "priority": "HIGH" if gap["gap_score"] >= 60 else "MEDIUM",
                })

        # From customer voice
        if customer_voice and customer_voice.get("emotions"):
            for emo in customer_voice["emotions"]:
                if emo["emotion"] in ("Frustration", "Disappointment", "Trust Issues") and emo["count"] >= 3:
                    opportunities.append({
                        "title": f"Capture {emo['emotion']} Segment",
                        "score": min(emo["count"] * 12, 100),
                        "source": "Customer Emotion",
                        "description": f"{emo['count']} customers express {emo['emotion'].lower()}.",
                        "strategy": emo["why_it_matters"],
                        "why_it_matters": f"Emotionally dissatisfied customers are the easiest to convert — they're already searching for alternatives.",
                        "priority": "HIGH" if emo["count"] >= 5 else "MEDIUM",
                    })

        # From B2B Strategy
        if b2b_strategy:
            roi = b2b_strategy.potential_roi
            if roi > 2.0:
                score = min(int(roi * 10), 100)
                opportunities.append({
                    "title": f"B2B Optimization ({b2b_strategy.strategy_type.title()})",
                    "score": score,
                    "source": "B2B Pricing Strategy",
                    "description": f"Expected ROI jump of {roi}%. {b2b_strategy.rationale}",
                    "strategy": f"Adjust B2B volume pricing to {b2b_strategy.recommended_price} considering current {b2b_strategy.demand_level.title()} demand.",
                    "why_it_matters": "Strategic B2B pricing optimization actively captures margin being left on the table.",
                    "priority": "HIGH" if score >= 60 else "MEDIUM",
                })

        # From B2C Price Comparison
        if b2c_comparison and product:
            min_price = b2c_comparison.get("min_price", product.price)
            avg_price = b2c_comparison.get("average_price", product.price)
            our_price = product.price
            
            if our_price > avg_price * 1.05 and avg_price > 0:
                diff_pct = ((our_price - avg_price) / avg_price) * 100
                score = min(int(diff_pct * 2), 100)
                opportunities.append({
                    "title": "B2C Price Gap Warning",
                    "score": score,
                    "source": "B2C Market Context",
                    "description": f"Product is priced {diff_pct:.1f}% above the market average.",
                    "strategy": "Launch B2C promotional discounts or heavily emphasize premium B2C value.",
                    "why_it_matters": "B2C buyers constantly cross-shop. A major price gap without differentiation loses mass market sales.",
                    "priority": "HIGH" if score >= 70 else "MEDIUM",
                })
            elif our_price <= min_price * 1.02 and min_price > 0:
                opportunities.append({
                    "title": "B2C Price Leadership",
                    "score": 85,
                    "source": "B2C Market Context",
                    "description": "Product offers the most competitive B2C price across tracked platforms.",
                    "strategy": "Run targeted 'Best Price Guarantee' ad campaigns focused on deal-seeking demographic.",
                    "why_it_matters": "Price leadership in B2C is the strongest immediate conversion trigger.",
                    "priority": "HIGH",
                })

        opportunities.sort(key=lambda o: o["score"], reverse=True)
        return opportunities


# ═══════════════════════════════════════════════════════════════════════════════
# STRATEGY RECOMMENDATION ENGINE (Advanced)
# ═══════════════════════════════════════════════════════════════════════════════

class StrategyEngine:
    """Generates advanced strategic recommendations."""

    def generate(self, product, weaknesses, feature_gaps, opportunities, feature_sentiment):
        strategies = []

        # Pricing strategy
        price_weakness = [w for w in weaknesses if w["type"] == "PRICE_DROP"]
        if price_weakness:
            strategies.append({
                "category": "💰 Pricing Strategy",
                "recommendation": "Maintain premium pricing while competitor discounts signal quality issues.",
                "rationale": price_weakness[0]["signal"],
                "confidence": "HIGH",
                "why_it_matters": "Price cuts after negative reviews = desperate move. Your price stability signals confidence.",
            })

        # Product positioning
        strong_features = [f for f, d in (feature_sentiment or {}).items() if d.get("score", 0) > 0.3]
        weak_competitor_features = [w["signal"] for w in weaknesses if w["type"] == "FEATURE_WEAKNESS"]
        if strong_features or weak_competitor_features:
            strategies.append({
                "category": "🎯 Product Positioning",
                "recommendation": f"Position around: {', '.join(strong_features[:3]) if strong_features else 'quality and reliability'}.",
                "rationale": f"Competitor struggles with: {'; '.join(weak_competitor_features[:2])}" if weak_competitor_features else "Build on your existing strengths.",
                "confidence": "HIGH" if weak_competitor_features else "MEDIUM",
                "why_it_matters": "Aligning marketing with competitor weaknesses is the most cost-effective growth strategy.",
            })

        # Marketing message
        if feature_gaps:
            top_gap = feature_gaps[0]
            strategies.append({
                "category": "📢 Marketing Message",
                "recommendation": f"Lead with '{top_gap['feature']}' in all ad copy and product descriptions.",
                "rationale": f"{top_gap['gap_mentions']} customers want better {top_gap['feature'].lower()} but competitors fail to deliver.",
                "confidence": "HIGH",
                "why_it_matters": "Customer language reveals exactly what messaging will resonate. Use their own words in your copy.",
            })

        # Feature improvement
        if feature_gaps and len(feature_gaps) > 1:
            strategies.append({
                "category": "🔧 Product Improvement",
                "recommendation": f"Priority R&D: {', '.join(g['feature'] for g in feature_gaps[:3])}.",
                "rationale": "These features have the highest unmet-demand signal from customer reviews.",
                "confidence": "MEDIUM",
                "why_it_matters": "Investing in features customers explicitly request has the highest ROI in product development.",
            })

        # Opportunity capture
        high_opps = [o for o in opportunities if o["priority"] == "HIGH"]
        if high_opps:
            strategies.append({
                "category": "🚀 Opportunity Capture",
                "recommendation": f"Immediate action: {high_opps[0]['title']} (Score: {high_opps[0]['score']}/100).",
                "rationale": high_opps[0]["description"],
                "confidence": "HIGH",
                "why_it_matters": "High-score opportunities represent immediate revenue potential with low competition resistance.",
            })

        return strategies


# ═══════════════════════════════════════════════════════════════════════════════
# MASTER INTELLIGENCE ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════════════════

class IntelligenceOrchestrator:
    """Runs the full intelligence pipeline and returns a comprehensive report."""

    def __init__(self, db):
        self.db = db

    def run(self, product_id):
        product = self.db.query(Product).filter(Product.id == product_id).first()
        reviews = self.db.query(Review).filter(Review.product_id == product_id).all()
        if not product:
            return {"error": "Product not found"}

        # Feature-level sentiment
        fsa = FeatureSentimentAnalyzer()
        feature_sentiment = fsa.analyze(reviews)

        # Competitor weaknesses
        wd = WeaknessDetector(self.db)
        weaknesses = wd.detect(product_id)

        # Feature gaps
        fga = FeatureGapAnalyzer()
        feature_gaps = fga.analyze(reviews)

        # Customer voice
        cva = CustomerVoiceAnalyzer()
        customer_voice = cva.analyze(reviews)

        # B2B & B2C Insights
        from ai_engine.pricing_strategy import PricingStrategyEngine
        from ai_engine.price_comparison import PriceComparisonEngine
        
        pse = PricingStrategyEngine(self.db)
        b2b_strategy = pse.generate_strategy(product_id)
        
        pce = PriceComparisonEngine(self.db)
        match = self.db.query(ProductMatch).filter(ProductMatch.product_id == product_id).first()
        b2c_comparison = None
        if match and match.catalog_id:
            b2c_comparison = pce.compare_by_catalog(match.catalog_id)

        # Opportunities
        od = OpportunityDetector()
        opportunities = od.detect(weaknesses, feature_gaps, customer_voice, b2b_strategy, b2c_comparison, product)

        # Strategies
        se = StrategyEngine()
        strategies = se.generate(product, weaknesses, feature_gaps, opportunities, feature_sentiment)

        # Overall market opportunity score
        opp_scores = [o["score"] for o in opportunities]
        overall_score = round(sum(opp_scores) / len(opp_scores)) if opp_scores else 0

        return {
            "product_id": product_id,
            "product_title": product.title,
            "product_price": product.price,
            "product_rating": product.rating,
            "product_currency": product.currency or "USD",
            "total_reviews": len(reviews),
            "overall_opportunity_score": overall_score,
            "feature_sentiment": feature_sentiment,
            "weaknesses": weaknesses,
            "feature_gaps": feature_gaps,
            "customer_voice": customer_voice,
            "opportunities": opportunities,
            "strategies": strategies,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
