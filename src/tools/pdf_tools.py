import base64
import fitz  # PyMuPDF
import unicodedata
from langchain_core.tools import tool

__all__ = ["_load_pdf_internal", "load_pdf"]


def _sanitize_text(text: str) -> str:
    """Remove invisible directional and zero-width characters that can flip UI alignment.

    Strips Unicode format characters (category Cf) such as LRM/RLM/RLO/LRO, as well as
    common zero-width marks that may be introduced by PDF extraction, without touching
    whitespace or printable content.
    """
    # Remove all characters in Unicode category 'Cf' (format) which includes bidi marks
    cleaned = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    return cleaned

def _load_pdf_internal(base64_data: str) -> str:
    """Decode base64 PDF and return extracted text.
    Focus only on text understanding (no conversion or generation)."""
    try:
        pdf_bytes = base64.b64decode(base64_data)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        parts = []
        for page in doc:
            raw = page.get_text()
            parts.append(_sanitize_text(raw))
        doc.close()
        return "\n\n".join(parts)
    except Exception as e:
        raise ValueError(f"Error processing PDF: {str(e)}")

@tool
def load_pdf(base64_data: str) -> str:
    """Load PDF from base64 string and return extracted text."""
    return _load_pdf_internal(base64_data)
