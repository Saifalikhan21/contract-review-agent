import asyncio
import json
import logging
import re
import time
import uuid
from typing import Any

from anthropic import Anthropic, AsyncAnthropic

from app.agent.prompts import (
    CLASSIFY_CONTRACT_PROMPT,
    COMPLIANCE_CHECK_PROMPT,
    CRITIQUE_PROMPT,
    EXTRACT_CLAUSES_PROMPT,
    MISSING_CLAUSES_PROMPT,
    RISK_ANALYSIS_PROMPT,
    RISK_SCORE_PROMPT,
)
from app.agent.state import AgentState
from app.core.config import get_settings
from app.models.contract import (
    ClauseType,
    ContractReport,
    Jurisdiction,
    MissingClause,
    RiskLevel,
)

logger = logging.getLogger(__name__)

_settings = get_settings()
_MODEL = _settings.claude_model
_MAX_TOKENS = _settings.max_tokens
_client = Anthropic(api_key=_settings.anthropic_api_key)
_async_client = AsyncAnthropic(api_key=_settings.anthropic_api_key)

# Limit concurrent Claude API calls to avoid rate limits
_semaphore = asyncio.Semaphore(10)

_CONFIDENCE_THRESHOLD = 0.6


def _call_claude(prompt: str, max_retries: int = 3) -> str:
    """Single-turn Claude call with exponential backoff retry."""
    for attempt in range(max_retries):
        try:
            message = _client.messages.create(
                model=_MODEL,
                max_tokens=_MAX_TOKENS,
                messages=[{"role": "user", "content": prompt}],
            )
            return message.content[0].text.strip()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            wait = 2 ** attempt
            logger.warning("_call_claude attempt %d failed (%s), retrying in %ds", attempt + 1, e, wait)
            time.sleep(wait)


async def _async_call_claude(prompt: str, max_retries: int = 3) -> str:
    """Async Claude call — semaphore-limited (max 5 concurrent) with exponential backoff."""
    async with _semaphore:
        for attempt in range(max_retries):
            try:
                message = await _async_client.messages.create(
                    model=_MODEL,
                    max_tokens=_MAX_TOKENS,
                    messages=[{"role": "user", "content": prompt}],
                )
                return message.content[0].text.strip()
            except Exception as e:
                if attempt == max_retries - 1:
                    raise
                wait = 2 ** attempt
                logger.warning("_async_call_claude attempt %d failed (%s), retrying in %ds", attempt + 1, e, wait)
                await asyncio.sleep(wait)


