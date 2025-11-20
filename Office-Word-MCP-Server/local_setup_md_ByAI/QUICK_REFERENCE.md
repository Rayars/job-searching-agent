# Word MCP Server - Quick Reference Card

## Start Server in 3 Steps

```powershell
# Step 1: Navigate to server directory
cd "C:\Users\xdyal\OneDrive\Desktop\Source Code\NLP 20251119\jobhunting-agent\Office-Word-MCP-Server"

# Step 2: Activate virtual environment (first time setup below)
.venv\Scripts\activate

# Step 3: Run server
python word_mcp_server.py
```

---

## First Time Setup (5 minutes)

### Option A: Automatic Setup (Recommended)
```powershell
python setup_mcp.py
# Choose: 1 (STDIO transport - default)
# Follow prompts
```

### Option B: Manual Setup
```powershell
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy example env file
copy .env.example .env

# Run server
python word_mcp_server.py
```

---

## Server States

| What You See | Status | Action |
|--------------|--------|--------|
| `Server running on stdio transport` | ✅ Ready | Use with Claude Desktop |
| `Server running on streamable-http transport at http://127.0.0.1:9000/mcp` | ✅ Ready | Access via HTTP |
| `Error: No module named 'fastmcp'` | ❌ Error | Run: `pip install -r requirements.txt` |
| Hangs or no output | ❌ Waiting | Try different transport mode |

---

## Transport Modes

### STDIO (Default - Recommended)
```powershell
# Automatically set by setup_mcp.py
python word_mcp_server.py
# Works with Claude Desktop directly
```

### Streamable HTTP
```powershell
$env:MCP_TRANSPORT="streamable-http"
$env:MCP_PORT="9000"
python word_mcp_server.py
# Accessible at: http://127.0.0.1:9000/mcp
```

### SSE (Server-Sent Events)
```powershell
$env:MCP_TRANSPORT="sse"
$env:MCP_PORT="9000"
python word_mcp_server.py
# Accessible at: http://127.0.0.1:9000/sse
```

---

## Environment Variables Reference

```powershell
# View all MCP settings
Get-ChildItem env:MCP*
Get-ChildItem env:FASTMCP*

# Set for current session (Windows PowerShell)
$env:MCP_TRANSPORT="stdio"
$env:MCP_HOST="127.0.0.1"
$env:MCP_PORT="9000"
$env:MCP_PATH="/mcp"
$env:FASTMCP_LOG_LEVEL="INFO"

# Or use .env file (recommended)
# Create file: Office-Word-MCP-Server\.env
```

---

## Common Commands

### Verify Installation
```powershell
python --version          # Should be 3.8+
pip list | grep fastmcp   # Should show fastmcp version
pip list | grep python-docx  # Should show python-docx
```

### Check Server Health
```powershell
# For HTTP/SSE modes only
curl http://127.0.0.1:9000/health
```

### Kill Running Server
```powershell
# Find process
Get-Process python | Where-Object {$_.MainWindowTitle -match "word"} | Stop-Process
```

### View Dependencies
```powershell
pip freeze | grep -E "fastmcp|python-docx|docx2pdf|msoffcrypto"
```

---

## Directory Paths (Auto-Created)

- **Virtual Environment:** `.venv/` (created by setup)
- **Config:** `mcp-config.json` (generated)
- **Logs:** Printed to console (if `FASTMCP_LOG_LEVEL=INFO`)
- **Documents:** Current directory by default

---

## Claude Desktop Integration

### 1. Edit Config File
Windows location:
```
%APPDATA%\Claude\claude_desktop_config.json
```

### 2. Add This Section
```json
{
  "mcpServers": {
    "word-document-server": {
      "command": "python",
      "args": ["C:\\..\\word_mcp_server.py"]
    }
  }
}
```

### 3. Restart Claude Desktop

---

## Troubleshooting Checklist

- [ ] Python 3.8+ installed? `python --version`
- [ ] Virtual environment activated? (should see `.venv` prefix in shell)
- [ ] Dependencies installed? `pip list` should show fastmcp
- [ ] `.env` file exists in server directory? (optional but recommended)
- [ ] No process using port 9000? (for HTTP modes)
- [ ] Claude Desktop restarted after config change?

---

## File Locations

```
Server Directory:
C:\Users\xdyal\OneDrive\Desktop\Source Code\NLP 20251119\jobhunting-agent\Office-Word-MCP-Server

Key Files:
├── word_mcp_server.py           ← Run this
├── setup_mcp.py                 ← Run for initial setup
├── requirements.txt             ← Dependencies
├── .env                         ← Configuration (created)
├── mcp-config.json              ← MCP config (created)
└── word_document_server/main.py ← Server logic
```

---

## Quick Test: Create Your First Document

Once server is running, in Claude Desktop:

**Prompt 1:**
```
Create a new Word document called "test.docx" with the title "My Test Document"
```

**Prompt 2:**
```
Add a heading "Introduction" to the test.docx document
```

**Prompt 3:**
```
Add a paragraph with some sample text
```

---

## Performance Notes

- **First Run:** Might take 10-15 seconds (cold start)
- **Subsequent Runs:** 2-3 seconds startup
- **Memory Usage:** ~80-150 MB for the server process
- **CPU:** Minimal when idle

---

## Useful Links

- **Original Repository:** https://github.com/GongRzhe/Office-Word-MCP-Server
- **FastMCP Docs:** https://github.com/modelcontextprotocol/python-sdk
- **Model Context Protocol:** https://modelcontextprotocol.io/

---

## Windows-Specific Tips

### Activate Venv Aliases
Add to PowerShell profile for easier activation:
```powershell
# Run: notepad $profile
function Activate-WordMCP {
    & ".\Office-Word-MCP-Server\.venv\Scripts\Activate.ps1"
}
```

### Run as Administrator (if needed)
```powershell
Start-Process powershell -Verb RunAs
# Then run: python word_mcp_server.py
```

### Allow Scripts Execution (if blocked)
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Emergency Reset

If something breaks:

```powershell
# Remove virtual environment
Remove-Item -Recurse -Force .venv

# Re-run setup
python setup_mcp.py
```

---

**Last Updated:** November 20, 2025
**Version:** Based on Office-Word-MCP-Server v1.1.10
