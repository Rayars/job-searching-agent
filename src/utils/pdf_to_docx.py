# src/utils/pdf_to_docx.py

import io
import tempfile
import os
from typing import Union
from pdf2docx import Converter

def pdf_to_docx(pdf_content: Union[bytes, io.BytesIO]) -> bytes:
    """
    Convert PDF content to DOCX content and return the complete DOCX file as bytes.
    
    Args:
        pdf_content (bytes or BytesIO): The complete PDF file content in memory
        
    Returns:
        bytes: The complete DOCX file content as bytes
    """
    # Handle both bytes and BytesIO input
    if isinstance(pdf_content, bytes):
        pdf_bytes = pdf_content
    elif isinstance(pdf_content, io.BytesIO):
        pdf_bytes = pdf_content.getvalue()
    else:
        raise ValueError("pdf_content must be bytes or BytesIO")
    
    # Create temporary files for the conversion process
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_pdf:
        temp_pdf_path = temp_pdf.name
    
    with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as temp_docx:
        temp_docx_path = temp_docx.name
    
    try:
        # Write PDF bytes to temporary file
        with open(temp_pdf_path, 'wb') as f:
            f.write(pdf_bytes)
        
        # Convert PDF to DOCX using pdf2docx
        cv = Converter(temp_pdf_path)
        cv.convert(temp_docx_path, start=0, end=None)
        cv.close()
        
        # Read the complete DOCX file as bytes
        with open(temp_docx_path, 'rb') as f:
            docx_bytes = f.read()
        
        return docx_bytes
        
    except Exception as e:
        raise RuntimeError(f"Failed to convert PDF to DOCX: {e}")
        
    finally:
        # Clean up temporary files
        for temp_file in [temp_pdf_path, temp_docx_path]:
            try:
                os.unlink(temp_file)
            except OSError:
                pass  # File might not exist or already deleted