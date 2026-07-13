"""Planner Agent — turns the raw goal into a structured, EPCF-aware task breakdown."""
from __future__ import annotations

import json
import re
from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

PLANNER_SYSTEM = """You are the CTE Planner Agent. Given a business goal in the EPCF domain
(Engineering, Procurement, Consultant, Contractor, Finance), produce a concrete task breakdown.

Return ONLY JSON:
{
  "domain": "engineering|procurement|consultant|contractor|finance|general",
  "objective": "one-sentence restatement of the goal",
  "milestones": ["milestone 1", "milestone 2", ...],
  "risks": ["risk 1", "risk 2"],
  "requires_human_approval": true|false
}
Set requires_human_approval=true if the goal involves spending money, signing anything,
or external commitments on the founder's behalf.
"""


class PlannerAgent(BaseAgent):
    name = "planner"
    system_prompt = PLANNER_SYSTEM

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        raw = self.ask(f"GOAL: {state.get('goal')}", max_tokens=700, temperature=0.2)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        try:
            plan = json.loads(match.group(0)) if match else {"objective": state.get("goal"), "milestones": []}
        except json.JSONDecodeError:
            plan = {"objective": state.get("goal"), "milestones": [], "raw": raw}

        if memory:
            memory.add(json.dumps(plan), metadata={"kind": "plan"})

        return {
            "plan": plan,
            "domain": plan.get("domain", state.get("domain", "general")),
            "requires_human_approval": bool(plan.get("requires_human_approval", False)),
            "revision_count": 0,
            "max_revisions": state.get("max_revisions", 2),
            "_evaluate_text": json.dumps(plan, indent=2),
            "_summary": f"Plan created with {len(plan.get('milestones', []))} milestones.",
        }
