import logging
from pathlib import Path

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


def pdf_to_markdown(path: Path) -> str:
    """Convert a resume PDF to a Markdown-like string suitable for LLM processing."""
    try:
        doc = fitz.open(str(path))
    except fitz.FileDataError as e:
        raise ValueError(
            f"Could not open PDF '{path}'. "
            "The file may be corrupt, encrypted, or password-protected."
        ) from e

    if doc.is_encrypted:
        doc.close()
        raise ValueError(
            f"PDF '{path}' is password-protected. "
            "Please provide an unlocked copy of your resume."
        )

    if doc.page_count == 0:
        doc.close()
        raise ValueError(f"PDF '{path}' contains no pages.")

    logger.debug("Extracting text from %d page(s): %s", doc.page_count, path.name)

    pages = []
    for page_num, page in enumerate(doc, 1):
        try:
            blocks = page.get_text("dict")["blocks"]
        except Exception as e:
            logger.warning("Skipping page %d — could not extract text: %s", page_num, e)
            continue

        lines = []
        for block in blocks:
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                spans = line.get("spans", [])
                if not spans:
                    continue
                text = " ".join(s["text"].strip() for s in spans if s["text"].strip())
                if not text:
                    continue
                # Heuristic: treat large or bold text as section headings
                size = spans[0].get("size", 10)
                bold = spans[0].get("flags", 0) & 2
                if size >= 14 or (bold and size >= 12):
                    lines.append(f"\n## {text}\n")
                elif bold:
                    lines.append(f"\n**{text}**\n")
                else:
                    lines.append(text)
        pages.append("\n".join(lines))

    doc.close()
    result = "\n\n".join(pages)

    if not result.strip():
        raise ValueError(
            f"PDF '{path}' appears to contain no extractable text. "
            "It may be a scanned image — please use a text-based PDF."
        )

    return result
