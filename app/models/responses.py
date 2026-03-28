from typing import Any, Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    model: str
    version: str


class ErrorResponse(BaseModel):
    detail: str
    error_type: Optional[str] = None


class ReviewSubmittedResponse(BaseModel):
    report_id: str
    message: str
    processing_time_seconds: float


class ReportListResponse(BaseModel):
    report_ids: list[str]
    count: int
