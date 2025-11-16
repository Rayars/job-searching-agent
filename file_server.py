"""
Simple HTTP server to serve HTML files from document_output folder.
This allows Agent Chat UI frontend to download generated HTML files.

Run: python file_server.py
Access: http://localhost:8000/download/yyyyMMddhhmmss.html
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import os
from pathlib import Path

app = FastAPI()

# Define the document output directory
DOCUMENT_OUTPUT_DIR = Path(__file__).parent / "document_output"

# Ensure the directory exists
DOCUMENT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Mount static files (document_output folder) to serve HTML files
app.mount("/static", StaticFiles(directory=str(DOCUMENT_OUTPUT_DIR)), name="static")


@app.get("/download/{filename}")
async def download_file(filename: str):
    """
    Download a file from the document_output folder.
    Example: GET /download/20251116143022.html or /download/20251116143022.pdf or /download/20251116143022.docx
    """
    # Security: only allow .html, .pdf, and .docx files and prevent directory traversal
    if not (filename.endswith(".html") or filename.endswith(".pdf") or filename.endswith(".docx")):
        raise HTTPException(status_code=400, detail="Only .html, .pdf, and .docx files are allowed")
    
    if ".." in filename or "/" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    file_path = DOCUMENT_OUTPUT_DIR / filename
    
    # Check if file exists
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Determine media type based on file extension
    if filename.endswith(".pdf"):
        media_type = "application/pdf"
    elif filename.endswith(".docx"):
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    else:
        media_type = "text/html"
    
    # Return file as attachment
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type=media_type
    )


@app.get("/list")
async def list_files():
    """List all HTML, PDF, and DOCX files available for download."""
    files = []
    if DOCUMENT_OUTPUT_DIR.exists():
        for file in sorted(DOCUMENT_OUTPUT_DIR.glob("*.*"), reverse=True):
            if file.suffix in ['.html', '.pdf', '.docx']:
                files.append({
                    "filename": file.name,
                    "type": file.suffix[1:].upper(),
                    "size": file.stat().st_size,
                    "created": file.stat().st_mtime,
                    "download_url": f"/download/{file.name}"
                })
    return {"files": files}


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    print("Starting file server on http://localhost:8000")
    print(f"Document output directory: {DOCUMENT_OUTPUT_DIR}")
    print("Available endpoints:")
    print("  - GET /download/<filename>.html  : Download HTML file")
    print("  - GET /download/<filename>.pdf   : Download PDF file")
    print("  - GET /download/<filename>.docx  : Download DOCX file")
    print("  - GET /list                      : List all available files")
    print("  - GET /health                    : Health check")
    uvicorn.run(app, host="0.0.0.0", port=8000)
