"""
Three complete EPCF workflow examples, runnable headless (no Streamlit).

Usage:
    python examples/workflow_examples.py 1   # Engineering/SaaS example
    python examples/workflow_examples.py 2   # Procurement/due-diligence example
    python examples/workflow_examples.py 3   # Finance/consulting example
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from caterya_enterprise.graph.build_graph import build_graph  # noqa: E402

GOALS = {
    "1": (
        "Design, build, and price a lightweight SaaS tool that helps boutique procurement "
        "consultants run vendor due-diligence checklists for their clients."
    ),
    "2": (
        "Run vendor due diligence and produce a build-vs-buy recommendation for adding "
        "e-signature capability to a small contractor-management platform."
    ),
    "3": (
        "Produce a cost model, pricing tiers, and a client-ready pitch for a fixed-scope "
        "financial forecasting consulting engagement for a construction contractor."
    ),
}


def run_workflow(choice: str) -> None:
    goal = GOALS.get(choice)
    if not goal:
        print("Usage: python examples/workflow_examples.py [1|2|3]")
        return

    project_id = f"demo-{choice}-{uuid.uuid4().hex[:6]}"
    graph = build_graph()
    config = {"configurable": {"thread_id": project_id}}
    initial_state = {
        "project_id": project_id,
        "goal": goal,
        "route_history": [],
        "revision_count": 0,
        "max_revisions": 2,
    }

    print(f"\n=== Running CTE workflow #{choice} (project_id={project_id}) ===")
    print(f"GOAL: {goal}\n")

    for event in graph.stream(initial_state, config=config):
        for node, update in event.items():
            msg = update.get("messages", [{}])[-1].get("summary", "") if update.get("messages") else ""
            print(f"[{node}] {msg}")

    final_state = graph.get_state(config).values
    print("\n--- Final Report ---")
    print(final_state.get("final_report", "(no report generated)"))
    print(f"\nArtifacts produced: {len(final_state.get('artifacts', []))}")
    print(f"Product bundle: {final_state.get('product_bundle_path', 'not built')}")


if __name__ == "__main__":
    run_workflow(sys.argv[1] if len(sys.argv) > 1 else "1")
