"""
Contract Review Agent — Premium Dark Luxury UI
Day 4: Full production frontend
"""

from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime
from typing import Any

import httpx
import streamlit as st

# ── Config ────────────────────────────────────────────────────────────────────
API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")
MODEL_DISPLAY = "claude-sonnet-4-20250514"

st.set_page_config(
    page_title="Contract Review Agent",
    page_icon="⚖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ─────────────────────────────────────────────────────────────────
GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Playfair+Display:wght@600;700&display=swap');

/* ── Reset & Base ── */
*, *::before, *::after { box-sizing: border-box; }

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif !important;
    color: #e8e8f0 !important;
}

/* ── App background ── */
.stApp {
    background-color: #0a0a0f !important;
}
.stApp > header { display: none !important; }
footer { display: none !important; }
#MainMenu { display: none !important; }

/* ── Main content padding ── */
.block-container {
    padding: 0 2rem 2rem 2rem !important;
    max-width: 1200px !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background-color: #0d0d15 !important;
    border-right: 1px solid #1e1e2e !important;
}
[data-testid="stSidebar"] .block-container {
    padding: 1.5rem 1rem !important;
}

/* ── Headings ── */
h1, h2, h3 {
    font-family: 'Playfair Display', serif !important;
    color: #e8e8f0 !important;
}

/* ── Tabs ── */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
    background-color: #12121a !important;
    border-bottom: 1px solid #1e1e2e !important;
    gap: 0 !important;
}
[data-testid="stTabs"] [data-baseweb="tab"] {
    background-color: transparent !important;
    color: #6b7280 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.05em !important;
    text-transform: uppercase !important;
    padding: 0.75rem 1.5rem !important;
    border: none !important;
    border-bottom: 2px solid transparent !important;
}
[data-testid="stTabs"] [aria-selected="true"] {
    color: #c9a84c !important;
    border-bottom: 2px solid #c9a84c !important;
    background-color: transparent !important;
}
[data-testid="stTabs"] [data-baseweb="tab-panel"] {
    background-color: transparent !important;
    padding: 1.5rem 0 !important;
}

/* ── Expander ── */
[data-testid="stExpander"] {
    background-color: #12121a !important;
    border: 1px solid #1e1e2e !important;
    border-radius: 4px !important;
    margin-bottom: 0.5rem !important;
}
[data-testid="stExpander"]:hover {
    border-left: 3px solid #c9a84c !important;
}
[data-testid="stExpander"] summary {
    color: #e8e8f0 !important;
    font-family: 'DM Sans', sans-serif !important;
}

/* ── Metrics ── */
[data-testid="stMetric"] {
    background-color: #12121a !important;
    border: 1px solid #1e1e2e !important;
    border-radius: 4px !important;
    padding: 1rem 1.25rem !important;
}
[data-testid="stMetricLabel"] {
    color: #6b7280 !important;
    font-size: 0.75rem !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
}
[data-testid="stMetricValue"] {
    color: #c9a84c !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 1.4rem !important;
}

/* ── Primary button ── */
[data-testid="stButton"] button[kind="primary"],
.stButton > button[kind="primary"] {
    background-color: #c9a84c !important;
    color: #0a0a0f !important;
    border: none !important;
    border-radius: 0 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    letter-spacing: 0.12em !important;
    text-transform: uppercase !important;
    padding: 0.75rem 2rem !important;
    transition: background-color 0.15s ease !important;
    width: 100% !important;
}
[data-testid="stButton"] button[kind="primary"]:hover {
    background-color: #f59e0b !important;
}
[data-testid="stButton"] button[kind="secondary"],
.stButton > button[kind="secondary"] {
    background-color: transparent !important;
    color: #c9a84c !important;
    border: 1px solid #c9a84c !important;
    border-radius: 0 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.8rem !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
}
[data-testid="stButton"] button[kind="secondary"]:hover {
    background-color: #c9a84c20 !important;
}

/* ── Progress bar ── */
[data-testid="stProgressBar"] > div {
    background-color: #1e1e2e !important;
    border-radius: 2px !important;
}
[data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg, #c9a84c, #f59e0b) !important;
    border-radius: 2px !important;
}

/* ── File uploader ── */
[data-testid="stFileUploader"] {
    background-color: #12121a !important;
    border: 2px dashed #c9a84c60 !important;
    border-radius: 4px !important;
    padding: 1rem !important;
    transition: border-color 0.2s ease !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: #c9a84c !important;
}
[data-testid="stFileUploader"] label {
    color: #e8e8f0 !important;
    font-weight: 500 !important;
}
[data-testid="stFileUploaderDropzone"] {
    background-color: transparent !important;
    border: none !important;
}

