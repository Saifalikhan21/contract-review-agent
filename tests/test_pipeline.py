"""
Smoke tests for the contract review pipeline foundation.
Full integration tests come in Week 4.
"""
import pytest

from app.core.pdf_processor import PDFProcessor

SAMPLE_CONTRACT = """
NON-DISCLOSURE AGREEMENT

This Agreement is entered into as of January 1, 2025, between Acme Corp ("Disclosing Party")
and Beta Ltd ("Receiving Party").

1. CONFIDENTIALITY OBLIGATIONS

The Receiving Party agrees to maintain the confidentiality of all Confidential Information
disclosed by the Disclosing Party. The Receiving Party shall not disclose any Confidential
Information to third parties without prior written consent.

2. DEFINITION OF CONFIDENTIAL INFORMATION

Confidential Information means any data or information that is proprietary to the Disclosing
Party and not generally known to the public, including but not limited to business strategies,
technical specifications, customer lists, and financial data.

3. TERM AND TERMINATION

This Agreement shall remain in effect for a period of three (3) years from the Effective Date.
Either party may terminate this Agreement upon thirty (30) days written notice.

4. PAYMENT TERMS

The Receiving Party agrees to pay a monthly fee of USD 5,000 for access to the Confidential
Information. Payment is due within 30 days of invoice.

5. LIMITATION OF LIABILITY

IN NO EVENT SHALL EITHER PARTY BE LIABLE FOR ANY INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES ARISING FROM THIS AGREEMENT, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGES.

6. GOVERNING LAW

This Agreement shall be governed by and construed in accordance with the laws of the
State of New York, United States of America.

IN WITNESS WHEREOF, the parties have executed this Agreement as of the date first written above.

Acme Corp                           Beta Ltd
By: ___________________             By: ___________________
Name: John Smith                    Name: Jane Doe
Title: CEO                          Title: CTO
"""


class TestPDFProcessor:
    def setup_method(self) -> None:
        self.processor = PDFProcessor()

    def test_chunk_by_clauses_returns_chunks(self) -> None:
        chunks = self.processor.chunk_by_clauses(SAMPLE_CONTRACT)
        assert isinstance(chunks, list)
        assert len(chunks) > 0

    def test_chunks_are_non_empty(self) -> None:
        chunks = self.processor.chunk_by_clauses(SAMPLE_CONTRACT)
        for chunk in chunks:
            assert isinstance(chunk, str)
            assert len(chunk.strip()) > 0

    def test_chunks_cover_key_clauses(self) -> None:
        chunks = self.processor.chunk_by_clauses(SAMPLE_CONTRACT)
        combined = " ".join(chunks).lower()
        assert "confidentiality" in combined
        assert "termination" in combined or "term" in combined
        assert "payment" in combined

    def test_clean_text_removes_excessive_whitespace(self) -> None:
        dirty = "Hello   World\n\n\n\nNext  line"
        cleaned = self.processor._clean_text(dirty)
        assert "   " not in cleaned
        assert "\n\n\n" not in cleaned

    def test_chunk_empty_text(self) -> None:
        chunks = self.processor.chunk_by_clauses("")
        assert isinstance(chunks, list)

    def test_chunk_short_text(self) -> None:
        chunks = self.processor.chunk_by_clauses("This is a very short contract.")
        assert isinstance(chunks, list)
        assert len(chunks) >= 1
