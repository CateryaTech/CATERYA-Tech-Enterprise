"""
Smoke tests: verify the graph compiles and the state schema/agents wire together
correctly. These do NOT require a real LLM backend — LLMRouter.complete() degrades
gracefully to a '[CTE-DEGRADED]' response when no backend is reachable, so the graph
should still run end-to-end structurally in CI without any API keys or local models.
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from caterya_enterprise.graph.build_graph import build_graph  # noqa: E402
from caterya_enterprise.graph.state import CTEState  # noqa: E402


def test_graph_compiles():
    graph = build_graph(checkpoint_path=":memory:")
    assert graph is not None


def test_state_schema_has_required_keys():
    required = {"project_id", "goal", "next_agent", "artifacts", "trust_scores"}
    assert required.issubset(CTEState.__annotations__.keys())


def test_end_to_end_smoke():
    """Runs the full graph with a trivial goal. Backends are expected to be absent in CI,
    so agents will produce degraded placeholder text — the point is that the GRAPH ITSELF
    (routing, state merging, revision limits) doesn't crash.
    """
    graph = build_graph(checkpoint_path=":memory:")
    project_id = f"test-{uuid.uuid4().hex[:6]}"
    config = {"configurable": {"thread_id": project_id}}
    initial_state = {
        "project_id": project_id,
        "goal": "Smoke test goal.",
        "route_history": [],
        "revision_count": 0,
        "max_revisions": 1,
    }

    steps = 0
    for _ in graph.stream(initial_state, config=config):
        steps += 1
        if steps > 40:  # safety valve against infinite loops in a broken routing config
            break

    assert steps > 0
    assert steps <= 40, "Graph did not terminate within a safe number of steps"
