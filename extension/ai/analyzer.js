/**
 * Local AI Analyzer – runs entirely in the browser, ~2ms per review.
 * Provides instant sentiment analysis, complaint detection, and persona matching.
 */

const LocalAnalyzer = (() => {

  // ── VADER-like sentiment word lists ────────────────────────────────────
  const POS_WORDS = new Set([
    "great", "excellent", "amazing", "awesome", "love", "perfect", "fantastic",
    "wonderful", "best", "good", "nice", "happy", "recommend", "satisfied",
    "impressed", "reliable", "sturdy", "comfortable", "beautiful", "premium",
    "durable", "solid", "fast", "smooth", "crisp", "clear", "brilliant",
    "superb", "outstanding", "phenomenal", "exceptional", "delighted"
  ]);

  const NEG_WORDS = new Set([
    "bad", "terrible", "awful", "worst", "hate", "poor", "broken", "cheap",
    "disappointing", "waste", "defective", "useless", "horrible", "slow",
    "cracked", "flimsy", "uncomfortable", "regret", "refund", "return",
    "died", "stopped", "loud", "overheating", "laggy", "glitch", "bug",
    "scam", "fake", "fraud", "trash", "junk", "garbage", "pathetic"
  ]);

  const BOOST = new Set(["very", "really", "extremely", "absolutely", "totally", "highly"]);
  const NEGATE = new Set(["not", "no", "never", "dont", "doesn't", "didn't", "wasn't", "isn't", "hardly"]);

  // ── Complaint categories ───────────────────────────────────────────────
  const COMPLAINT_MAP = {
    "Battery & Power": ["battery", "charge", "power", "drain", "life", "died", "charging"],
    "Durability": ["broke", "broken", "cheap", "fragile", "crack", "material", "plastic", "flimsy"],
    "Shipping & Delivery": ["late", "delay", "shipping", "delivery", "arrived", "box", "package", "damaged"],
    "Customer Service": ["support", "service", "rude", "refund", "return", "warranty", "replacement"],
    "Performance": ["slow", "lag", "crash", "freeze", "bug", "glitch", "heat", "overheat"],
    "Fit & Sizing": ["size", "fit", "tight", "loose", "small", "big", "large"],
    "Value for Money": ["expensive", "overpriced", "not worth", "waste", "money", "rip off"],
    "Sound & Audio": ["sound", "noise", "volume", "loud", "quiet", "bass", "mic", "microphone"],
  };

  // ── Persona keywords ──────────────────────────────────────────────────
  const PERSONA_MAP = {
    "Budget Shopper": ["cheap", "price", "value", "affordable", "deal", "discount", "save", "money"],
    "Quality Seeker": ["premium", "quality", "durable", "build", "material", "worth", "excellent"],
    "Tech Enthusiast": ["feature", "spec", "battery", "processor", "performance", "speed", "tech"],
    "Gift Buyer": ["gift", "present", "birthday", "christmas", "gave", "surprise"],
    "Professional User": ["work", "office", "professional", "business", "productivity"],
  };

  // ── Core sentiment function (~2ms per call) ────────────────────────────
  function analyzeSentiment(text) {
    const words = text.toLowerCase().replace(/[^\w\s]/g, "").split(/\s+/);
    let score = 0;
    let negated = false;

    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      if (NEGATE.has(w)) { negated = true; continue; }

      let val = 0;
      if (POS_WORDS.has(w)) val = 1;
      else if (NEG_WORDS.has(w)) val = -1;

      // Boost previous modifier
      if (val !== 0 && i > 0 && BOOST.has(words[i - 1])) val *= 1.5;
      // Negate
      if (negated) { val *= -1; negated = false; }

      score += val;
    }

    // Normalize to [-1, 1]
    const norm = Math.max(Math.min(score / Math.max(words.length * 0.1, 1), 1), -1);
    const label = norm > 0.05 ? "POSITIVE" : norm < -0.05 ? "NEGATIVE" : "NEUTRAL";
    return { score: Math.round(norm * 1000) / 1000, label };
  }

  // ── Complaint detection ────────────────────────────────────────────────
  function detectComplaints(text) {
    const lower = text.toLowerCase();
    const found = {};
    for (const [category, keywords] of Object.entries(COMPLAINT_MAP)) {
      for (const kw of keywords) {
        if (lower.includes(kw)) {
          found[category] = (found[category] || 0) + 1;
        }
      }
    }
    return found;
  }

  // ── Persona detection ─────────────────────────────────────────────────
  function detectPersona(text) {
    const lower = text.toLowerCase();
    const scores = {};
    for (const [persona, keywords] of Object.entries(PERSONA_MAP)) {
      for (const kw of keywords) {
        if (lower.includes(kw)) scores[persona] = (scores[persona] || 0) + 1;
      }
    }
    return scores;
  }

  // ── Batch analysis for all reviews ─────────────────────────────────────
  function analyzeReviews(reviews) {
    const sentimentDist = { POSITIVE: 0, NEGATIVE: 0, NEUTRAL: 0 };
    const allComplaints = {};
    const allPersonas = {};
    const analyzed = [];

    for (const rev of reviews) {
      const sent = analyzeSentiment(rev.text);
      sentimentDist[sent.label]++;

      const comps = detectComplaints(rev.text);
      for (const [k, v] of Object.entries(comps)) {
        allComplaints[k] = (allComplaints[k] || 0) + v;
      }

      const pers = detectPersona(rev.text);
      for (const [k, v] of Object.entries(pers)) {
        allPersonas[k] = (allPersonas[k] || 0) + v;
      }

      analyzed.push({ text: rev.text.slice(0, 100), rating: rev.rating, ...sent });
    }

    // Sort complaints by frequency
    const sortedComplaints = Object.entries(allComplaints)
      .sort((a, b) => b[1] - a[1])
      .map(([topic, count]) => ({ topic, count }));

    const sortedPersonas = Object.entries(allPersonas)
      .sort((a, b) => b[1] - a[1])
      .map(([persona, count]) => ({ persona, count }));

    return { sentimentDist, complaints: sortedComplaints, personas: sortedPersonas, reviews: analyzed };
  }

  // ── Generate quick insights ────────────────────────────────────────────
  function generateInsights(product, analysis) {
    const insights = [];
    const { sentimentDist, complaints } = analysis;
    const total = sentimentDist.POSITIVE + sentimentDist.NEGATIVE + sentimentDist.NEUTRAL || 1;
    const negPct = (sentimentDist.NEGATIVE / total * 100).toFixed(0);

    if (sentimentDist.NEGATIVE > sentimentDist.POSITIVE) {
      insights.push({
        type: "WARNING",
        text: `${negPct}% of reviews are negative — significant quality concerns detected.`,
        action: "Investigate top complaints before purchasing or competing."
      });
    }

    if (complaints.length > 0) {
      const top = complaints[0];
      insights.push({
        type: "COMPLAINT",
        text: `Most common issue: "${top.topic}" (${top.count} mentions).`,
        action: `If you're a seller, highlight your superior ${top.topic.toLowerCase()} in marketing.`
      });
    }

    if (product.rating && product.rating < 3.5) {
      insights.push({
        type: "OPPORTUNITY",
        text: `Low rating (${product.rating}/5) makes this a vulnerable competitor.`,
        action: "Position your product as a higher-quality alternative."
      });
    }

    if (product.price && product.price > 0) {
      insights.push({
        type: "PRICE",
        text: `Current price: ${product.currency === "INR" ? "₹" : "$"}${product.price.toFixed(2)}`,
        action: "Track this price over time to detect discount strategies."
      });
    }

    return insights;
  }

  return { analyzeSentiment, detectComplaints, detectPersona, analyzeReviews, generateInsights };
})();

// Make it accessible to content.js
if (typeof window !== "undefined") {
  window.__CI_Analyzer = LocalAnalyzer;
}