/* ── Alerts ── */
[data-testid="stAlert"] {
    border-radius: 0 !important;
    background-color: #12121a !important;
}
.stSuccess {
    border-left: 3px solid #22c55e !important;
    background-color: #12121a !important;
    color: #e8e8f0 !important;
}
.stWarning {
    border-left: 3px solid #f59e0b !important;
    background-color: #12121a !important;
    color: #e8e8f0 !important;
}
.stError {
    border-left: 3px solid #ef4444 !important;
    background-color: #12121a !important;
    color: #e8e8f0 !important;
}
.stInfo {
    border-left: 3px solid #3b82f6 !important;
    background-color: #12121a !important;
    color: #e8e8f0 !important;
}

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #0a0a0f; }
::-webkit-scrollbar-thumb { background: #c9a84c60; border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: #c9a84c; }

/* ── Select / multiselect ── */
[data-testid="stMultiSelect"] [data-baseweb="select"] {
    background-color: #12121a !important;
    border: 1px solid #1e1e2e !important;
}
[data-baseweb="popover"] {
    background-color: #12121a !important;
    border: 1px solid #1e1e2e !important;
}
[data-baseweb="menu"] {
    background-color: #12121a !important;
}
[data-baseweb="option"]:hover {
    background-color: #1e1e2e !important;
}
[data-baseweb="tag"] {
    background-color: #c9a84c20 !important;
    color: #c9a84c !important;
}

/* ── Download button ── */
[data-testid="stDownloadButton"] button {
    background-color: #12121a !important;
    color: #c9a84c !important;
    border: 1px solid #c9a84c !important;
    border-radius: 0 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-weight: 500 !important;
    font-size: 0.8rem !important;
    letter-spacing: 0.08em !important;
    text-transform: uppercase !important;
    width: 100% !important;
}
[data-testid="stDownloadButton"] button:hover {
    background-color: #c9a84c20 !important;
}

/* ── Divider ── */
hr {
    border-color: #1e1e2e !important;
}

/* ── Column gaps ── */
[data-testid="column"] {
    gap: 0.75rem;
}

/* ── Dataframe ── */
[data-testid="stDataFrame"] {
    background-color: #12121a !important;
    border: 1px solid #1e1e2e !important;
}
</style>
"""

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

# ── Helper functions ───────────────────────────────────────────────────────────

def risk_colour(level: str) -> str:
    return {"HIGH": "#ef4444", "MEDIUM": "#f59e0b", "LOW": "#22c55e", "INFO": "#3b82f6"}.get(
        level.upper(), "#6b7280"
    )


def risk_badge(level: str) -> str:
    colour = risk_colour(level)
    return (
        f'<span style="background:{colour}20;color:{colour};border:1px solid {colour}60;'
        f'padding:2px 8px;border-radius:2px;font-size:0.7rem;font-weight:600;'
        f'letter-spacing:0.08em;font-family:\'DM Sans\',sans-serif;">'
        f'{level.upper()}</span>'
    )


def score_colour(score: int) -> str:
    if score <= 30:
        return "#22c55e"
    elif score <= 60:
        return "#f59e0b"
    return "#ef4444"


def score_label(score: int) -> str:
    if score <= 30:
        return "LOW RISK"
    elif score <= 60:
        return "MEDIUM RISK"
    return "HIGH RISK"


def generate_markdown_report(report: dict) -> str:
    r = report
    clauses = r.get("clauses", [])
    missing = r.get("missing_clauses", [])
    flags = r.get("critical_flags", [])
    parties_str = ", ".join(r.get("parties", [])) or "Not identified"
    score = r.get("overall_risk_score", 0)

    high = [c for c in clauses if c.get("risk_level") == "HIGH"]
    medium = [c for c in clauses if c.get("risk_level") == "MEDIUM"]
    low = [c for c in clauses if c.get("risk_level", "") not in ("HIGH", "MEDIUM")]

    def clause_block(c: dict) -> str:
        lines = [
            f"#### {c.get('clause_type', '')}",
            f"**Risk:** {c.get('risk_reason', '')}",
            f"**Original:** {c.get('original_text', '')[:400]}...",
        ]
        if c.get("redlined_text"):
            lines.append(f"**Suggested:** {c['redlined_text'][:400]}...")
        lines.append(f"*Confidence: {c.get('confidence', 0):.2f}*")
        return "\n".join(lines)

    flag_section = (
        "\n".join(f"- 🚨 {f}" for f in flags) if flags else "None identified."
    )

    high_section = "\n\n".join(clause_block(c) for c in high) or "*None.*"
    medium_section = "\n\n".join(clause_block(c) for c in medium) or "*None.*"
    low_section = "\n\n".join(clause_block(c) for c in low) or "*None.*"

    def missing_block(m: dict) -> str:
        return (
            f"**{m.get('clause_type','')}** ({m.get('importance','')})\n"
            f"{m.get('description','')}\n"
            f"*Suggested: {m.get('suggested_text','')[:300]}...*"
        )

    missing_section = "\n\n".join(missing_block(m) for m in missing) or "*None.*"

    created = r.get("created_at", "")
    if created:
        try:
            created = datetime.fromisoformat(str(created)).strftime("%Y-%m-%d %H:%M UTC")
        except Exception:
            pass

    return f"""---
# CONTRACT REVIEW REPORT
**Report ID:** {r.get('report_id', '')}
**Generated:** {created}
**Model:** Claude {MODEL_DISPLAY}

---

## EXECUTIVE SUMMARY

| | |
|---|---|
| Contract Type | {r.get('contract_type', '')} |
| Parties | {parties_str} |
| Jurisdiction | {r.get('jurisdiction', '')} |
| Overall Risk Score | {score}/100 — {score_label(score)} |
| Clauses Analysed | {len(clauses)} |
| Missing Clauses | {len(missing)} |

> {r.get('risk_summary', '')}

---

## 🚨 CRITICAL FLAGS

{flag_section}

---

## CLAUSE ANALYSIS

### 🔴 HIGH RISK

{high_section}

### 🟡 MEDIUM RISK

{medium_section}

### 🟢 LOW RISK

{low_section}

---

## ⚠ MISSING CLAUSES

{missing_section}

---
*Generated by Contract Review Agent — AI-powered legal intelligence*
"""


def card(content_html: str, border_colour: str = "#1e1e2e", padding: str = "1.25rem") -> str:
    return (
        f'<div style="background:#12121a;border:1px solid {border_colour};'
        f'border-radius:4px;padding:{padding};margin-bottom:0.75rem;">'
        f"{content_html}</div>"
    )


def gold_card(content_html: str, top_border: bool = True) -> str:
    top = "border-top:2px solid #c9a84c;" if top_border else ""
    return (
        f'<div style="background:#12121a;border:1px solid #1e1e2e;{top}'
        f'border-radius:4px;padding:1.25rem;text-align:center;">'
        f"{content_html}</div>"
    )


# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <div style="
        background:#0d0d15;
        border-bottom:1px solid #c9a84c40;
        padding:1rem 0;
        margin-bottom:2rem;
    ">
      <div style="
        max-width:1200px;
        margin:0 auto;
        padding:0 2rem;
        display:flex;
        align-items:center;
        justify-content:space-between;
      ">
        <div style="display:flex;align-items:center;gap:0.75rem;">
          <div style="
            width:36px;height:36px;
            background:#c9a84c15;
            border:1px solid #c9a84c60;
            border-radius:50%;
            display:flex;align-items:center;justify-content:center;
            font-size:1.1rem;
          ">⚖</div>
          <span style="
            font-family:'Playfair Display',serif;
            font-size:1.1rem;
            font-weight:700;
            letter-spacing:0.15em;
            color:#e8e8f0;
            text-transform:uppercase;
          ">Contract Review Agent</span>
        </div>
        <span style="
          font-size:0.72rem;
          color:#4b5563;
          font-family:'DM Sans',sans-serif;
          letter-spacing:0.05em;
        ">Powered by Claude <span style="color:#6b7280;">""" + MODEL_DISPLAY + """</span></span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── Sidebar ─────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        """
        <div style="text-align:center;padding:0.5rem 0 1.5rem;">
          <div style="
            width:48px;height:48px;
            background:#c9a84c15;
            border:1px solid #c9a84c60;
            border-radius:50%;
            display:inline-flex;align-items:center;justify-content:center;
            font-size:1.5rem;margin-bottom:0.5rem;
          ">⚖</div>
          <div style="font-family:'Playfair Display',serif;font-size:0.9rem;color:#c9a84c;letter-spacing:0.1em;">
            CONTRACT<br>REVIEW AGENT
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.divider()

    st.markdown(
        '<p style="font-size:0.7rem;letter-spacing:0.1em;color:#4b5563;text-transform:uppercase;margin-bottom:0.75rem;">Recent Analyses</p>',
        unsafe_allow_html=True,
    )

    history = st.session_state.get("history", [])
    if history:
        for item in reversed(history[-5:]):
            score = item["score"]
            sc = score_colour(score)
            st.markdown(
                f"""<div style="background:#12121a;border:1px solid #1e1e2e;border-radius:4px;
                padding:0.6rem 0.75rem;margin-bottom:0.4rem;cursor:pointer;">
                <div style="font-size:0.78rem;color:#e8e8f0;white-space:nowrap;
                overflow:hidden;text-overflow:ellipsis;">{item['filename']}</div>
                <div style="display:flex;justify-content:space-between;margin-top:0.3rem;">
                  <span style="font-size:0.65rem;color:#4b5563;">{item['time_ago']}</span>
                  <span style="font-size:0.65rem;color:{sc};font-weight:600;">{score}/100</span>
                </div></div>""",
                unsafe_allow_html=True,
            )
    else:
        st.markdown('<p style="font-size:0.8rem;color:#4b5563;font-style:italic;">No analyses yet</p>', unsafe_allow_html=True)

    st.divider()

    st.markdown(
        """
        <div style="font-size:0.75rem;color:#6b7280;line-height:1.8;">
          <p style="font-weight:500;color:#9ca3af;margin-bottom:0.25rem;">About</p>
          Built by <span style="color:#c9a84c;">Saif</span><br>
          AI Engineer · NLP & LLM Systems<br>
          <span style="color:#4b5563;">github.com/Saifalikhan21</span><br>
          Targeting: Dubai · Europe
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.markdown(
        f"""
        <div style="font-size:0.72rem;color:#4b5563;line-height:1.8;">
          <span style="color:#6b7280;">Model</span><br>
          Claude {MODEL_DISPLAY}<br>
          LangGraph · ChromaDB · FastAPI
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Session state init ──────────────────────────────────────────────────────────
if "report" not in st.session_state:
    st.session_state["report"] = None
if "processing" not in st.session_state:
    st.session_state["processing"] = False
if "history" not in st.session_state:
    st.session_state["history"] = []
if "error_msg" not in st.session_state:
    st.session_state["error_msg"] = None

# ── PROCESSING STATE ───────────────────────────────────────────────────────────
if st.session_state["processing"]:
    st.markdown(
        """
        <div style="max-width:560px;margin:3rem auto;background:#12121a;
        border:1px solid #1e1e2e;border-radius:4px;padding:3rem 2.5rem;text-align:center;">
          <div style="
            width:72px;height:72px;
            background:#c9a84c15;
            border:2px solid #c9a84c;
            border-radius:50%;
            display:inline-flex;align-items:center;justify-content:center;
            font-size:2rem;margin-bottom:1.5rem;
            animation: pulse 2s infinite;
          ">⚖</div>
          <h2 style="font-family:'Playfair Display',serif;font-size:1.4rem;
          color:#e8e8f0;margin-bottom:0.5rem;">Analysing Your Contract</h2>
          <p style="font-size:0.85rem;color:#6b7280;margin-bottom:2rem;">
            Our 8-agent pipeline is reviewing every clause
          </p>
        </div>
        <style>
        @keyframes pulse {
          0%, 100% { box-shadow: 0 0 0 0 #c9a84c40; }
          50% { box-shadow: 0 0 0 12px #c9a84c00; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    progress_bar = st.progress(0)
    status_text = st.empty()

    progress_steps = [
        (0.08, "📄 Processing document..."),
        (0.18, "🏷 Identifying contract type and parties..."),
        (0.35, "🔍 Extracting clauses from document sections..."),
        (0.52, "⚖ Scoring risk for each clause..."),
        (0.63, "🛡 Running compliance checks..."),
        (0.70, "🔎 Checking for missing protections..."),
        (0.78, "✏ Generating redline suggestions..."),
        (0.86, "🧠 Running critique and self-correction..."),
        (0.93, "📊 Calculating overall risk score..."),
        (1.00, "✅ Finalising report..."),
    ]

    result_holder: dict = {}
    error_holder: dict = {}

    def run_api(file_bytes: bytes, filename: str) -> None:
        try:
            response = httpx.post(
                f"{API_BASE}/review",
                files={"file": (filename, file_bytes, "application/pdf")},
                timeout=300,
            )
            if response.status_code == 200:
                result_holder["data"] = response.json()
            else:
                error_holder["msg"] = f"API error {response.status_code}: {response.text[:300]}"
        except httpx.ConnectError:
            error_holder["msg"] = "Cannot connect to API. Ensure the backend is running on http://localhost:8000"
        except Exception as exc:
            error_holder["msg"] = str(exc)

    file_bytes = st.session_state.get("_pending_bytes")
    filename = st.session_state.get("_pending_name", "contract.pdf")

    t = threading.Thread(target=run_api, args=(file_bytes, filename), daemon=True)
    t.start()

    step_idx = 0
    elapsed = 0
    # Animate steps over ~35 seconds, then hold at last step until done
    step_duration = 3.5  # seconds per step
    while t.is_alive():
        progress, msg = progress_steps[min(step_idx, len(progress_steps) - 1)]
        progress_bar.progress(progress)
        status_text.markdown(
            f'<p style="text-align:center;font-size:0.82rem;color:#6b7280;margin-top:0.5rem;">{msg}</p>',
            unsafe_allow_html=True,
        )
        time.sleep(0.5)
        elapsed += 0.5
        if elapsed >= step_duration and step_idx < len(progress_steps) - 1:
            step_idx += 1
            elapsed = 0

    t.join()

    if "data" in result_holder:
        progress_bar.progress(1.0)
        status_text.markdown(
            '<p style="text-align:center;font-size:0.82rem;color:#22c55e;margin-top:0.5rem;">✅ Report complete.</p>',
            unsafe_allow_html=True,
        )
        st.session_state["report"] = result_holder["data"]
        st.session_state["processing"] = False
        report = result_holder["data"]
        st.session_state["history"].append(
            {
                "filename": filename,
                "score": report.get("overall_risk_score", 0),
                "time_ago": "just now",
            }
        )
        time.sleep(0.8)
        st.rerun()
    else:
        st.session_state["processing"] = False
        st.session_state["error_msg"] = error_holder.get("msg", "Unknown error")
        st.rerun()

# ── ERROR STATE ────────────────────────────────────────────────────────────────
elif st.session_state.get("error_msg"):
    st.markdown(
        f"""<div style="max-width:560px;margin:3rem auto;background:#12121a;
        border-left:3px solid #ef4444;border-radius:0 4px 4px 0;padding:1.5rem 2rem;">
        <div style="font-size:0.85rem;color:#ef4444;font-weight:600;margin-bottom:0.5rem;">
          Analysis Failed
        </div>
        <div style="font-size:0.82rem;color:#9ca3af;">{st.session_state['error_msg']}</div>
        </div>""",
        unsafe_allow_html=True,
    )
    if st.button("Retry", type="secondary"):
        st.session_state["error_msg"] = None
        st.rerun()

# ── RESULTS STATE ──────────────────────────────────────────────────────────────
elif st.session_state["report"] is not None:
    report = st.session_state["report"]
    clauses = report.get("clauses", [])
    missing = report.get("missing_clauses", [])
    flags = report.get("critical_flags", [])
    score = report.get("overall_risk_score", 0)
    sc = score_colour(score)
    sl = score_label(score)
    filename_display = report.get("filename", "Contract")

    # ── Results header bar ──────────────────────────────────────────────────────
    parties_str = " · ".join(report.get("parties", [])) or "—"
    juris = report.get("jurisdiction", "")
    ctype = report.get("contract_type", "")

    st.markdown(
        f"""<div style="background:#12121a;border:1px solid #1e1e2e;border-radius:4px;
        padding:1rem 1.5rem;margin-bottom:1.5rem;
        display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.75rem;">
          <div style="display:flex;align-items:center;gap:0.75rem;flex-wrap:wrap;">
            <span style="font-size:0.82rem;color:#9ca3af;font-weight:500;">{filename_display}</span>
            <span style="background:#c9a84c15;color:#c9a84c;border:1px solid #c9a84c40;
              padding:2px 8px;border-radius:2px;font-size:0.7rem;letter-spacing:0.06em;">
              {ctype}
            </span>
            <span style="background:#3b82f615;color:#3b82f6;border:1px solid #3b82f640;
              padding:2px 8px;border-radius:2px;font-size:0.7rem;letter-spacing:0.06em;">
              {juris}
            </span>
          </div>
          <div style="display:flex;align-items:baseline;gap:0.5rem;">
            <span style="font-size:2.2rem;font-weight:700;color:{sc};
              font-family:'DM Sans',sans-serif;line-height:1;">{score}</span>
            <div>
              <div style="font-size:0.6rem;color:#6b7280;letter-spacing:0.08em;">/100</div>
              <div style="font-size:0.65rem;color:{sc};font-weight:600;
                letter-spacing:0.1em;">{sl}</div>
            </div>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )

    # ── 4 metric cards ──────────────────────────────────────────────────────────
    proc_time = report.get("processing_time_seconds", 0)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Contract Type", ctype or "—")
    c2.metric("Jurisdiction", juris or "—")
    c3.metric("Clauses Found", len(clauses))
    c4.metric("Processing Time", f"{proc_time:.1f}s")

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    # ── Risk summary card ───────────────────────────────────────────────────────
    st.markdown(
        card(
            f'<p style="font-style:italic;color:#d1d5db;font-size:0.9rem;line-height:1.7;margin:0;">'
            f'"{report.get("risk_summary", "")}"</p>',
            border_colour="#c9a84c60",
        ),
        unsafe_allow_html=True,
    )

    # ── Critical flags ──────────────────────────────────────────────────────────
    if flags:
        st.markdown(
            '<p style="font-size:0.7rem;letter-spacing:0.1em;color:#ef4444;'
            'text-transform:uppercase;margin:1rem 0 0.5rem;">Critical Flags</p>',
            unsafe_allow_html=True,
        )
        for flag in flags:
            st.markdown(
                card(
                    f'<span style="color:#ef4444;font-size:0.85rem;">🚨 {flag}</span>',
                    border_colour="#ef444440",
                ),
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

    # ── 4 Tabs ──────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs(["Overview", "Clauses", "Missing Clauses", "Download"])

    # ── TAB 1: Overview ─────────────────────────────────────────────────────────
    with tab1:
        high_count = sum(1 for c in clauses if c.get("risk_level") == "HIGH")
        med_count = sum(1 for c in clauses if c.get("risk_level") == "MEDIUM")
        low_count = sum(1 for c in clauses if c.get("risk_level") not in ("HIGH", "MEDIUM"))

        col_a, col_b = st.columns([1, 2])
        with col_a:
            st.markdown(
                f"""<div style="background:#12121a;border:1px solid #1e1e2e;
                border-radius:4px;padding:1.25rem;">
                  <p style="font-size:0.7rem;color:#4b5563;letter-spacing:0.1em;
                  text-transform:uppercase;margin-bottom:1rem;">Risk Distribution</p>
                  <div style="margin-bottom:0.75rem;">
                    <div style="display:flex;justify-content:space-between;margin-bottom:0.3rem;">
                      <span style="font-size:0.78rem;color:#ef4444;">High</span>
                      <span style="font-size:0.78rem;color:#ef4444;font-weight:600;">{high_count}</span>
                    </div>
                    <div style="background:#1e1e2e;border-radius:2px;height:6px;">
                      <div style="background:#ef4444;width:{min(high_count/max(len(clauses),1)*100,100):.0f}%;
                      height:6px;border-radius:2px;"></div>
                    </div>
                  </div>
                  <div style="margin-bottom:0.75rem;">
                    <div style="display:flex;justify-content:space-between;margin-bottom:0.3rem;">
                      <span style="font-size:0.78rem;color:#f59e0b;">Medium</span>
                      <span style="font-size:0.78rem;color:#f59e0b;font-weight:600;">{med_count}</span>
                    </div>
                    <div style="background:#1e1e2e;border-radius:2px;height:6px;">
                      <div style="background:#f59e0b;width:{min(med_count/max(len(clauses),1)*100,100):.0f}%;
                      height:6px;border-radius:2px;"></div>
                    </div>
                  </div>
                  <div>
                    <div style="display:flex;justify-content:space-between;margin-bottom:0.3rem;">
                      <span style="font-size:0.78rem;color:#22c55e;">Low / Info</span>
                      <span style="font-size:0.78rem;color:#22c55e;font-weight:600;">{low_count}</span>
                    </div>
                    <div style="background:#1e1e2e;border-radius:2px;height:6px;">
                      <div style="background:#22c55e;width:{min(low_count/max(len(clauses),1)*100,100):.0f}%;
                      height:6px;border-radius:2px;"></div>
                    </div>
                  </div>
                </div>""",
                unsafe_allow_html=True,
            )

        with col_b:
            if clauses:
                st.markdown(
                    '<p style="font-size:0.7rem;color:#4b5563;letter-spacing:0.1em;'
                    'text-transform:uppercase;margin-bottom:0.75rem;">Clause Summary</p>',
                    unsafe_allow_html=True,
                )
                # Table header
                st.markdown(
                    """<div style="display:grid;grid-template-columns:1fr 1fr 2fr;
                    gap:0.5rem;padding:0.5rem 0.75rem;background:#0a0a0f;
                    border-radius:2px 2px 0 0;border:1px solid #1e1e2e;border-bottom:none;">
                      <span style="font-size:0.68rem;color:#4b5563;text-transform:uppercase;
                      letter-spacing:0.08em;">Type</span>
                      <span style="font-size:0.68rem;color:#4b5563;text-transform:uppercase;
                      letter-spacing:0.08em;">Risk</span>
                      <span style="font-size:0.68rem;color:#4b5563;text-transform:uppercase;
                      letter-spacing:0.08em;">Summary</span>
                    </div>""",
                    unsafe_allow_html=True,
                )
                rows_html = ""
                for c in clauses[:12]:
                    rl = c.get("risk_level", "INFO")
                    rc = risk_colour(rl)
                    rows_html += (
                        f'<div style="display:grid;grid-template-columns:1fr 1fr 2fr;'
                        f'gap:0.5rem;padding:0.5rem 0.75rem;border:1px solid #1e1e2e;'
                        f'border-top:none;background:#12121a;">'
                        f'<span style="font-size:0.75rem;color:#9ca3af;">'
                        f'{c.get("clause_type","")}</span>'
                        f'<span style="font-size:0.7rem;color:{rc};font-weight:600;">{rl}</span>'
                        f'<span style="font-size:0.75rem;color:#6b7280;">'
                        f'{c.get("summary","")[:80]}...</span></div>'
                    )
                st.markdown(rows_html, unsafe_allow_html=True)

    # ── TAB 2: Clauses ──────────────────────────────────────────────────────────
    with tab2:
        all_levels = ["HIGH", "MEDIUM", "LOW", "INFO"]
        all_types = sorted({c.get("clause_type", "") for c in clauses if c.get("clause_type")})

        fc1, fc2 = st.columns(2)
        with fc1:
            selected_levels = st.multiselect(
                "Filter by risk level",
                options=all_levels,
                default=["HIGH", "MEDIUM"],
                key="risk_filter",
            )
        with fc2:
            selected_types = st.multiselect(
                "Filter by clause type",
                options=all_types,
                default=[],
                key="type_filter",
            )

        filtered = [
            c for c in clauses
            if c.get("risk_level", "INFO") in selected_levels
            and (not selected_types or c.get("clause_type", "") in selected_types)
        ]

        st.markdown(
            f'<p style="font-size:0.75rem;color:#6b7280;margin-bottom:0.75rem;">'
            f'Showing {len(filtered)} of {len(clauses)} clauses</p>',
            unsafe_allow_html=True,
        )

        if not filtered:
            st.markdown(
                '<div style="background:#12121a;border-left:3px solid #3b82f6;'
                'padding:1rem 1.25rem;border-radius:0 4px 4px 0;font-size:0.85rem;'
                'color:#9ca3af;">No clauses match the selected filters.</div>',
                unsafe_allow_html=True,
            )
        else:
            order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "INFO": 3}
            filtered_sorted = sorted(filtered, key=lambda x: order.get(x.get("risk_level", "INFO"), 4))

            for clause in filtered_sorted:
                rl = clause.get("risk_level", "INFO")
                rc = risk_colour(rl)
                ctype_c = clause.get("clause_type", "")
                conf = clause.get("confidence", 0)

                with st.expander(f"{rl} · {ctype_c} · {conf:.2f}"):
                    # Header: risk pill + type + confidence
                    st.markdown(
                        f'{risk_badge(rl)}'
                        f'<span style="font-size:0.85rem;color:#9ca3af;margin:0 0.5rem;">·</span>'
                        f'<span style="font-size:0.85rem;color:#c9a84c;">{ctype_c}</span>'
                        f'<span style="font-size:0.72rem;color:#4b5563;margin-left:0.75rem;">'
                        f'confidence {conf:.2f}</span>',
                        unsafe_allow_html=True,
                    )
                    st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

                    # Section 1: Summary
                    if clause.get("summary"):
                        st.markdown(
                            '<p style="font-size:0.68rem;color:#4b5563;text-transform:uppercase;'
                            'letter-spacing:0.1em;margin-bottom:0.3rem;">Summary</p>'
                            f'<p style="font-size:0.85rem;color:#d1d5db;line-height:1.6;'
                            f'margin-bottom:0.75rem;">{clause["summary"]}</p>',
                            unsafe_allow_html=True,
                        )

                    # Section 2: Original Text
                    st.markdown(
                        '<p style="font-size:0.68rem;color:#4b5563;text-transform:uppercase;'
                        'letter-spacing:0.1em;margin-bottom:0.3rem;">Original Text</p>'
                        f'<div style="background:#0a0a0f;border:1px solid #1e1e2e;'
                        f'border-radius:2px;padding:12px;font-family:monospace;font-size:0.85rem;'
                        f'color:#9ca3af;line-height:1.6;max-height:140px;overflow-y:auto;">'
                        f'{clause.get("original_text","")}</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

                    # Section 3: Risk Analysis
                    st.markdown(
                        '<p style="font-size:0.68rem;color:#4b5563;text-transform:uppercase;'
                        'letter-spacing:0.1em;margin-bottom:0.3rem;">Risk Analysis</p>'
                        f'<p style="font-size:0.82rem;color:#d1d5db;line-height:1.6;'
                        f'margin-bottom:0.5rem;">{clause.get("risk_reason","")}</p>',
                        unsafe_allow_html=True,
                    )
                    # Confidence bar
                    st.markdown(
                        f'<p style="font-size:0.7rem;color:#4b5563;margin-bottom:0.2rem;">'
                        f'Confidence: <span style="color:#c9a84c;">{conf:.2f}</span></p>'
                        f'<div style="background:#1e1e2e;border-radius:2px;height:4px;'
                        f'margin-bottom:0.75rem;">'
                        f'<div style="background:linear-gradient(90deg,#c9a84c,#f59e0b);'
                        f'width:{conf*100:.0f}%;height:4px;border-radius:2px;"></div></div>',
                        unsafe_allow_html=True,
                    )

                    # Section 4: Redline suggestion
                    if clause.get("redlined_text"):
                        st.markdown(
                            '<p style="font-size:0.68rem;color:#4b5563;text-transform:uppercase;'
                            'letter-spacing:0.1em;margin-bottom:0.5rem;">Suggested Improvement</p>',
                            unsafe_allow_html=True,
                        )
                        col_orig, col_sugg = st.columns(2)
                        with col_orig:
                            st.markdown(
                                '<p style="font-size:0.68rem;color:#ef444490;text-transform:uppercase;'
                                'letter-spacing:0.08em;margin-bottom:0.3rem;border-left:2px solid #ef4444;'
                                'padding-left:0.5rem;">Original</p>'
                                f'<div style="background:#0a0a0f;border:1px solid #1e1e2e;'
                                f'padding:0.75rem;font-family:monospace;font-size:0.8rem;'
                                f'color:#9ca3af;line-height:1.6;">'
                                f'{clause.get("original_text","")[:400]}</div>',
                                unsafe_allow_html=True,
                            )
                        with col_sugg:
                            st.markdown(
                                '<p style="font-size:0.68rem;color:#22c55e90;text-transform:uppercase;'
                                'letter-spacing:0.08em;margin-bottom:0.3rem;border-left:2px solid #22c55e;'
                                'padding-left:0.5rem;">Suggested</p>'
                                f'<div style="background:#0a0a0f;border:1px solid #1e1e2e;'
                                f'padding:0.75rem;font-family:monospace;font-size:0.8rem;'
                                f'color:#9ca3af;line-height:1.6;">'
                                f'{clause["redlined_text"][:400]}</div>',
                                unsafe_allow_html=True,
                            )
                        if clause.get("improvement_suggestion"):
                            st.markdown(
                                f'<p style="font-size:0.8rem;color:#6b7280;font-style:italic;'
                                f'margin-top:0.5rem;">{clause["improvement_suggestion"]}</p>',
                                unsafe_allow_html=True,
                            )

                st.markdown(
                    "<hr style='border:none;border-top:1px solid #1e1e2e;margin:0.25rem 0;'>",
                    unsafe_allow_html=True,
                )

    # ── TAB 3: Missing Clauses ──────────────────────────────────────────────────
    with tab3:
        if not missing:
            ctype_for_msg = report.get("contract_type", "this")
            st.markdown(
                f'<div style="max-width:520px;margin:2rem auto;background:#12121a;'
                f'border-left:3px solid #22c55e;border-radius:0 4px 4px 0;padding:24px;">'
                f'<p style="font-size:1.1rem;color:#22c55e;font-weight:600;margin-bottom:0.4rem;">'
                f'✓ All Standard Clauses Present</p>'
                f'<p style="font-size:0.85rem;color:#6b7280;margin:0;">'
                f'This contract contains all expected protective clauses for a '
                f'{ctype_for_msg} agreement.</p></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f'<p style="font-size:0.9rem;color:#f59e0b;font-weight:600;margin-bottom:0.25rem;">'
                f'{len(missing)} missing clause{"s" if len(missing) != 1 else ""} identified</p>'
                f'<p style="font-size:0.8rem;color:#6b7280;margin-bottom:1rem;">'
                f'These standard protections were not found in this contract.</p>',
                unsafe_allow_html=True,
            )
            for mc in missing:
                imp = mc.get("importance", "MEDIUM")
                ic = risk_colour(imp)
                mc_type = mc.get("clause_type", "")
                mc_desc = mc.get("description", "")
                mc_sugg = mc.get("suggested_text", "")

                st.markdown(
                    f'<div style="background:#12121a;border:1px solid #1e1e2e;'
                    f'border-left:3px solid #f59e0b;border-radius:0 4px 4px 0;'
                    f'padding:1.25rem;margin-bottom:0.25rem;">'
                    f'<div style="display:flex;justify-content:space-between;'
                    f'align-items:center;margin-bottom:0.5rem;">'
                    f'<span style="font-size:0.88rem;color:#c9a84c;font-weight:600;">'
                    f'{mc_type}</span>'
                    f'<span style="background:{ic}20;color:{ic};border:1px solid {ic}60;'
                    f'padding:2px 8px;border-radius:2px;font-size:0.7rem;font-weight:600;'
                    f'letter-spacing:0.08em;">{imp}</span>'
                    f'</div>'
                    f'<p style="font-size:0.83rem;color:#9ca3af;line-height:1.6;margin:0;">'
                    f'{mc_desc}</p></div>',
                    unsafe_allow_html=True,
                )
                if mc_sugg:
                    with st.expander("View Suggested Clause Text"):
                        st.markdown(
                            f'<div style="background:#0a0a0f;border:1px solid #1e1e2e;'
                            f'border-radius:2px;padding:0.75rem;font-family:monospace;'
                            f'font-size:0.8rem;color:#9ca3af;line-height:1.6;">'
                            f'{mc_sugg}</div>'
                            f'<p style="font-size:0.72rem;color:#4b5563;font-style:italic;'
                            f'margin-top:0.5rem;">This is AI-generated suggested language. '
                            f'Have a qualified lawyer review before use.</p>',
                            unsafe_allow_html=True,
                        )
                st.markdown(
                    "<hr style='border:none;border-top:1px solid #1e1e2e;margin:0.25rem 0;'>",
                    unsafe_allow_html=True,
                )

    # ── TAB 4: Download ─────────────────────────────────────────────────────────
    with tab4:
        report_id = report.get("report_id", "")
        json_bytes = json.dumps(report, indent=2, default=str).encode("utf-8")
        md_content = generate_markdown_report(report)
        md_bytes = md_content.encode("utf-8")
        json_kb = len(json_bytes) / 1024

        dl_col1, dl_col2 = st.columns(2)

        with dl_col1:
            st.markdown(
                f"""<div style="background:#12121a;border:1px solid #1e1e2e;
                border-top:2px solid #c9a84c;border-radius:4px;padding:1.5rem;
                text-align:center;margin-bottom:1rem;">
                  <div style="font-family:monospace;font-size:2rem;color:#c9a84c;
                  margin-bottom:0.75rem;">{{ }}</div>
                  <div style="font-family:'Playfair Display',serif;font-size:1rem;
                  color:#e8e8f0;margin-bottom:0.25rem;">Full Report (JSON)</div>
                  <div style="font-size:0.75rem;color:#6b7280;margin-bottom:0.4rem;">
                    Complete machine-readable report with all clause data, risk scores,
                    and metadata.</div>
                  <div style="font-size:0.72rem;color:#4b5563;margin-bottom:1rem;">
                    ~{json_kb:.1f} KB</div>
                </div>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                label="↓ DOWNLOAD JSON",
                data=json_bytes,
                file_name=f"contract_review_{report_id[:8]}.json",
                mime="application/json",
                use_container_width=True,
            )

        with dl_col2:
            st.markdown(
                """<div style="background:#12121a;border:1px solid #1e1e2e;
                border-top:2px solid #c9a84c;border-radius:4px;padding:1.5rem;
                text-align:center;margin-bottom:1rem;">
                  <div style="font-family:monospace;font-size:2rem;color:#c9a84c;
                  margin-bottom:0.75rem;"># </div>
                  <div style="font-family:'Playfair Display',serif;font-size:1rem;
                  color:#e8e8f0;margin-bottom:0.25rem;">Summary Report (Markdown)</div>
                  <div style="font-size:0.75rem;color:#6b7280;margin-bottom:0.4rem;">
                    Human-readable report formatted for sharing with colleagues or
                    legal counsel.</div>
                  <div style="font-size:0.72rem;color:#4b5563;margin-bottom:1rem;">
                    &nbsp;</div>
                </div>""",
                unsafe_allow_html=True,
            )
            st.download_button(
                label="↓ DOWNLOAD MARKDOWN",
                data=md_bytes,
                file_name=f"contract_review_{report_id[:8]}.md",
                mime="text/markdown",
                use_container_width=True,
            )

        created_at = report.get("created_at", "")
        if created_at:
            try:
                created_at = datetime.fromisoformat(str(created_at)).strftime("%d %b %Y, %H:%M")
            except Exception:
                pass

        proc_time = report.get("processing_time_seconds", 0)
        st.markdown(
            f"""<div style="margin-top:1.5rem;padding:1.25rem;border:1px solid #1e1e2e;
            border-radius:4px;background:#0a0a0f;">
              <p style="font-size:0.7rem;color:#4b5563;text-transform:uppercase;
              letter-spacing:0.1em;margin-bottom:0.75rem;">Report Metadata</p>
              <div style="display:grid;grid-template-columns:auto 1fr;
              gap:0.4rem 1.5rem;font-size:0.78rem;">
                <span style="color:#6b7280;">Report ID</span>
                <span style="color:#9ca3af;font-family:monospace;">{report_id}</span>
                <span style="color:#6b7280;">Generated</span>
                <span style="color:#9ca3af;">{created_at}</span>
                <span style="color:#6b7280;">Model</span>
                <span style="color:#9ca3af;">Claude {MODEL_DISPLAY}</span>
                <span style="color:#6b7280;">Processing</span>
                <span style="color:#9ca3af;">{proc_time:.1f}s</span>
                <span style="color:#6b7280;">Clauses</span>
                <span style="color:#9ca3af;">{len(clauses)} analysed</span>
                <span style="color:#6b7280;">Contract</span>
                <span style="color:#9ca3af;">{report.get('filename', '—')}</span>
              </div>
            </div>""",
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
        if st.button("Analyse Another Contract", type="secondary"):
            st.session_state["report"] = None
            st.session_state["error_msg"] = None
            st.rerun()

# ── UPLOAD / HERO STATE ────────────────────────────────────────────────────────
else:
    # Hero heading
    st.markdown(
        """
        <div style="text-align:center;padding:2rem 0 1.5rem;">
          <h1 style="
            font-family:'Playfair Display',serif;
            font-size:2.4rem;
            font-weight:700;
            color:#e8e8f0;
            line-height:1.2;
            margin-bottom:0.75rem;
          ">AI-Powered Contract Intelligence</h1>
          <p style="
            font-size:1rem;
            color:#6b7280;
            font-family:'DM Sans',sans-serif;
            max-width:520px;
            margin:0 auto;
          ">Upload any contract. Get a structured risk analysis in minutes.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3 stat cards
    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        st.markdown(
            gold_card(
                '<div style="font-size:1.5rem;margin-bottom:0.4rem;">⚡</div>'
                '<div style="font-size:1rem;color:#c9a84c;font-weight:600;'
                'font-family:\'DM Sans\',sans-serif;">~40 seconds</div>'
                '<div style="font-size:0.78rem;color:#6b7280;margin-top:0.2rem;">Deep analysis</div>'
            ),
            unsafe_allow_html=True,
        )
    with sc2:
        st.markdown(
            gold_card(
                '<div style="font-size:1.5rem;margin-bottom:0.4rem;">🔍</div>'
                '<div style="font-size:1rem;color:#c9a84c;font-weight:600;'
                'font-family:\'DM Sans\',sans-serif;">13+ clauses</div>'
                '<div style="font-size:0.78rem;color:#6b7280;margin-top:0.2rem;">Detected &amp; rated</div>'
            ),
            unsafe_allow_html=True,
        )
    with sc3:
        st.markdown(
            gold_card(
                '<div style="font-size:1.5rem;margin-bottom:0.4rem;">⚖</div>'
                '<div style="font-size:1rem;color:#c9a84c;font-weight:600;'
                'font-family:\'DM Sans\',sans-serif;">Risk 0–100</div>'
                '<div style="font-size:0.78rem;color:#6b7280;margin-top:0.2rem;">Scored &amp; flagged</div>'
            ),
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:1.5rem;'></div>", unsafe_allow_html=True)

    # Upload zone — centred column
    _, upload_col, _ = st.columns([1, 2, 1])
    with upload_col:
        uploaded_file = st.file_uploader(
            "DROP YOUR CONTRACT HERE",
            type=["pdf"],
            label_visibility="visible",
            key="file_uploader",
        )
        st.markdown(
            '<p style="font-size:0.72rem;color:#4b5563;text-align:center;margin-top:0.5rem;">'
            'Supports NDA · Employment · SaaS · Vendor · Lease agreements</p>',
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height:0.75rem;'></div>", unsafe_allow_html=True)

        if uploaded_file is not None:
            file_kb = uploaded_file.size / 1024
            st.markdown(
                f'<div style="background:#12121a;border:1px solid #22c55e40;'
                f'border-left:3px solid #22c55e;border-radius:0 4px 4px 0;'
                f'padding:0.6rem 0.75rem;font-size:0.8rem;color:#22c55e;margin-bottom:0.75rem;">'
                f'✓ {uploaded_file.name} ({file_kb:.1f} KB)</div>',
                unsafe_allow_html=True,
            )

            if st.button("ANALYSE CONTRACT →", type="primary"):
                st.session_state["_pending_bytes"] = uploaded_file.getvalue()
                st.session_state["_pending_name"] = uploaded_file.name
                st.session_state["processing"] = True
                st.rerun()
        else:
            st.button("ANALYSE CONTRACT →", type="primary", disabled=True)

    st.markdown("<div style='height:2rem;'></div>", unsafe_allow_html=True)

    # How it works
    with st.expander("How it works — the 6-agent pipeline"):
        pipeline = [
            ("📄", "PDF Ingestion", "Extract and chunk contract text, index into vector store"),
            ("🏷", "Contract Classification", "Identify contract type, parties, and jurisdiction"),
            ("🔍", "Clause Extraction", "Detect and categorise all contractual clauses"),
            ("⚖", "Risk Analysis", "Score each clause HIGH / MEDIUM / LOW with reasoning"),
            ("🛡", "Compliance Check", "Verify against jurisdiction-specific legal requirements"),
            ("🔎", "Missing Clause Detection", "Flag absent standard protections"),
            ("✏", "Redline Generation", "Draft improved language for risky clauses"),
            ("🧠", "Critique & QA", "Self-review pass for accuracy and completeness"),
        ]
        for i, (icon, name, desc) in enumerate(pipeline, 1):
            st.markdown(
                f'<div style="background:#0a0a0f;border:1px solid #1e1e2e;border-radius:4px;'
                f'padding:0.75rem 1rem;margin-bottom:0.4rem;display:flex;align-items:flex-start;gap:0.75rem;">'
                f'<span style="color:#c9a84c;font-size:0.75rem;font-weight:700;min-width:18px;">{i}</span>'
                f'<span style="font-size:1rem;min-width:22px;">{icon}</span>'
                f'<div>'
                f'<span style="font-size:0.82rem;color:#e8e8f0;font-weight:500;">{name}</span>'
                f'<span style="font-size:0.78rem;color:#6b7280;margin-left:0.5rem;">— {desc}</span>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
