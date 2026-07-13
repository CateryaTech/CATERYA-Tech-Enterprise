"""Corrector Agent — rewrites the most recent artifact to address ethics_qc's flags."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

CORRECTOR_SYSTEM = """You are the CTE Corrector Agent. You receive a flawed artifact and the
specific concerns raised about it. Rewrite the artifact to genuinely fix those concerns —
do not just reword the surface; address the substance. Output only the corrected artifact.
"""


class CorrectorAgent(BaseAgent):
    name = "corrector"
    system_prompt = CORRECTOR_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        artifacts = state.get("artifacts", [])
        scores = state.get("trust_scores", [])
        if not artifacts or not scores:
            return {"_summary": "Nothing to correct."}

        latest_artifact = artifacts[-1]
        latest_score = scores[-1]
        prompt = (
            f"ORIGINAL ARTIFACT ({latest_artifact['kind']}):\n{latest_artifact['content'][:3500]}\n\n"
            f"CONCERNS RAISED: flags={latest_score.get('flags')} scores={latest_score.get('scores')}\n\n"
            "Produce the corrected version now."
        )
        corrected = self.ask(prompt, max_tokens=2000, temperature=0.3)
        if memory:
            memory.add(corrected, metadata={"kind": f"{latest_artifact['kind']}_corrected"})

        return {
            "artifacts": [{"agent": self.name, "kind": latest_artifact["kind"], "content": corrected}],
            "revision_count": state.get("revision_count", 0) + 1,
            "_evaluate_text": corrected,
            "_summary": f"Corrected artifact produced (revision #{state.get('revision_count', 0) + 1}).",
        }
