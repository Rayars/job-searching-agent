"""
Test download functionality for Word documents.
"""
import pytest
import requests
import os
from pathlib import Path
import sys
import asyncio
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from word_document_server.tools.document_tools import get_document_download_info

async def test_get_download_info():
    """Test getting download information for a document."""
    # Create a test document
    filename = "download_info_test.docx"
    file_path = Path(filename)
    
    # Create a simple document
    from docx import Document
    doc = Document()
    doc.add_paragraph("Download info test document")
    doc.save(filename)
    
    try:
        # Get download info
        result_json = await get_document_download_info(filename)
        result = json.loads(result_json)
        
        # Verify response structure
        assert "filename" in result
        assert "success" in result
        assert "download_url" in result
        assert result["success"] is True
        assert result["filename"] == filename
        assert "127.0.0.1:9000/download" in result["download_url"]
        
        print(f"✓ Download info: {result}")
    finally:
        # Cleanup
        if file_path.exists():
            file_path.unlink()

def test_download_endpoint():
    """Test the HTTP download endpoint."""
    # Use the existing download_test.docx
    filename = "download_test.docx"
    file_path = Path(filename)
    
    # Verify file exists
    if not file_path.exists():
        pytest.skip(f"Test file {filename} does not exist")
    
    # Test download URL
    download_url = f"http://127.0.0.1:9000/download/{filename}"
    
    try:
        # Make request
        response = requests.get(download_url, timeout=10)
        
        # Verify response
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        assert len(response.content) > 0, "Downloaded file is empty"
        assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        
        # Verify content length matches
        actual_size = file_path.stat().st_size
        downloaded_size = len(response.content)
        assert downloaded_size == actual_size, f"Size mismatch: {downloaded_size} != {actual_size}"
        
        print(f"✓ Successfully downloaded {filename} ({downloaded_size} bytes)")
        
    except requests.exceptions.ConnectionError:
        pytest.skip("MCP server is not running on port 9000")

def test_download_nonexistent_file():
    """Test downloading a file that doesn't exist."""
    download_url = "http://127.0.0.1:9000/download/nonexistent_file.docx"
    
    try:
        response = requests.get(download_url, timeout=10)
        
        # Should return 404
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        
        print("✓ Correctly returned 404 for nonexistent file")
        
    except requests.exceptions.ConnectionError:
        pytest.skip("MCP server is not running on port 9000")

if __name__ == "__main__":
    print("Testing download functionality...")
    print()
    
    print("1. Testing get_document_download_info...")
    asyncio.run(test_get_download_info())
    print()
    
    print("2. Testing download endpoint...")
    test_download_endpoint()
    print()
    
    print("3. Testing nonexistent file handling...")
    test_download_nonexistent_file()
    print()
    
    print("All download tests passed! ✓")
