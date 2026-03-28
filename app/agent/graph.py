import logging
import os

from langgraph.graph import END, START, StateGraph

from app.agent.nodes import (
    classify_node,
    compliance_node,
    critique_node,
    extract_node,
    ingest_node,
    missing_clauses_node,
    redline_node,
    report_node,
    risk_node,
    score_node,
)
from app.agent.state import AgentState

logger = logging.getLogger(__name__)

_MAX_RETRIES = 1


def _should_retry_or_continue(state: AgentState) -> str:
    """Route after critique: retry extract once if critique failed, else continue.
    NOTE: retry_count is incremented inside critique_node, not here, because
    LangGraph routing functions cannot safely mutate state."""
    if not state.get("critique_passed", True) and state.get("retry_count", 0) < _MAX_RETRIES:
        logger.info(
            "[graph] critique failed — retrying extract (retry %d/%d)",
            state.get("retry_count", 0),
            _MAX_RETRIES,
        )
        return "extract_node"
    return "score_node"


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    # Register nodes
    graph.add_node("ingest_node", ingest_node)
    graph.add_node("classify_node", classify_node)
    graph.add_node("extract_node", extract_node)
    graph.add_node("risk_node", risk_node)
    graph.add_node("compliance_node", compliance_node)
    graph.add_node("missing_clauses_node", missing_clauses_node)
    graph.add_node("redline_node", redline_node)
    graph.add_node("critique_node", critique_node)
    graph.add_node("score_node", score_node)
    graph.add_node("report_node", report_node)

    # Linear edges
    graph.add_edge(START, "ingest_node")
    graph.add_edge("ingest_node", "classify_node")
    graph.add_edge("classify_node", "extract_node")
    graph.add_edge("extract_node", "risk_node")
    graph.add_edge("risk_node", "compliance_node")
    graph.add_edge("compliance_node", "missing_clauses_node")
    graph.add_edge("missing_clauses_node", "redline_node")
    graph.add_edge("redline_node", "critique_node")

    # Conditional edge after critique
    graph.add_conditional_edges(
        "critique_node",
        _should_retry_or_continue,
        {
            "extract_node": "extract_node",
            "score_node": "score_node",
        },
    )

    graph.add_edge("score_node", "report_node")
    graph.add_edge("report_node", END)

    return graph


# LangSmith tracing is configured automatically via env vars:
# LANGCHAIN_TRACING_V2=true and LANGCHAIN_API_KEY
_graph = build_graph()
compiled_graph = _graph.compile()

logger.info("LangGraph compiled — nodes: ingest→classify→extract→risk→compliance→missing→redline→critique→[retry?]→score→report")
