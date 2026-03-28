from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class ClauseType(str, Enum):
    PAYMENT = "PAYMENT"
    TERMINATION = "TERMINATION"
    LIABILITY = "LIABILITY"
    INDEMNITY = "INDEMNITY"
    CONFIDENTIALITY = "CONFIDENTIALITY"
    IP_OWNERSHIP_LAW = "IP_OWNERSHIP_LAW"
    PENALTY = "PENALTY"
    OTHER = "OTHER"


class RiskLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class Jurisdiction(str, Enum):
    UAE = "UAE"
    EU = "EU"
    UK = "UK"
    US = "US"
    GENERIC = "GENERIC"


class Clause(BaseModel):
    id: str
    clause_type: ClauseType
    original_text: str
    summary: str
    risk_level: RiskLevel
    risk_reason: str
    redlined_text: Optional[str] = None
    improvement_suggestion: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)


class MissingClause(BaseModel):
    clause_type: ClauseType
    importance: RiskLevel
    description: str
    suggested_text: str


class ContractReport(BaseModel):
    report_id: str
    filename: str
    contract_type: str
    parties: List[str]
    jurisdiction: Jurisdiction
    overall_risk_score: int = Field(ge=0, le=100)
    risk_summary: str
    clauses: List[Clause]
    missing_clauses: List[MissingClause]
    critical_flags: List[str]
    created_at: datetime
    processing_time_seconds: float
    filtered_clauses_count: int = 0
    quality_score: float = Field(default=0.0, ge=0.0, le=1.0)