def _parse_json(raw: str) -> Any:
    """Parse JSON, stripping markdown fences if present."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)
    return json.loads(raw)


# ---------------------------------------------------------------------------
# Node functions
# ---------------------------------------------------------------------------

def ingest_node(state: AgentState) -> AgentState:
    logger.info("[ingest_node] contract_id=%s", state["contract_id"])
    try:
        if not state.get("raw_text"):
            state["errors"].append("ingest_node: raw_text is empty")
            return state
        chunks = state.get("chunks", [])
        if not chunks:
            state["errors"].append("ingest_node: no chunks provided")
            return state
        logger.info("[ingest_node] %d chunks ready for contract %s", len(chunks), state["contract_id"])
    except Exception as exc:
        logger.exception("[ingest_node] unexpected error")
        state["errors"].append(f"ingest_node: {exc}")
    return state


def classify_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    logger.info("[classify_node] contract_id=%s", state["contract_id"])
    try:
        sample = state["raw_text"][:3000]
        prompt = CLASSIFY_CONTRACT_PROMPT.format(text=sample)
        raw = _call_claude(prompt)
        data = _parse_json(raw)
        state["contract_type"] = data.get("contract_type", "Other")
        state["parties"] = data.get("parties", [])
        raw_jurisdiction = data.get("jurisdiction", "GENERIC").upper()
        valid_jurisdictions = {j.value for j in Jurisdiction}
        state["jurisdiction"] = raw_jurisdiction if raw_jurisdiction in valid_jurisdictions else "GENERIC"
        logger.info(
            "[classify_node] type=%s parties=%s jurisdiction=%s — completed in %.1fs",
            state["contract_type"], state["parties"], state["jurisdiction"], time.time() - _t0,
        )
    except Exception as exc:
        logger.exception("[classify_node] error")
        state["errors"].append(f"classify_node: {exc}")
        state.setdefault("contract_type", "Other")
        state.setdefault("parties", [])
        state.setdefault("jurisdiction", "GENERIC")
    return state


async def extract_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    chunks = state.get("chunks", [])
    logger.info("[extract_node] contract_id=%s chunks=%d", state["contract_id"], len(chunks))

    async def _process_chunk(i: int, chunk: str) -> list[dict]:
        if not chunk.strip():
            return []
        try:
            prompt = EXTRACT_CLAUSES_PROMPT.format(chunk=chunk)
            raw = await _async_call_claude(prompt)
            clauses = _parse_json(raw)
            if isinstance(clauses, list):
                for clause in clauses:
                    clause["id"] = str(uuid.uuid4())
                    clause["chunk_index"] = i
                return clauses
        except Exception as chunk_exc:
            logger.warning("[extract_node] chunk %d failed: %s", i, chunk_exc)
        return []

    try:
        results = await asyncio.gather(*[_process_chunk(i, chunk) for i, chunk in enumerate(chunks)])
        all_clauses: list[dict] = [clause for chunk_clauses in results for clause in chunk_clauses]

        # Deduplicate by clause_type + first 100 chars of original_text
        seen: set[str] = set()
        deduped: list[dict] = []
        for clause in all_clauses:
            key = f"{clause.get('clause_type', '')}|{clause.get('original_text', '')[:100]}"
            if key not in seen:
                seen.add(key)
                deduped.append(clause)

        # Confidence filtering
        pre_filter = len(deduped)
        deduped = [c for c in deduped if float(c.get("confidence", 0)) >= _CONFIDENCE_THRESHOLD]
        filtered = pre_filter - len(deduped)
        if filtered:
            logger.info("[extract_node] filtered %d low-confidence clauses (below %.1f threshold)",
                        filtered, _CONFIDENCE_THRESHOLD)
        state["filtered_clauses_count"] = state.get("filtered_clauses_count", 0) + filtered

        state["extracted_clauses"] = deduped
        logger.info("[extract_node] %d unique clauses retained — completed in %.1fs",
                    len(deduped), time.time() - _t0)
    except Exception as exc:
        logger.exception("[extract_node] error")
        state["errors"].append(f"extract_node: {exc}")
        state.setdefault("extracted_clauses", [])
    return state


async def risk_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    clauses = state.get("extracted_clauses", [])
    logger.info("[risk_node] contract_id=%s clauses=%d", state["contract_id"], len(clauses))

    async def _analyze_clause(clause: dict) -> dict:
        clause_id = clause.get("id", str(uuid.uuid4()))
        try:
            prompt = RISK_ANALYSIS_PROMPT.format(
                clause_type=clause.get("clause_type", "OTHER"),
                clause_text=clause.get("original_text", ""),
            )
            raw = await _async_call_claude(prompt)
            risk_data = _parse_json(raw)
            enriched = {**clause}
            enriched["risk_level"] = risk_data.get("risk_level", "INFO")
            enriched["risk_reason"] = risk_data.get("risk_reason", "")
            enriched["redlined_text"] = risk_data.get("redlined_text")
            enriched["improvement_suggestion"] = risk_data.get("improvement_suggestion")
            enriched["confidence"] = float(risk_data.get("confidence", 0.5))
            return enriched
        except Exception as clause_exc:
            logger.warning("[risk_node] clause %s failed: %s", clause_id, clause_exc)
            return {**clause, "risk_level": "INFO", "risk_reason": "Risk analysis failed", "confidence": 0.0}

    try:
        enriched_clauses = list(await asyncio.gather(*[_analyze_clause(c) for c in clauses]))
        risk_scores = {c.get("id", str(uuid.uuid4())): c.get("risk_level", "INFO") for c in enriched_clauses}
        state["extracted_clauses"] = enriched_clauses
        state["risk_scores"] = risk_scores
        logger.info("[risk_node] %d clauses scored — completed in %.1fs",
                    len(risk_scores), time.time() - _t0)
    except Exception as exc:
        logger.exception("[risk_node] error")
        state["errors"].append(f"risk_node: {exc}")
    return state


def compliance_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    logger.info("[compliance_node] contract_id=%s jurisdiction=%s", state["contract_id"], state.get("jurisdiction"))
    try:
        sample_text = state["raw_text"][:4000]
        prompt = COMPLIANCE_CHECK_PROMPT.format(
            jurisdiction=state.get("jurisdiction", "GENERIC"),
            text=sample_text,
        )
        raw = _call_claude(prompt)
        data = _parse_json(raw)
        flags = data.get("flags", [])

        critical_flags = [
            f"[COMPLIANCE] {f['issue']} ({f.get('article', 'N/A')})"
            for f in flags
            if f.get("severity") == "HIGH"
        ]
        if flags:
            state["extracted_clauses"].append({
                "id": str(uuid.uuid4()),
                "clause_type": "OTHER",
                "original_text": f"Compliance check — {len(flags)} issue(s) found",
                "summary": f"Jurisdiction compliance flags: {len(flags)}",
                "risk_level": "HIGH" if critical_flags else "MEDIUM",
                "risk_reason": "; ".join(f["issue"] for f in flags[:3]),
                "confidence": 0.9,
                "compliance_flags": flags,
            })

        existing = state.get("risk_scores", {})
        existing["_compliance_critical_flags"] = critical_flags
        state["risk_scores"] = existing
        logger.info("[compliance_node] %d flags found — completed in %.1fs",
                    len(flags), time.time() - _t0)
    except Exception as exc:
        logger.exception("[compliance_node] error")
        state["errors"].append(f"compliance_node: {exc}")
    return state


def missing_clauses_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    logger.info("[missing_clauses_node] contract_id=%s", state["contract_id"])
    try:
        found_types = list({
            c.get("clause_type", "OTHER")
            for c in state.get("extracted_clauses", [])
        })
        prompt = MISSING_CLAUSES_PROMPT.format(
            contract_type=state.get("contract_type", "Other"),
            found_clause_types=", ".join(found_types) or "none",
        )
        raw = _call_claude(prompt)
        missing = _parse_json(raw)
        state["missing_clauses"] = missing if isinstance(missing, list) else []
        logger.info("[missing_clauses_node] %d missing — completed in %.1fs",
                    len(state["missing_clauses"]), time.time() - _t0)
    except Exception as exc:
        logger.exception("[missing_clauses_node] error")
        state["errors"].append(f"missing_clauses_node: {exc}")
        state.setdefault("missing_clauses", [])
    return state


def redline_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    logger.info("[redline_node] contract_id=%s", state["contract_id"])
    try:
        redlined: list[dict] = []
        for clause in state.get("extracted_clauses", []):
            if clause.get("risk_level") in ("HIGH", "MEDIUM"):
                if not clause.get("redlined_text") or not clause.get("improvement_suggestion"):
                    try:
                        prompt = RISK_ANALYSIS_PROMPT.format(
                            clause_type=clause.get("clause_type", "OTHER"),
                            clause_text=clause.get("original_text", ""),
                        )
                        raw = _call_claude(prompt)
                        data = _parse_json(raw)
                        clause["redlined_text"] = data.get("redlined_text") or clause.get("redlined_text")
                        clause["improvement_suggestion"] = (
                            data.get("improvement_suggestion") or clause.get("improvement_suggestion")
                        )
                    except Exception as re_exc:
                        logger.warning("[redline_node] re-analysis failed for clause %s: %s", clause.get("id"), re_exc)
                redlined.append(clause)
        state["redlined_clauses"] = redlined
        logger.info("[redline_node] %d clauses redlined — completed in %.1fs",
                    len(redlined), time.time() - _t0)
    except Exception as exc:
        logger.exception("[redline_node] error")
        state["errors"].append(f"redline_node: {exc}")
        state.setdefault("redlined_clauses", [])
    return state


def critique_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    logger.info("[critique_node] contract_id=%s", state["contract_id"])
    try:
        # Include clause IDs so Claude can reference them in corrections
        analysis_summary = {
            "contract_type": state.get("contract_type"),
            "jurisdiction": state.get("jurisdiction"),
            "clause_count": len(state.get("extracted_clauses", [])),
            "clauses": [
                {
                    "id": c.get("id"),
                    "clause_type": c.get("clause_type"),
                    "summary": c.get("summary"),
                    "risk_level": c.get("risk_level"),
                    "risk_reason": c.get("risk_reason"),
                }
                for c in state.get("extracted_clauses", [])[:20]
            ],
            "missing_clauses": state.get("missing_clauses", []),
        }
        prompt = CRITIQUE_PROMPT.format(
            contract_type=state.get("contract_type", "Other"),
            jurisdiction=state.get("jurisdiction", "GENERIC"),
            analysis=json.dumps(analysis_summary, indent=2),
        )
        raw = _call_claude(prompt)
        data = _parse_json(raw)

        issues = data.get("issues", [])
        corrections = data.get("corrections", [])
        critique_confidence = float(data.get("confidence", 1.0))

        # critique_score: confidence penalised by issue count
        critique_score = max(0.0, critique_confidence - 0.1 * len(issues))
        state["critique_score"] = round(critique_score, 3)
        state["critique_passed"] = bool(data.get("passed", True))
        state["critique_feedback"] = json.dumps({
            "confidence": critique_confidence,
            "issues": issues,
            "corrections": corrections,
        })

        if not state["critique_passed"]:
            state["retry_count"] = state.get("retry_count", 0) + 1
            flagged_ids = [c.get("clause_id") for c in corrections if c.get("clause_id")]
            logger.warning(
                "[critique_node] FAILED — %d issue(s) found, %d clause(s) flagged for re-analysis: %s — score=%.2f",
                len(issues), len(flagged_ids), flagged_ids, critique_score,
            )
            if critique_score < 0.5:
                logger.warning("[critique_node] low critique_score=%.2f — marking %d clauses for re-analysis",
                               critique_score, len(flagged_ids))
            for issue in issues:
                logger.warning("[critique_node]   issue: %s", issue)
        else:
            logger.info("[critique_node] PASSED — confidence=%.2f score=%.2f retry_count=%d — completed in %.1fs",
                        critique_confidence, critique_score, state.get("retry_count", 0), time.time() - _t0)
    except Exception as exc:
        logger.exception("[critique_node] error")
        state["errors"].append(f"critique_node: {exc}")
        state["critique_passed"] = True
        state["critique_score"] = 1.0
        state["critique_feedback"] = ""
    return state


def score_node(state: AgentState) -> AgentState:
    _t0 = time.time()
    logger.info("[score_node] contract_id=%s", state["contract_id"])
    try:
        risk_levels = [c.get("risk_level", "INFO") for c in state.get("extracted_clauses", [])]
        compliance_flags = state.get("risk_scores", {}).get("_compliance_critical_flags", [])
        missing_high = [
            m.get("clause_type")
            for m in state.get("missing_clauses", [])
            if m.get("importance") == "HIGH"
        ]
        all_flags = compliance_flags + [f"Missing: {t}" for t in missing_high]

        prompt = RISK_SCORE_PROMPT.format(
            risk_levels=", ".join(risk_levels) or "none",
            critical_flags=", ".join(all_flags) or "none",
        )
        raw = _call_claude(prompt)
        data = _parse_json(raw)
        state["overall_risk_score"] = int(data.get("overall_risk_score", 50))
        state["risk_scores"]["_risk_summary"] = data.get("risk_summary", "")
        logger.info("[score_node] overall_risk_score=%d — completed in %.1fs",
                    state["overall_risk_score"], time.time() - _t0)
    except Exception as exc:
        logger.exception("[score_node] error")
        state["errors"].append(f"score_node: {exc}")
        state.setdefault("overall_risk_score", 50)
    return state


def report_node(state: AgentState) -> AgentState:
    import time as _time
    from datetime import datetime, timezone

    logger.info("[report_node] contract_id=%s", state["contract_id"])
    try:
        from app.models.contract import Clause, ClauseType, ContractReport, Jurisdiction, MissingClause, RiskLevel

        def _safe_clause_type(val: str) -> ClauseType:
            try:
                return ClauseType(val)
            except ValueError:
                return ClauseType.OTHER

        def _safe_risk_level(val: str) -> RiskLevel:
            try:
                return RiskLevel(val)
            except ValueError:
                return RiskLevel.INFO

        def _safe_jurisdiction(val: str) -> Jurisdiction:
            try:
                return Jurisdiction(val)
            except ValueError:
                return Jurisdiction.GENERIC

        clauses = []
        for c in state.get("extracted_clauses", []):
            if "compliance_flags" in c:
                continue
            try:
                clauses.append(Clause(
                    id=c.get("id", str(uuid.uuid4())),
                    clause_type=_safe_clause_type(c.get("clause_type", "OTHER")),
                    original_text=c.get("original_text", ""),
                    summary=c.get("summary", ""),
                    risk_level=_safe_risk_level(c.get("risk_level", "INFO")),
                    risk_reason=c.get("risk_reason", ""),
                    redlined_text=c.get("redlined_text"),
                    improvement_suggestion=c.get("improvement_suggestion"),
                    confidence=float(c.get("confidence", 0.5)),
                ))
            except Exception as ce:
                logger.warning("[report_node] skipping malformed clause: %s", ce)

        missing_clauses = []
        for m in state.get("missing_clauses", []):
            try:
                missing_clauses.append(MissingClause(
                    clause_type=_safe_clause_type(m.get("clause_type", "OTHER")),
                    importance=_safe_risk_level(m.get("importance", "LOW")),
                    description=m.get("description", ""),
                    suggested_text=m.get("suggested_text", ""),
                ))
            except Exception as me:
                logger.warning("[report_node] skipping malformed missing clause: %s", me)

        critical_flags = state.get("risk_scores", {}).get("_compliance_critical_flags", [])
        risk_summary = state.get("risk_scores", {}).get("_risk_summary", "Risk analysis completed.")
        quality_score = round(
            sum(c.confidence for c in clauses) / max(len(clauses), 1), 3
        )

        report = ContractReport(
            report_id=state["contract_id"],
            filename=state.get("filename", "unknown.pdf"),
            contract_type=state.get("contract_type", "Other"),
            parties=state.get("parties", []),
            jurisdiction=_safe_jurisdiction(state.get("jurisdiction", "GENERIC")),
            overall_risk_score=state.get("overall_risk_score", 50),
            risk_summary=risk_summary,
            clauses=clauses,
            missing_clauses=missing_clauses,
            critical_flags=critical_flags,
            created_at=datetime.now(timezone.utc),
            processing_time_seconds=round(_time.time() - state.get("start_time", _time.time()), 2),
            filtered_clauses_count=state.get("filtered_clauses_count", 0),
            quality_score=quality_score,
        )
        state["final_report"] = report.model_dump(mode="json")
        logger.info(
            "[report_node] assembled — %d clauses, score=%d, quality=%.2f, filtered=%d",
            len(clauses), report.overall_risk_score, quality_score, report.filtered_clauses_count,
        )
    except Exception as exc:
        logger.exception("[report_node] error")
        state["errors"].append(f"report_node: {exc}")
    return state
