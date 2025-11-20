# Word MCP Server - Local Startup Guide

## Overview

The **Office-Word-MCP-Server** is a Model Context Protocol (MCP) server for creating, reading, and manipulating Microsoft Word documents through AI assistants. This guide explains how to start it in your local Windows environment.

### Server Architecture

The server is built with **FastMCP** and supports three transport modes:
- **STDIO** (default) - Direct local execution, no network
- **Streamable HTTP** - Modern HTTP-based communication
- **SSE** (Server-Sent Events) - For web compatibility

---

## Quick Start (Recommended)

### Step 1: Navigate to the Server Directory

```powershell
cd "C:\Users\xdyal\OneDrive\Desktop\Source Code\NLP 20251119\jobhunting-agent\Office-Word-MCP-Server"
```

### Step 2: Install Dependencies

Run the interactive setup script (recommended approach):

```powershell
python setup_mcp.py
```

This script will:
- Verify Python 3.8+ is installed ✓
- Create a virtual environment (`.venv`)
- Install all dependencies
- Generate `mcp-config.json`

**During setup**, when prompted:
- Select transport type: Choose **1** for STDIO (default, simplest for local use)
- Or choose **2** for Streamable HTTP if you want network access

### Step 3: Start the Server

#### Option A: Using the Setup Configuration (Recommended)

After running `setup_mcp.py`, activate the virtual environment:

```powershell
.venv\Scripts\activate
```

Then run:

```powershell
python word_mcp_server.py
```

#### Option B: Direct Python Execution

```powershell
python word_mcp_server.py
```

#### Option C: Using Module Entry Point

```powershell
python -m word_document_server.main
```

### Expected Output

When started successfully, you should see:

```
Loading configuration from .env file...
Transport: stdio
Starting Word Document Server with stdio transport...
Server running on stdio transport
```

The server is now ready to accept connections.

---

## Detailed Setup Process

### Prerequisites

- **Python 3.8 or higher** (verify with `python --version`)
- **Windows PowerShell** or Command Prompt
- **pip** package manager

### Full Setup Steps

#### 1. Create Virtual Environment (Manual)

If you prefer manual setup:

```powershell
# Create virtual environment
python -m venv .venv

# Activate it
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### 2. Dependencies Required

The server needs these packages (installed by setup script):

```
fastmcp>=2.8.1          # MCP framework
python-docx>=1.1.2      # Word document manipulation
msoffcrypto-tool>=5.4.2 # Document encryption/decryption
docx2pdf>=0.1.8         # PDF conversion
python-dotenv           # Environment variable management
```

#### 3. Environment Configuration

Create a `.env` file in the Office-Word-MCP-Server directory:

```bash
# Transport Configuration
# Options: stdio (default), streamable-http, sse
MCP_TRANSPORT=stdio

# HTTP/SSE Configuration (if not using stdio)
MCP_HOST=127.0.0.1
MCP_PORT=8000

# Streamable HTTP specific
MCP_PATH=/mcp

# SSE specific  
MCP_SSE_PATH=/sse

# Logging
FASTMCP_LOG_LEVEL=INFO
```

---

## Transport Mode Comparison

| Mode | Use Case | Port | Network Access |
|------|----------|------|-----------------|
| **STDIO** | Local with Claude Desktop | None | No |
| **Streamable HTTP** | Web/network access | 8000+ | Yes |
| **SSE** | Browser-based clients | 8000+ | Yes |

### STDIO Mode (Recommended for Local Development)

- Simplest configuration
- No network listening required
- Works directly with Claude Desktop
- No external tools needed

**Start:**
```powershell
python word_mcp_server.py
```

### Streamable HTTP Mode (For Network Access)

Set environment variables:
```powershell
$env:MCP_TRANSPORT="streamable-http"
$env:MCP_HOST="127.0.0.1"
$env:MCP_PORT="9000"
$env:MCP_PATH="/mcp"
```

Then run:
```powershell
python word_mcp_server.py
```

Server accessible at: `http://127.0.0.1:9000/mcp`

### SSE Mode (For Web Clients)

Set environment variables:
```powershell
$env:MCP_TRANSPORT="sse"
$env:MCP_HOST="0.0.0.0"
$env:MCP_PORT="9000"
$env:MCP_SSE_PATH="/sse"
```

Then run:
```powershell
python word_mcp_server.py
```

Server accessible at: `http://0.0.0.0:9000/sse`

---

## Integration with Claude Desktop

### 1. Locate Claude Configuration File

On Windows, the config is at:
```
%APPDATA%\Claude\claude_desktop_config.json
```

Or in File Explorer:
```
C:\Users\<YourUsername>\AppData\Roaming\Claude\claude_desktop_config.json
```

### 2. Add Server Configuration

Add this to the `mcpServers` section (replace paths with yours):

