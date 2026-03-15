import re
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation


class NLPEngine:
    """All heavy models are lazy-loaded on first use to keep API startup fast."""

    def __init__(self):
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self._nlp = None
        self._kw_model = None
        self._summarizer = None
        self._summarizer_loaded = False

        # Predefined complaint categories for heuristic matching
        self.complaint_keywords = {
            "battery": ["battery", "charge", "power", "drain", "life"],
            "durability": ["broke", "cheap", "fragile", "shatter", "crack", "material", "plastic"],
            "shipping": ["late", "delay", "shipping", "delivery", "arrived", "box", "package"],
            "customer_service": ["support", "service", "rude", "refund", "return", "warranty"],
            "performance": ["slow", "lag", "crash", "freeze", "bug", "glitch", "heat"],
            "sizing": ["size", "fit", "tight", "loose", "small", "big", "large"],
            "value": ["expensive", "overpriced", "not worth", "waste", "money"],
            "design": ["ugly", "look", "color", "design", "aesthetic", "style"],
        }

    # ── Lazy accessors ──────────────────────────────────────────────────────

    @property
    def nlp(self):
        if self._nlp is None:
            import spacy
            try:
                self._nlp = spacy.load("en_core_web_sm")
            except OSError:
                import subprocess, sys
                subprocess.run([sys.executable, "-m", "spacy", "download", "en_core_web_sm"], check=False)
                self._nlp = spacy.load("en_core_web_sm")
        return self._nlp

    @property
    def kw_model(self):
        if self._kw_model is None:
            from keybert import KeyBERT
            self._kw_model = KeyBERT()
        return self._kw_model

    @property
    def summarizer(self):
        if not self._summarizer_loaded:
            self._summarizer_loaded = True
            try:
                import os
                os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
                from transformers import pipeline as hf_pipeline
                self._summarizer = hf_pipeline(
                    "summarization",
                    model="sshleifer/distilbart-cnn-12-6",
                    framework="pt",
                )
            except Exception:
                self._summarizer = None
        return self._summarizer

    def analyze_sentiment(self, text):
        """Returns compound score and label: POSITIVE, NEGATIVE, NEUTRAL"""
        text = text or ""
        scores = self.sentiment_analyzer.polarity_scores(text)
        compound = scores['compound']
        
        if compound >= 0.05:
            label = "POSITIVE"
        elif compound <= -0.05:
            label = "NEGATIVE"
        else:
            label = "NEUTRAL"
            
        return compound, label

    def extract_keywords_keybert(self, text, top_n=3):
        """Extract top keywords using KeyBERT"""
        text = (text or "").strip()
        if not text:
            return []
        try:
            keywords = self.kw_model.extract_keywords(
                text,
                keyphrase_ngram_range=(1, 2),
                stop_words='english',
                top_n=top_n,
            )
            return [kw[0] for kw in keywords]
        except Exception:
            return []

    def extract_topics_lda(self, texts, n_topics=4, top_n=5):
        """Extract topic keywords using LDA for a batch of texts"""
        if not texts:
            return []

        cleaned = [(t or "").strip() for t in texts if (t or "").strip()]
        if not cleaned:
            return []

        vectorizer = CountVectorizer(stop_words='english', max_features=2000)
        try:
            doc_term = vectorizer.fit_transform(cleaned)
        except ValueError:
            # Happens when all documents reduce to stopwords/empty vocabulary.
            return []
        lda = LatentDirichletAllocation(n_components=n_topics, random_state=42)
        lda.fit(doc_term)

        feature_names = vectorizer.get_feature_names_out()
        topics = []
        for topic in lda.components_:
            top_indices = topic.argsort()[-top_n:][::-1]
            topics.append([feature_names[i] for i in top_indices])
        return topics

    def extract_complaints(self, text):
        """Identify complaints by matching heuristics or NLP extraction"""
        text_lower = (text or "").lower()
        found_complaints = set()
        
        for category, kws in self.complaint_keywords.items():
            if any(kw in text_lower for kw in kws):
                found_complaints.add(category)
                
        return list(found_complaints)

    def summarize_reviews(self, reviews, max_chars=1200):
        """Summarize a list of reviews with an optional transformer pipeline"""
        if not reviews:
            return ""

        joined = " ".join(r.strip() for r in reviews if r).strip()
        if not joined:
            return ""

        if len(joined) > max_chars:
            joined = joined[:max_chars]

        if self.summarizer:
            try:
                # Transformer crashes if input is shorter than min_length
                if len(joined.split()) >= 40:
                    summary = self.summarizer(joined, max_length=120, min_length=40, do_sample=False)
                    if summary and isinstance(summary, list):
                        return summary[0].get("summary_text", "")
            except Exception:
                pass

        sentences = re.split(r'(?<=[.!?])\s+', joined)
        return " ".join(sentences[:3]).strip()
        
    def process_review(self, text):
        text = text or ""
        score, label = self.analyze_sentiment(text)
        complaints = []
        
        if label == "NEGATIVE":
            complaints = self.extract_complaints(text)
            
            # If no generic complaint found, use KeyBERT to find the specific issue
            if not complaints:
                top_kws = self.extract_keywords_keybert(text, top_n=2)
                complaints.extend(top_kws)
                
        return {
            "sentiment_score": score,
            "sentiment_label": label,
            "extracted_complaints": ",".join(complaints)
        }

# Singleton instance for the app
nlp_engine = NLPEngine()
