# CATERYA Tech Enterprise (CTE)

**Autonomous AI workforce for solo founders running EPCF businesses**
(Engineering · Procurement · Consultant · Contractor · Finance).

Built on LangGraph, 100% Python 3.11+, runs fully offline by default.
See [VISION.md](./VISION.md) for the architecture and philosophy.

> ⚠️ **Honesty note**: this repository is a real, runnable scaffold with genuine
> working logic in every agent, the router, memory, ethics gate, and product
> bundler. It is a strong starting point for a production system, not a
> finished, battle-tested enterprise product — treat prompts, scoring
> thresholds, and pricing figures as defaults to tune for your real use case.

---

## Repository structure

```
CATERYA-Tech-Enterprise/
├── pyproject.toml
├── .env.example
├── README.md
├── VISION.md
├── src/
│   └── caterya_enterprise/
│       ├── __init__.py
│       ├── config.py                 # settings, physics-inspired pillars
│       ├── llm_router.py             # hybrid local/cloud LLM router
│       ├── agents/
│       │   ├── base.py               # shared BaseAgent contract + ethics gate
│       │   ├── supervisor.py         # 1. orchestrator + HITL
│       │   ├── planner.py            # 2. planner
│       │   ├── research.py           # 3. research & analyst
│       │   ├── engineering.py        # 4. engineering & design
│       │   ├── procurement.py        # 5. procurement & vendor due diligence
│       │   ├── contract.py           # 6. contract & compliance (draft-only)
│       │   ├── producer.py           # 7. producer / builder
│       │   ├── ethics_qc.py          # 8. ethics & QC
│       │   ├── corrector.py          # 9. corrector
│       │   ├── marketer.py           # 10. marketer & sales
│       │   ├── finance.py            # 11. finance & controller
│       │   ├── quantum.py            # 12. quantum specialist (PennyLane + fallback)
│       │   ├── productizer.py        # 13. productizer
│       │   └── oversight.py          # 14. oversight & performance evaluator
│       ├── graph/
│       │   ├── state.py              # CTEState TypedDict schema
│       │   └── build_graph.py        # LangGraph StateGraph wiring
│       ├── memory/
│       │   └── rag.py                # ChromaDB local RAG per project
│       ├── ethics/
│       │   └── evaluator.py          # CATERYA-style trustworthiness scoring
│       ├── tools/
│       │   └── cost_tracker.py       # cost tracking + audit trail (JSONL)
│       ├── productizer/
│       │   └── bundler.py            # builds sellable ZIP packages
│       └── export/
│           └── exporters.py          # PDF / JSON / Markdown export
├── examples/
│   ├── enterprise_hub.py             # Streamlit demo UI
│   └── workflow_examples.py          # 3 complete EPCF CLI workflows
├── scripts/
│   ├── setup_hybrid_llm.sh           # local Ollama setup
│   └── deploy_hf_spaces.sh           # one-shot Hugging Face Spaces deploy
├── tests/
│   └── test_graph_smoke.py
└── data/                             # local-only: sqlite, chroma, audit trail, bundles
```

---

## Installation

```bash
git clone https://github.com/CateryaTech/CATERYA-Tech-Enterprise.git
cd CATERYA-Tech-Enterprise

python3.11 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install -e ".[local]"          # offline-only setup
# or: pip install -e ".[local,cloud,quantum,api]"   # everything

cp .env.example .env
```

### Set up a local (offline) LLM backend

**Option A — Ollama (recommended, easiest):**
```bash
bash scripts/setup_hybrid_llm.sh
```

**Option B — llama.cpp directly:**
```bash
pip install -e ".[local]"
# download a GGUF model of your choice, then in .env:
# LLAMACPP_MODEL_PATH=./models/your-model.gguf
```

### (Optional) Add cloud fallback

Fill in any of `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GROQ_API_KEY`,
`TOGETHER_API_KEY` in `.env`, and set `CTE_MODE=hybrid` (local-first,
cloud fallback) or `CTE_MODE=cloud` (cloud-first).

### (Optional) Quantum extras

```bash
pip install -e ".[quantum]"
```
Without this, the Quantum Specialist Agent automatically falls back to an
exact classical solver — nothing breaks.

---

## Running

### Streamlit demo hub

```bash
streamlit run examples/enterprise_hub.py
```

### CLI — 3 complete EPCF example workflows

```bash
python examples/workflow_examples.py 1   # SaaS due-diligence tool (Engineering)
python examples/workflow_examples.py 2   # e-signature build-vs-buy (Procurement)
python examples/workflow_examples.py 3   # forecasting consulting pitch (Finance)
```

### Tests

```bash
pytest tests/ -v
```

---

## Deployment targets

| Target | How |
|---|---|
| Hugging Face Spaces | `bash scripts/deploy_hf_spaces.sh <username>/<space-name>` |
| FastAPI / Gradio API | Import `caterya_enterprise.graph.build_graph` in your own `api/main.py` — core logic is interface-agnostic |
| Desktop | Wrap the same graph with NiceGUI or similar |
| Mobile / Termux | `pip install -e ".[local]"` inside Termux, run `workflow_examples.py` headless |

---

## Data & privacy

- Zero telemetry (`CTE_TELEMETRY=false` by default).
- No external database server — SQLite + ChromaDB, both local files under `./data`.
- No crypto wallet addresses, no payment processing code anywhere in this repo.
- Every project's memory can be wiped on demand via `ProjectMemory.wipe()`.

## License

Apache-2.0 (see `pyproject.toml`). Replace with your own license before
distributing a commercial product built on this framework.
