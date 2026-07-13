"""
BaseAgent — shared contract for all 14 CTE agents.

Every agent:
  1. Reads what it needs from CTEState.
  2. Optionally pulls RAG context from ProjectMemory.
  3. Calls the LLMRouter with its own system prompt.
  4. Runs its output through the EthicsEvaluator (unless explicitly exempt).
  5. Writes an audit entry.
  6. Returns a partial state update (LangGraph merges it).
"""
from __future__ import annotations

import abc
import logging
from typing import Any

from caterya_enterprise.ethics.evaluator import EthicsEvaluator, TrustScore
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.llm_router import LLMRouter
from caterya_enterprise.memory.rag import ProjectMemory
from caterya_enterprise.tools.cost_tracker import CostTracker

logger = logging.getLogger("caterya.agents")


class BaseAgent(abc.ABC):
    name: str = "base"
    system_prompt: str = "You are a helpful enterprise agent."
    evaluate_output: bool = True

    def __init__(self, router: LLMRouter, cost_tracker: CostTracker) -> None:
        self.router = router
        self.cost_tracker = cost_tracker
        self.ethics = EthicsEvaluator(router)

    def __call__(self, state: CTEState) -> dict[str, Any]:
        memory = ProjectMemory(state["project_id"]) if state.get("project_id") else None
        logger.info("[%s] running for project=%s", self.name, state.get("project_id"))

        update = self.execute(state, memory)

        # Uniform ethics gate on the primary artifact this agent produced, if any.
        artifact_text = update.get("_evaluate_text")
        if self.evaluate_output and artifact_text:
            score = self.ethics.evaluate(artifact_text, context=state.get("goal", ""))
            update.setdefault("trust_scores", []).append(
                {"agent": self.name, **_trust_to_dict(score)}
            )
            self.cost_tracker.audit(
                project_id=state.get("project_id", "unknown"),
                agent=self.name,
                action="produce_artifact",
                detail={"chars": len(artifact_text)},
                trust_score=score.overall,
            )
        update.pop("_evaluate_text", None)

        update.setdefault("route_history", []).append(self.name)
        update.setdefault("messages", []).append(
            {"agent": self.name, "summary": update.get("_summary", f"{self.name} completed its step.")}
        )
        update.pop("_summary", None)
        return update

    @abc.abstractmethod
    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        """Do the agent's actual work and return a partial state update."""
        raise NotImplementedError

    def ask(self, prompt: str, max_tokens: int = 1200, temperature: float = 0.3) -> str:
        resp = self.router.complete(
            prompt=prompt, system=self.system_prompt, max_tokens=max_tokens, temperature=temperature
        )
        return resp.text


def _trust_to_dict(score: TrustScore) -> dict[str, Any]:
    return {
        "scores": score.scores,
        "overall": score.overall,
        "flags": score.flags,
        "verdict": score.verdict,
    }
