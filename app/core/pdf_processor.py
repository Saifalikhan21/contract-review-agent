import logging
import os
import re
from typing import List

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

# Regex patterns for clause boundary detection
_CLAUSE_BOUNDARY = re.compile(
    r"""
    (?:^|\n)                          # start of line
    (?:
        \d+(?:\.\d+)*\.?\s+[A-Z]     # numbered: 1. Title or 1.1 Title
        | [A-Z]{4,}(?:\s+[A-Z]{2,})* # ALL CAPS headings (min 4 chars)
        | (?:WHEREAS|NOW\s+THEREFORE|IN\s+WITNESS\s+WHEREOF)
        | (?:Article|Section|Clause|Schedule|Exhibit|Annex)\s+\d+
    )
    """,
    re.VERBOSE | re.MULTILINE,
)

_APPROX_CHARS_PER_TOKEN = 4
_MIN_CHUNK_TOKENS = 200
_MAX_CHUNK_TOKENS = 800
_MIN_CHARS = _MIN_CHUNK_TOKENS * _APPROX_CHARS_PER_TOKEN   # 800
_MAX_CHARS = _MAX_CHUNK_TOKENS * _APPROX_CHARS_PER_TOKEN   # 3200


class PDFProcessor:
    def extract_text(self, pdf_path: str) -> str:
        """Extract and clean text from a PDF file using PyMuPDF."""
        doc = fitz.open(pdf_path)
        try:
            if doc.is_encrypted:
                if not doc.authenticate(""):
                    logger.warning("PDF %s is encrypted and could not be decrypted", pdf_path)
                    return ""
            pages: List[str] = []
            for page in doc:
                pages.append(page.get_text("text"))
            raw = "\n".join(pages)
        finally:
            doc.close()

        return self._clean_text(raw)

    def _clean_text(self, text: str) -> str:
        text = text.encode("utf-8", errors="replace").decode("utf-8")
        text = re.sub(r"\r\n|\r", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)          # collapse horizontal whitespace
        text = re.sub(r"\n{3,}", "\n\n", text)        # max 2 consecutive newlines
        text = re.sub(r" \n", "\n", text)             # trailing spaces before newline
        return text.strip()

    def chunk_by_clauses(self, text: str, page_count: int = 10) -> List[str]:
        """Split contract text into clause-sized chunks.

        Overlap is skipped for short contracts (< 5 pages) to reduce chunk
        count by ~30% and speed up extraction.
        """
        boundaries = [m.start() for m in _CLAUSE_BOUNDARY.finditer(text)]

        if not boundaries:
            return self._split_by_size(text)

        # Build raw segments from boundary positions
        raw_segments: List[str] = []
        for i, start in enumerate(boundaries):
            end = boundaries[i + 1] if i + 1 < len(boundaries) else len(text)
            segment = text[start:end].strip()
            if segment:
                raw_segments.append(segment)

        # Prepend any text that appears before the first boundary
        preamble = text[: boundaries[0]].strip()
        if preamble:
            raw_segments.insert(0, preamble)

        chunks: List[str] = []
        for segment in raw_segments:
            if len(segment) < _MIN_CHARS and chunks:
                # Merge tiny segment into previous chunk
                chunks[-1] = chunks[-1] + "\n" + segment
            elif len(segment) > _MAX_CHARS:
                chunks.extend(self._split_by_size(segment))
            else:
                chunks.append(segment)

        if page_count < 5:
            logger.debug("[pdf_processor] short contract (%d pages) — skipping overlap", page_count)
            return chunks
        return self._apply_overlap(chunks)

    def _split_by_size(self, text: str) -> List[str]:
        """Fallback: split oversized text at sentence boundaries."""
        sentences = re.split(r"(?<=[.!?])\s+", text)
        chunks: List[str] = []
        current = ""
        for sentence in sentences:
            if len(current) + len(sentence) > _MAX_CHARS and current:
                chunks.append(current.strip())
                current = sentence
            else:
                current = (current + " " + sentence).strip()
        if current:
            chunks.append(current.strip())
        return chunks

    def _apply_overlap(self, chunks: List[str]) -> List[str]:
        """Prepend the last sentence of chunk[i-1] to chunk[i]."""
        if len(chunks) <= 1:
            return chunks
        result = [chunks[0]]
        for i in range(1, len(chunks)):
            last_sentence = self._last_sentence(chunks[i - 1])
            result.append((last_sentence + " " + chunks[i]).strip())
        return result

    def _last_sentence(self, text: str) -> str:
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        return parts[-1] if parts else ""

    def extract_metadata(self, pdf_path: str) -> dict:
        """Return basic metadata about the PDF."""
        doc = fitz.open(pdf_path)
        try:
            is_encrypted = doc.is_encrypted
            page_count = doc.page_count
            has_images = any(
                len(page.get_images()) > 0 for page in doc
            )
        finally:
            doc.close()

        file_size_kb = round(os.path.getsize(pdf_path) / 1024, 2)
        return {
            "page_count": page_count,
            "file_size_kb": file_size_kb,
            "has_images": has_images,
            "is_encrypted": is_encrypted,
        }