```json
{
  "mcpServers": {
    "word-document-server": {
      "command": "C:\\Users\\xdyal\\OneDrive\\Desktop\\Source Code\\NLP 20251119\\jobhunting-agent\\Office-Word-MCP-Server\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\xdyal\\OneDrive\\Desktop\\Source Code\\NLP 20251119\\jobhunting-agent\\Office-Word-MCP-Server\\word_mcp_server.py"],
      "env": {
        "PYTHONPATH": "C:\\Users\\xdyal\\OneDrive\\Desktop\\Source Code\\NLP 20251119\\jobhunting-agent\\Office-Word-MCP-Server",
        "MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```

### 3. Restart Claude Desktop

Close and reopen Claude for Desktop to load the configuration.

---

## Testing the Server

### 1. Verify Server is Running

In PowerShell, you should see the output confirming the transport type.

### 2. Test with Claude Desktop

Once configured:
- Open Claude for Desktop
- You should see "word-document-server" in the available tools
- Try: "Create a new Word document called test.docx"

### 3. Manual Testing (Streamable HTTP Mode)

If using Streamable HTTP, test with:

```powershell
$uri = "http://127.0.0.1:9000/mcp"
Invoke-RestMethod -Uri $uri -Method POST
```

---

## Core Features Available

Once running, these document operations are available:

### Document Management
- Create, copy, and convert Word documents
- Extract text and document structure
- List available documents
- Convert to PDF

### Content Creation
- Add headings, paragraphs, tables
- Insert images and page breaks
- Add bulleted/numbered lists
- Add footnotes and endnotes

### Text Formatting
- Bold, italic, underline, colors
- Font customization
- Search and replace
- Custom styles

### Table Operations
- Create and format tables
- Merge cells, set alignment
- Cell padding and shading
- Column width management
- Alternating row colors

### Advanced Features
- Document protection
- Comment extraction
- Document validation
- Content replacement with anchors

---

## Troubleshooting

### Issue: "Python not found"

**Solution:**
```powershell
# Use full path if needed
C:\Python311\python.exe word_mcp_server.py

# Or check Python installation
python --version
```

### Issue: "No module named 'fastmcp'"

**Solution:** Install dependencies
```powershell
.venv\Scripts\activate
pip install -r requirements.txt
```

### Issue: "Permission denied" on .venv

**Solution:**
```powershell
# Delete and recreate virtual environment
Remove-Item -Recurse -Force .venv
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Issue: Server exits with "transport error"

**Solution:** Check environment variables
```powershell
# View current settings
Get-ChildItem env:MCP*

# Clear if needed
Remove-Item env:MCP_TRANSPORT

# Use default
python word_mcp_server.py
```

### Issue: Port already in use (HTTP/SSE modes)

**Solution:** Change the port
```powershell
$env:MCP_PORT="9001"
python word_mcp_server.py
```

---

## Project Structure

```
Office-Word-MCP-Server/
├── word_mcp_server.py              # Entry point script
├── word_document_server/
│   ├── main.py                     # FastMCP server initialization
│   ├── tools/                      # Tool implementations
│   │   ├── document_tools.py       # Create, copy, get info
│   │   ├── content_tools.py        # Add paragraphs, tables, etc.
│   │   ├── format_tools.py         # Styling and formatting
│   │   ├── protection_tools.py     # Document security
│   │   ├── footnote_tools.py       # Footnotes/endnotes
│   │   └── comment_tools.py        # Comment extraction
│   ├── core/                       # Core functionality
│   └── utils/                      # Utility functions
├── setup_mcp.py                    # Interactive setup script
├── requirements.txt                # Python dependencies
├── pyproject.toml                  # Package metadata
├── mcp-config.json                 # MCP server configuration
└── .env                            # Environment variables (created by setup)
```

---

## Advanced: Running with Specific Python Version

If you have multiple Python versions:

```powershell
# List available Python versions
py -0

# Create venv with specific version
py -3.11 -m venv .venv

# Or manually specify interpreter
"C:\Program Files\Python311\python.exe" word_mcp_server.py
```

---

## Next Steps

1. **Start the server:** `python word_mcp_server.py`
2. **Configure Claude Desktop** with the MCP config
3. **Test with sample prompts:**
   - "Create a document called resume.docx"
   - "Add a heading 'Summary' to the document"
   - "Create a table with 3 rows and 3 columns"

4. **Explore the full API** in README.md for all available operations

---

## Support & Documentation

- **Full README:** See `README.md` for complete feature documentation
- **Render Deployment:** See `RENDER_DEPLOYMENT.md` for cloud deployment
- **Usage Examples:** See `usage.md` for quick start examples
- **GitHub:** https://github.com/GongRzhe/Office-Word-MCP-Server

---

## Key Takeaways

✅ **Fastest Start:** `python setup_mcp.py` → `python word_mcp_server.py`

✅ **Default Transport:** STDIO (no network, works with Claude Desktop)

✅ **All Dependencies:** Automatically installed by setup script

✅ **Configuration:** Generated in `mcp-config.json` for Claude Desktop

✅ **Multiple Transports:** STDIO, Streamable HTTP, or SSE as needed
