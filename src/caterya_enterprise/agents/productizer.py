"""Productizer Agent — bundles the finished deliverable into a sellable ZIP package."""
from __future__ import annotations

from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory
from caterya_enterprise.productizer.bundler import build_bundle


class ProductizerAgent(BaseAgent):
    name = "productizer"
    system_prompt = "You are the CTE Productizer Agent."
    evaluate_output = False  # it packages, doesn't generate new claims

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        artifacts = state.get("artifacts", [])
        finance_note = next((a["content"] for a in artifacts if a["kind"] == "finance_model"), "")
        zip_path = build_bundle(
            project_id=state.get("project_id", "unknown"),
            goal=state.get("goal", "CTE Product"),
            artifacts=artifacts,
            finance_note=finance_note,
        )
        return {
            "product_bundle_path": str(zip_path),
            "_summary": f"Product bundle created at {zip_path}",
        }
