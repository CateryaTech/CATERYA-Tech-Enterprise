"""Oversight & Performance Evaluator Agent — final run summary, audit rollup, and self-improvement signal."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

OVERSIGHT_SYSTEM = """You are the CTE Oversight & Performance Evaluator Agent. Given the full
run history (route taken, trust scores, revisions, cost), write a concise executive summary:
what was produced, overall trustworthiness, remaining risks/open questions, and one concrete
suggestion for how the pipeline (prompts/routing) could improve next time. This feeds the
Self-Improvement Loop.
"""


class OversightAgent(BaseAgent):
    name = "oversight"
    system_prompt = OVERSIGHT_SYSTEM
    evaluate_output = False

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        scores = state.get("trust_scores", [])
        avg_trust = sum(s["overall"] for s in scores) / len(scores) if scores else 0.0
        prompt = (
            f"GOAL: {state.get('goal')}\n"
            f"ROUTE HISTORY: {state.get('route_history', [])}\n"
            f"NUM ARTIFACTS: {len(state.get('artifacts', []))}\n"
            f"REVISIONS: {state.get('revision_count', 0)}\n"
            f"AVERAGE TRUST SCORE: {avg_trust:.1f}\n"
            f"COST SO FAR (USD): {state.get('total_cost_usd', 0.0):.4f}\n\n"
            "Write the executive summary now."
        )
        summary = self.ask(prompt, max_tokens=700, temperature=0.3)
        if memory:
            memory.add(summary, metadata={"kind": "oversight_summary"})

        return {
            "final_report": summary,
            "next_agent": "end",
            "_summary": "Final oversight report generated; workflow ready to end.",
        }
