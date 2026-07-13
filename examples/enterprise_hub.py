"""
CATERYA Tech Enterprise — Enterprise Hub (Streamlit demo interface).

Run with:  streamlit run examples/enterprise_hub.py

This UI is a thin shell over caterya_enterprise.graph.build_graph — all the
real logic lives in the library so the same core can be reused behind
FastAPI/Gradio, a desktop app, or a mobile PWA later.
"""
from __future__ import annotations

import sys
import uuid
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from caterya_enterprise.export.exporters import export_json, export_markdown, export_pdf  # noqa: E402
from caterya_enterprise.graph.build_graph import build_graph  # noqa: E402

st.set_page_config(page_title="CATERYA Tech Enterprise Hub", page_icon="🧭", layout="wide")

st.title("🧭 CATERYA Tech Enterprise — Hub")
st.caption(
    "One founder. A full autonomous AI workforce. "
    "Physics-inspired pillars: Conservation · Reciprocity · Integrity · Sovereignty · Resonance."
)

if "graph" not in st.session_state:
    st.session_state.graph = build_graph()
if "project_id" not in st.session_state:
    st.session_state.project_id = str(uuid.uuid4())[:8]
if "final_state" not in st.session_state:
    st.session_state.final_state = None

with st.sidebar:
    st.header("Project")
    st.text_input("Project ID", value=st.session_state.project_id, key="project_id", disabled=True)
    goal = st.text_area(
        "Business goal (EPCF)",
        placeholder="e.g. Design and price a SaaS due-diligence tool for boutique procurement consultants.",
        height=140,
    )
    max_revisions = st.slider("Max QC revisions", 0, 5, 2)
    run_btn = st.button("🚀 Run CTE Workflow", type="primary", use_container_width=True)
    st.divider()
    st.caption("Mode is controlled by CTE_MODE in your .env (offline / hybrid / cloud).")

if run_btn and goal.strip():
    config = {"configurable": {"thread_id": st.session_state.project_id}}
    initial_state = {
        "project_id": st.session_state.project_id,
        "goal": goal.strip(),
        "route_history": [],
        "revision_count": 0,
        "max_revisions": max_revisions,
    }
    with st.status("Running CTE agentic workflow...", expanded=True) as status:
        final_state = None
        for event in st.session_state.graph.stream(initial_state, config=config):
            for node, update in event.items():
                summary = update.get("messages", [{}])[-1].get("summary", "") if update.get("messages") else ""
                st.write(f"**{node}** → {summary}")
                final_state = {**(final_state or {}), **update}
        status.update(label="Workflow finished", state="complete")
        st.session_state.final_state = st.session_state.graph.get_state(config).values

state = st.session_state.final_state
if state:
    st.divider()
    col1, col2, col3 = st.columns(3)
    col1.metric("Artifacts produced", len(state.get("artifacts", [])))
    scores = state.get("trust_scores", [])
    avg_trust = sum(s["overall"] for s in scores) / len(scores) if scores else 0.0
    col2.metric("Avg. trust score", f"{avg_trust:.1f}/100")
    col3.metric("Revisions", state.get("revision_count", 0))

    if state.get("requires_human_approval") and state.get("human_approved") is None:
        st.warning("⏸️ This workflow paused for human approval before continuing.")
        c1, c2 = st.columns(2)
        if c1.button("✅ Approve & continue"):
            config = {"configurable": {"thread_id": st.session_state.project_id}}
            st.session_state.graph.update_state(config, {"human_approved": True})
            st.rerun()
        if c2.button("❌ Reject"):
            config = {"configurable": {"thread_id": st.session_state.project_id}}
            st.session_state.graph.update_state(config, {"human_approved": False})
            st.rerun()

    if state.get("final_report"):
        st.subheader("📋 Executive Summary")
        st.write(state["final_report"])

    st.subheader("📦 Artifacts")
    for artifact in state.get("artifacts", []):
        with st.expander(f"{artifact['kind'].replace('_', ' ').title()} — by {artifact['agent']}"):
            st.write(artifact["content"])

    if state.get("product_bundle_path"):
        bundle_path = Path(state["product_bundle_path"])
        if bundle_path.exists():
            st.download_button(
                "⬇️ Download Product Bundle (.zip)",
                data=bundle_path.read_bytes(),
                file_name=bundle_path.name,
                mime="application/zip",
            )

    st.subheader("📤 Export Report")
    exp_col1, exp_col2, exp_col3 = st.columns(3)
    if exp_col1.button("Export Markdown"):
        path = export_markdown(state, st.session_state.project_id)
        st.download_button("Download .md", data=path.read_bytes(), file_name=path.name)
    if exp_col2.button("Export JSON"):
        path = export_json(state, st.session_state.project_id)
        st.download_button("Download .json", data=path.read_bytes(), file_name=path.name)
    if exp_col3.button("Export PDF"):
        path = export_pdf(state, st.session_state.project_id)
        st.download_button("Download .pdf", data=path.read_bytes(), file_name=path.name)
else:
    st.info("Enter a business goal in the sidebar and click **Run CTE Workflow** to start.")
