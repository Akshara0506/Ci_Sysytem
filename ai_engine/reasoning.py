"""
🧠 Strategic Reasoning Engine
Autonomous rule-based reasoning engine for strategic decision-making.
Combines insights, recommendations, and market intelligence into actionable strategies.
"""
from datetime import datetime, timezone
from core.database import Product, Review, Insight, Alert, Recommendation
from ai_engine.insight_engine import AgentOrchestrator, TrendAnalyzer
from ai_engine.market_intelligence import IntelligenceOrchestrator
from core.logging_config import logger_ai


class StrategicReasoningEngine:
    """
    Autonomous reasoning engine that:
    1. Analyzes all products and competitors
    2. Identifies strategic opportunities
    3. Generates executable recommendations
    4. Ranks by priority and ROI
    """

    def __init__(self, db_session):
        self.db = db_session
        self.agent = AgentOrchestrator(db_session)
        self.trends = TrendAnalyzer(db_session)

    def evaluate_all_products(self):
        """Run full intelligence analysis on all products."""
        logger_ai.info("Starting strategic evaluation of all products")
        products = self.db.query(Product).all()
        
        if not products:
            logger_ai.warning("No products found for evaluation")
            return {"error": "No products to evaluate", "results": []}
        
        results = []
        for product in products:
            logger_ai.info(f"Evaluating product: {product.title}")
            try:
                # Run agent orchestrator
                agent_result = self.agent.run_for_product(product.id)
                
                # Get market intelligence
                intel_orch = IntelligenceOrchestrator(self.db)
                intel = intel_orch.run(product.id)
                
                # Combine results
                evaluation = {
                    "product_id": product.id,
                    "product_title": product.title,
                    "platform": product.platform,
                    "insights_generated": len(agent_result.get("insights", [])),
                    "recommendations_generated": len(agent_result.get("recommendations", [])),
                    "alerts_generated": len(agent_result.get("alerts", [])),
                    "opportunity_score": intel.get("overall_opportunity_score", 0),
                    "top_weakness": intel.get("weaknesses", [{}])[0].get("type", "NONE"),
                    "top_opportunity": intel.get("opportunities", [{}])[0].get("title", "NONE"),
                    "best_strategy": intel.get("strategies", [{}])[0].get("recommendation", "MAINTAIN"),
                }
                results.append(evaluation)
                logger_ai.info(f"Evaluation complete for {product.title}: Score={evaluation['opportunity_score']}")
                
            except Exception as e:
                logger_ai.error(f"Error evaluating product {product.id}: {str(e)}")
                results.append({
                    "product_id": product.id,
                    "product_title": product.title,
                    "error": str(e)
                })
        
        # Sort by opportunity score
        results_sorted = sorted(
            [r for r in results if "opportunity_score" in r],
            key=lambda x: x["opportunity_score"],
            reverse=True
        )
        
        logger_ai.info(f"Strategic evaluation complete. Top product: {results_sorted[0]['product_title'] if results_sorted else 'N/A'}")
        
        return {
            "evaluated_count": len([r for r in results if "opportunity_score" in r]),
            "results": results_sorted,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    def generate_strategic_priorities(self, max_results: int = 10):
        """Generate prioritized list of strategic actions."""
        logger_ai.info("Generating strategic priorities")
        
        all_alerts = self.db.query(Alert).order_by(Alert.created_at.desc()).all()
        all_recommendations = self.db.query(Recommendation).order_by(Recommendation.created_at.desc()).all()
        
        # Build action items
        actions = []
        
        for alert in all_alerts[:50]:  # Recent alerts
            actions.append({
                "type": "ALERT",
                "priority": "HIGH" if alert.severity == "HIGH" else "MEDIUM" if alert.severity == "MEDIUM" else "LOW",
                "product_id": alert.product_id,
                "action": alert.message,
                "created_at": alert.created_at.isoformat(),
            })
        
        for rec in all_recommendations[:50]:  # Recent recommendations
            actions.append({
                "type": "RECOMMENDATION",
                "priority": "HIGH",
                "product_id": rec.product_id,
                "action": rec.recommendation_text,
                "rationale": rec.rationale,
                "created_at": rec.created_at.isoformat(),
            })
        
        # Sort by priority
        priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        actions.sort(key=lambda x: (priority_order.get(x["priority"], 3), x["created_at"]), reverse=True)
        
        logger_ai.info(f"Generated {len(actions[:max_results])} strategic priorities")
        
        return {
            "total_actions": len(actions),
            "top_actions": actions[:max_results],
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    def run_all(self):
        """Run complete strategic reasoning cycle."""
        logger_ai.info("Running complete strategic reasoning cycle")
        return {
            "evaluations": self.evaluate_all_products(),
            "priorities": self.generate_strategic_priorities(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


class ReasoningEngine:
    """Simplified interface to StrategicReasoningEngine."""
    
    def __init__(self, db_session):
        self.db = db_session
        self.strategic_engine = StrategicReasoningEngine(db_session)

    def evaluate_all_products(self):
        """Evaluate all products using strategic reasoning."""
        return self.strategic_engine.evaluate_all_products()

    def run_all(self):
        """Run all reasoning tasks."""
        return self.strategic_engine.run_all()

