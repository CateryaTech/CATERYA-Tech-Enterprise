"""
Supervisor Agent — orchestrator + Human-in-the-Loop gatekeeper.

Decides which agent runs next based on current state. This is the only
agent allowed to route to "end" or to pause for human approval. It does
not evaluate its own output through the ethics gate (routing decisions
aren't "content").
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

from caterya_enterprise.agents.base import BaseAgent
from caterya_enterprise.graph.state import CTEState
from caterya_enterprise.memory.rag import ProjectMemory

logger = logging.getLogger("caterya.agents.supervisor")

SUPERVISOR_SYSTEM = """You are the CTE Supervisor, orchestrating a team of specialist AI agents
for an EPCF (Engineering, Procurement, Consultant, Contractor, Finance) business run by a solo founder.

Available agents and when to use them:
- planner: turn the goal into a concrete task breakdown (run first, always)
- research: market/technical/vendor research, due diligence groundwork
- engineering: requirements, architecture, infrastructure-as-code design
- procurement: vendor sourcing and due diligence
- contract: contracts, compliance, legal-shaped documents
- producer: builds the actual deliverable (code, SaaS, IaaS, documents)
- quantum: only if the goal explicitly benefits from optimization/quantum-inspired methods
- finance: budgeting, cost modeling, forecasting, pricing
- marketer: proposals, pitches, sales/marketing content
- productizer: bundles a finished deliverable into a sellable package
- ethics_qc: quality/ethics review of a produced artifact (run before productizer/end)
- corrector: fixes an artifact that ethics_qc flagged
- oversight: final performance/audit summary (run last, before end)
- end: finish the workflow

Given the current state, return ONLY JSON: {"next_agent": "<one of the names above>", "reason": "short reason"}
Rules:
- Never pick an agent already in a tight loop (check route_history) without new information.
- If revision_count >= max_revisions, do NOT route to corrector again — route to oversight then end.
- If requires_human_approval is true and human_approved is not yet set, route to "end" (the graph
  will pause here for a human decision before resuming).
"""


class SupervisorAgent(BaseAgent):
    name = "supervisor"
    system_prompt = SUPERVISOR_SYSTEM
    evaluate_output = False

    def execute(self, state: CTEState, memory: ProjectMemory | None) -> dict[str, Any]:
        # Deterministic guardrails before delegating to the LLM for judgment calls.
        history = state.get("route_history", [])

        if not history:
            return {"next_agent": "planner", "_summary": "Routing to Planner to kick off the workflow."}

        if state.get("requires_human_approval") and state.get("human_approved") is None:
            return {"next_agent": "end", "_summary": "Paused for human approval (HITL gate)."}

        if state.get("revision_count", 0) >= state.get("max_revisions", 2) and "oversight" not in history[-2:]:
            return {"next_agent": "oversight", "_summary": "Max revisions reached; moving to final oversight."}

        prompt = (
            f"GOAL: {state.get('goal')}\n"
            f"DOMAIN: {state.get('domain')}\n"
            f"ROUTE HISTORY: {history}\n"
            f"HAS PLAN: {bool(state.get('plan'))}\n"
            f"NUM RESEARCH NOTES: {len(state.get('research_notes', []))}\n"
            f"NUM ARTIFACTS: {len(state.get('artifacts', []))}\n"
            f"LATEST TRUST SCORE: {state.get('trust_scores', [])[-1] if state.get('trust_scores') else 'none'}\n"
            f"REVISION COUNT: {state.get('revision_count', 0)}\n"
            "Decide the next agent."
        )
        raw = self.ask(prompt, max_tokens=200, temperature=0.0)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        try:
            parsed = json.loads(match.group(0)) if match else {}
        except json.JSONDecodeError:
            parsed = {}

        next_agent = parsed.get("next_agent", "oversight")
        reason = parsed.get("reason", "fallback routing")
        return {"next_agent": next_agent, "_summary": f"Routing to {next_agent}: {reason}"}
