from typing import Any, List, Optional, TypedDict


class AgentState(TypedDict):
    contract_id: str
    filename: str
    raw_text: str
    chunks: List[str]
    contract_type: str
    parties: List[str]
    jurisdiction: str
    extracted_clauses: List[dict]
    risk_scores: dict
    missing_clauses: List[dict]
    redlined_clauses: List[dict]
    critique_feedback: str
    critique_passed: bool
    critique_score: float
    overall_risk_score: int
    final_report: Optional[dict]
    errors: List[str]
    start_time: float
    retry_count: int
    filtered_clauses_count: int
