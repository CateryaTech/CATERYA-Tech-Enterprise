"""Ethics & QC Agent — dedicated review pass that decides approve/revise/reject.

This agent wraps EthicsEvaluator directly (rather than relying only on BaseAgent's
automatic gate) so it can act on the verdict: bump revision_count and hand control
back to the Supervisor, which will route to Corrector if needed.
"""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory


class EthicsQCAgent(BaseAgent):
    name = "ethics_qc"
    system_prompt = "You are the CTE Ethics & QC review agent."
    evaluate_output = False  # it IS the evaluator; no need to self-evaluate its own review text

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        artifacts = state.get("artifacts", [])
        if not artifacts:
            return {"_summary": "No artifact to review yet."}

        latest = artifacts[-1]
        score = self.ethics.evaluate(latest["content"], context=state.get("goal", ""))

        return {
            "trust_scores": [
                {
                    "agent": f"ethics_qc:{latest['agent']}",
                    "scores": score.scores,
                    "overall": score.overall,
                    "flags": score.flags,
                    "verdict": score.verdict,
                }
            ],
            "_summary": f"QC verdict on '{latest['kind']}': {score.verdict} (overall={score.overall:.1f})",
        }
