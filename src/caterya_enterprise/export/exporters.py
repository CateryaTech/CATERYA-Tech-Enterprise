"""Export a finished run's state to PDF, JSON, or Markdown — all local, no cloud calls."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fpdf import FPDF

from caterya_enterprise.config import settings


def export_json(state: dict[str, Any], project_id: str) -> Path:
    path = settings.data_dir / "exports" / f"{project_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return path


def export_markdown(state: dict[str, Any], project_id: str) -> Path:
    path = settings.data_dir / "exports" / f"{project_id}.md"
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = [f"# {state.get('goal', 'CTE Project')}", "", f"**Project ID:** {project_id}", ""]
    if state.get("final_report"):
        lines += ["## Executive Summary", state["final_report"], ""]
    for artifact in state.get("artifacts", []):
        lines += [f"## {artifact['kind'].replace('_', ' ').title()} (by {artifact['agent']})", artifact["content"], ""]
    if state.get("trust_scores"):
        lines += ["## Trust Scores", "```json", json.dumps(state["trust_scores"], indent=2), "```", ""]

    path.write_text("\n".join(lines), encoding="utf-8")
    return path


# --- PDF export ------------------------------------------------------------
#
# fpdf2 raises FPDFException("Not enough horizontal space to render a single
# character") when a single unbroken "word" (e.g. a long URL, a code line
# with no spaces, a minified JSON blob) is wider than the entire usable page
# width and cannot be wrapped. Agent-produced content (code, JSON dumps) can
# easily contain such tokens, so every string written to the PDF is first
# force-wrapped here. We also explicitly reset the X cursor before every
# multi_cell call, since a previous call left mid-line can otherwise shrink
# the effective width to near zero.

_MAX_TOKEN_LEN = 90  # conservative for Helvetica body text on an A4 page


def _force_wrap_long_tokens(text: str, max_len: int = _MAX_TOKEN_LEN) -> str:
    """Insert breakpoints into any whitespace-free run longer than max_len."""
    out_lines = []
    for line in text.split("\n"):
        out_words = []
        for word in line.split(" "):
            if len(word) > max_len:
                word = "\u200b".join(word[i : i + max_len] for i in range(0, len(word), max_len))
            out_words.append(word)
        out_lines.append(" ".join(out_words))
    return "\n".join(out_lines)


def _latin1_safe(text: str) -> str:
    """FPDF's core fonts are Latin-1 only; degrade gracefully instead of crashing on exotic chars."""
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _prep(text: str) -> str:
    return _force_wrap_long_tokens(_latin1_safe(text))


def _safe_multi_cell(pdf: FPDF, h: float, text: str) -> None:
    """multi_cell wrapper that resets the cursor and never lets a bad string kill the whole export."""
    pdf.set_x(pdf.l_margin)
    try:
        pdf.multi_cell(0, h, _prep(text), align="L")
    except Exception:
        # Last-resort fallback: chop into small fixed-width chunks so *something* renders
        # instead of aborting the whole report generation.
        pdf.set_x(pdf.l_margin)
        chunk_size = 60
        safe_text = _latin1_safe(text)
        chunked = "\n".join(safe_text[i : i + chunk_size] for i in range(0, len(safe_text), chunk_size))
        pdf.multi_cell(0, h, chunked, align="L")


def export_pdf(state: dict[str, Any], project_id: str) -> Path:
    path = settings.data_dir / "exports" / f"{project_id}.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(left=12, top=15, right=12)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    _safe_multi_cell(pdf, 10, state.get("goal", "CTE Project"))
    pdf.set_font("Helvetica", "", 11)

    if state.get("final_report"):
        pdf.set_font("Helvetica", "B", 13)
        _safe_multi_cell(pdf, 8, "Executive Summary")
        pdf.set_font("Helvetica", "", 11)
        _safe_multi_cell(pdf, 6, state["final_report"])
        pdf.ln(4)

    for artifact in state.get("artifacts", []):
        pdf.set_font("Helvetica", "B", 13)
        _safe_multi_cell(pdf, 8, artifact["kind"].replace("_", " ").title())
        pdf.set_font("Helvetica", "", 10)
        _safe_multi_cell(pdf, 5, artifact["content"][:4000])
        pdf.ln(3)

    pdf.output(str(path))
    return path
