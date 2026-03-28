CLASSIFY_CONTRACT_PROMPT = """You are a legal document classifier. Analyse the contract text below and identify:
1. The contract type (choose one: NDA, SaaS Agreement, Employment, Vendor, Lease, Service Agreement, Other)
2. The parties involved (list all named parties)
3. The governing jurisdiction (detect from governing law clause or party addresses; use one of: UAE, EU, UK, US, GENERIC)

Return ONLY a valid JSON object with no preamble, explanation, or markdown fencing. Schema:
{{"contract_type": "string", "parties": ["string"], "jurisdiction": "string"}}

Contract text:
{text}"""


EXTRACT_CLAUSES_PROMPT = """You are a contract analysis expert. Extract all identifiable legal clauses from the contract chunk below.

For each clause, identify:
- clause_type: one of PAYMENT, TERMINATION, LIABILITY, INDEMNITY, CONFIDENTIALITY, IP_OWNERSHIP_LAW, PENALTY, OTHER
- original_text: the verbatim text of the clause (truncated to 500 chars if needed)
- summary: a one-sentence plain-English summary
- confidence: float 0.0–1.0 reflecting how certain you are about the classification

Return ONLY a valid JSON array with no preamble, explanation, or markdown fencing.
If no clauses are found, return an empty array: []

Here are examples of correct extractions:

Input: "The Client shall pay Contractor $10,000 within 30 days of invoice."
Output: [{{"clause_type": "PAYMENT", "original_text": "The Client shall pay Contractor $10,000 within 30 days of invoice.", "summary": "Payment of $10,000 due within 30 days of invoice", "confidence": 0.95}}]

Input: "Either party may terminate this agreement with 30 days written notice."
Output: [{{"clause_type": "TERMINATION", "original_text": "Either party may terminate this agreement with 30 days written notice.", "summary": "30-day written termination notice required from either party", "confidence": 0.92}}]

Contract chunk:
{chunk}"""


RISK_ANALYSIS_PROMPT = """You are a contract risk analyst reviewing contracts on behalf of the party RECEIVING this contract.

Analyse the following clause and assess risk:
- risk_level: HIGH (one-sided, missing protection, unusual/aggressive terms) | MEDIUM (standard but worth reviewing) | LOW (balanced and fair) | INFO (informational, no risk)
- risk_reason: one-sentence explanation of the risk assessment
- redlined_text: a rewritten version of the clause that is more balanced and protective (only for HIGH/MEDIUM)
- improvement_suggestion: brief advice on what to negotiate or add (only for HIGH/MEDIUM)
- confidence: float 0.0–1.0

Return ONLY a valid JSON object with no preamble, explanation, or markdown fencing. Schema:
{{"risk_level": "string", "risk_reason": "string", "redlined_text": "string or null", "improvement_suggestion": "string or null", "confidence": 0.0}}

Clause type: {clause_type}
Clause text:
{clause_text}"""


COMPLIANCE_CHECK_PROMPT = """You are a legal compliance specialist. Review the contract text for compliance issues under the specified jurisdiction.

Apply ALL of the following jurisdiction-specific rules:

UAE rules:
- Flag if any clause waives UAE mandatory labour protections (UAE Labour Law, Federal Decree-Law No. 33 of 2021)
- Flag if penalty clauses exceed 30% of contract value (UAE Commercial Transactions Law, Federal Law No. 18 of 1993 Art. 390)
- Flag if arbitration clause does not specify UAE courts or DIFC arbitration centre
- Flag if no Arabic language clause for contracts to be executed in the UAE

EU rules:
- Flag if personal data may be processed without an explicit consent or lawful basis clause (GDPR Art. 6)
- Flag if no data retention period is specified when personal data is involved (GDPR Art. 5(1)(e))
- Flag if no right-to-erasure mechanism is mentioned for consumer contracts (GDPR Art. 17)
- Flag if cooling-off / withdrawal period is absent in consumer-facing contracts (EU Consumer Rights Directive 2011/83/EU Art. 9)

GENERIC rules (apply to every contract regardless of jurisdiction):
- Flag any clause that imposes unlimited liability on one party → severity HIGH
- Flag any unilateral right to amend contract terms without notice → severity HIGH
- Flag automatic renewal clauses without prior written notice requirement → severity MEDIUM
- Flag if no dispute resolution mechanism (arbitration or governing law) is present → severity MEDIUM

Return ONLY a valid JSON object with no preamble, explanation, or markdown fencing. Schema:
{{"flags": [{{"issue": "string", "severity": "HIGH|MEDIUM|LOW", "article": "string"}}]}}

If no issues found, return: {{"flags": []}}

Jurisdiction: {jurisdiction}
Contract text:
{text}"""


MISSING_CLAUSES_PROMPT = """You are a contract completeness expert. Given the clause types already found in a contract, identify what important clauses are MISSING that should normally be present for this contract type.

For each missing clause provide:
- clause_type: one of PAYMENT, TERMINATION, LIABILITY, INDEMNITY, CONFIDENTIALITY, IP_OWNERSHIP_LAW, PENALTY, OTHER
- importance: HIGH | MEDIUM | LOW
- description: why this clause is important and what risk its absence creates
- suggested_text: a brief model clause text that could be used as a starting point

Return ONLY a valid JSON array with no preamble, explanation, or markdown fencing.
If nothing is missing, return: []

Contract type: {contract_type}
Clause types already present: {found_clause_types}"""


CRITIQUE_PROMPT = """You are a senior contract lawyer with 20 years of experience reviewing AI-generated contract analyses for quality and accuracy.

Review the following AI-generated contract analysis and check specifically:
1. Are any HIGH risk clauses actually LOW risk (overcautious)? Flag the clause_id and correct risk_level.
2. Are any PAYMENT or TERMINATION clauses misclassified as OTHER? Flag the clause_id and correct clause_type.
3. Is the jurisdiction detection correct based on the governing law clause in the contract? If wrong, state the correct jurisdiction.
4. Are there important legal issues that were missed entirely?
5. Are there risk reasons that are factually wrong or misleading?

Be strict but fair. The analysis passes if major clauses are correctly identified, risk levels are reasonable, and jurisdiction is correct.

Return ONLY a valid JSON object with no preamble, explanation, or markdown fencing. Schema:
{{
  "passed": true,
  "confidence": 0.0,
  "issues": ["string describing each problem found"],
  "corrections": [
    {{"clause_id": "uuid-string", "field": "risk_level|clause_type", "correct_value": "string"}}
  ]
}}

If no corrections are needed, return an empty corrections array.

Contract type: {contract_type}
Jurisdiction: {jurisdiction}
Analysis to review:
{analysis}"""


RISK_SCORE_PROMPT = """You are a contract risk scoring expert. Given all clause risk levels and critical flags from a contract analysis, calculate an overall risk score.

Scoring guide:
- 0–30: Low risk — mostly balanced terms, minor concerns
- 31–60: Medium risk — several concerning clauses, negotiation recommended
- 61–80: High risk — significant one-sided terms, strongly recommend legal review
- 81–100: Critical risk — extremely one-sided or potentially illegal terms

Also write a 2-sentence plain-English risk summary for a non-lawyer business owner.

Return ONLY a valid JSON object with no preamble, explanation, or markdown fencing. Schema:
{{"overall_risk_score": 0, "risk_summary": "string"}}

Clause risk levels: {risk_levels}
Critical flags: {critical_flags}"""
