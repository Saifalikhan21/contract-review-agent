import logging
import os
import tempfile
import time
import uuid

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.agent.graph import compiled_graph
from app.agent.state import AgentState
from app.core.config import get_settings
from app.core.pdf_processor import PDFProcessor
from app.core.vectorstore import ContractVectorStore
from app.models.contract import ContractReport
from app.models.responses import HealthResponse, ReportListResponse
from app.storage.report_store import ReportStore

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1")

_settings = get_settings()
_pdf_processor = PDFProcessor()
_vectorstore = ContractVectorStore(persist_dir=_settings.chroma_persist_dir)
_report_store = ReportStore(reports_dir=_settings.reports_dir)


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        model=_settings.claude_model,
        version="1.0.0",
    )


@router.post("/review", response_model=ContractReport)
async def review_contract(file: UploadFile) -> ContractReport:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    contract_id = str(uuid.uuid4())
    start_time = time.time()
    tmp_path: str | None = None

    try:
        # Save upload to a temp file
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = tmp.name
            content = await file.read()
            tmp.write(content)

        logger.info("Processing contract %s — file=%s size=%d bytes", contract_id, file.filename, len(content))

        # Extract text and chunks
        metadata = _pdf_processor.extract_metadata(tmp_path)
        raw_text = _pdf_processor.extract_text(tmp_path)
        if not raw_text.strip():
            raise HTTPException(status_code=422, detail="Could not extract text from PDF (possibly scanned/image-only)")

        chunks = _pdf_processor.chunk_by_clauses(raw_text, page_count=metadata["page_count"])
        logger.info("Extracted %d chunks from %s (pages=%d)", len(chunks), file.filename, metadata["page_count"])

        # Store in vectorstore
        _vectorstore.add_chunks(contract_id=contract_id, chunks=chunks)

        # Build initial state
        initial_state: AgentState = {
            "contract_id": contract_id,
            "filename": file.filename,
            "raw_text": raw_text,
            "chunks": chunks,
            "contract_type": "",
            "parties": [],
            "jurisdiction": "GENERIC",
            "extracted_clauses": [],
            "risk_scores": {},
            "missing_clauses": [],
            "redlined_clauses": [],
            "critique_feedback": "",
            "critique_passed": False,
            "critique_score": 1.0,
            "overall_risk_score": 0,
            "filtered_clauses_count": 0,
            "final_report": None,
            "errors": [],
            "start_time": start_time,
            "retry_count": 0,
        }

        # Run the graph (ainvoke required for async nodes)
        final_state = await compiled_graph.ainvoke(initial_state, config={"recursion_limit": 50})

        if not final_state.get("final_report"):
            errors = final_state.get("errors", [])
            raise HTTPException(
                status_code=500,
                detail=f"Pipeline failed to produce a report. Errors: {errors}",
            )

        report = ContractReport.model_validate(final_state["final_report"])

        # Persist report
        _report_store.save(report)

        # Clean up vectorstore
        _vectorstore.delete_contract(contract_id)

        logger.info(
            "Contract %s reviewed in %.2fs — score=%d",
            contract_id,
            time.time() - start_time,
            report.overall_risk_score,
        )
        return report

    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.get("/report/{report_id}", response_model=ContractReport)
async def get_report(report_id: str) -> ContractReport:
    report = _report_store.get(report_id)
    if report is None:
        raise HTTPException(status_code=404, detail=f"Report '{report_id}' not found")
    return report


@router.get("/reports", response_model=ReportListResponse)
async def list_reports() -> ReportListResponse:
    ids = _report_store.list_all()
    return ReportListResponse(report_ids=ids, count=len(ids))
