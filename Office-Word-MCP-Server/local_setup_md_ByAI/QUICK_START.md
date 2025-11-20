# Word MCP Server - Quick Start Guide

## ⚡ 30-Second Start

```powershell
cd "C:\Users\xdyal\OneDrive\Desktop\Source Code\NLP 20251119\jobhunting-agent\Office-Word-MCP-Server"
.\.venv\Scripts\python.exe word_mcp_server.py
```

**Expected Output:**
```
Loading configuration from .env file...
Transport: stdio
Starting Word Document Server with stdio transport...
Server running on stdio transport
```

✅ Server is now running and ready to use!

---

## 🚀 First Time Setup (Already Done!)

Your environment is already configured with:
- ✅ Python 3.13.7
- ✅ Virtual environment (`.venv/`)
- ✅ All dependencies installed (fastmcp, python-docx, etc.)
- ✅ Configuration file (`mcp-config.json`)
- ✅ Environment file (`.env`)

---

## 🔄 How to Run the Server

### Method 1: Direct Run (Recommended)
```powershell
cd "C:\Users\xdyal\OneDrive\Desktop\Source Code\NLP 20251119\jobhunting-agent\Office-Word-MCP-Server"
.\.venv\Scripts\python.exe word_mcp_server.py
```

### Method 2: Activate Virtual Environment First
```powershell
cd "C:\Users\xdyal\OneDrive\Desktop\Source Code\NLP 20251119\jobhunting-agent\Office-Word-MCP-Server"
.\.venv\Scripts\activate
python word_mcp_server.py
```

### Method 3: Create Batch File (Optional)
Save this as `start_server.bat`:
```batch
@echo off
cd /d "C:\Users\xdyal\OneDrive\Desktop\Source Code\NLP 20251119\jobhunting-agent\Office-Word-MCP-Server"
.\.venv\Scripts\python.exe word_mcp_server.py
pause
```

Then run: `start_server.bat`

---

## 🛑 How to Stop the Server

Press `Ctrl+C` in the terminal where the server is running.

---

## 🔌 Integrate with Claude Desktop

### Step 1: Find Your Config File
Windows location:
```
%APPDATA%\Claude\claude_desktop_config.json
```

Or in File Explorer:
```
C:\Users\<YourUsername>\AppData\Roaming\Claude\claude_desktop_config.json
```

### Step 2: Add Server Configuration
Add this to the `mcpServers` section:

```json
{
  "mcpServers": {
    "word-document-server": {
      "command": ".venv\\Scripts\\python.exe",
      "args": ["word_mcp_server.py"],
      "cwd": "C:\\Users\\xdyal\\OneDrive\\Desktop\\Source Code\\NLP 20251119\\jobhunting-agent\\Office-Word-MCP-Server",
      "env": {
        "MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```

### Step 3: Restart Claude Desktop
Close and reopen Claude for Desktop. The word-document-server tools will now be available!

---

## 📖 Available Commands in Claude

Once integrated, you can use these commands:

```
"Create a new document called report.docx"
"Add a heading 'Summary' to the document"
"Create a table with 3 rows and 3 columns"
"Format the title in bold and blue"
"Add an image to the document"
"Convert the document to PDF"
```

---

## 🛠️ Quick Troubleshooting

### Server won't start
```powershell
# Check if dependencies are installed
.\.venv\Scripts\pip.exe list | findstr fastmcp

# Reinstall if needed
.\.venv\Scripts\pip.exe install -r requirements.txt
```

### "ModuleNotFoundError: No module named 'fastmcp'"
```powershell
# Make sure you're using the venv Python
.\.venv\Scripts\python.exe word_mcp_server.py
```

### Port already in use (if using HTTP mode)
```powershell
# Change port in .env
# Or kill the process
Get-Process python | Stop-Process -Force
```

---

## 📁 File Structure

```
Office-Word-MCP-Server/
├── word_mcp_server.py           ← Run this to start server
├── setup_mcp.py                 ← Setup script (already run)
├── requirements.txt             ← Dependencies
├── mcp-config.json              ← MCP configuration (created)
├── .env                         ← Environment settings (created)
├── .venv/                       ← Virtual environment (created)
│   ├── Scripts/
│   │   ├── python.exe           ← Use this Python
│   │   └── pip.exe
│   └── Lib/
│       └── site-packages/       ← All packages installed here
│
├── word_document_server/        ← Server code
│   ├── main.py                  ← Server logic
│   ├── tools/                   ← 45+ document tools
│   ├── core/                    ← Core functionality
│   └── utils/                   ← Utilities
│
└── [Other documentation files]
```

---

## ⚙️ Configuration Files

### `.env` - Environment Variables
```
MCP_TRANSPORT=stdio              # STDIO (local) mode
MCP_HOST=127.0.0.1              # Not used in STDIO
MCP_PORT=8000                   # Not used in STDIO
FASTMCP_LOG_LEVEL=INFO          # Logging level
```

### `mcp-config.json` - MCP Server Config
```json
{
  "mcpServers": {
    "word-document-server": {
      "command": "path/to/.venv/Scripts/python.exe",
      "args": ["word_mcp_server.py"],
      "env": {
        "PYTHONPATH": "path/to/Office-Word-MCP-Server",
        "MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```

---

## 📊 What You Can Do

### Document Management
- ✅ Create new documents
- ✅ Copy documents
- ✅ Extract text
- ✅ Get document properties
- ✅ Convert to PDF

### Content Creation
- ✅ Add headings and paragraphs
- ✅ Insert tables
- ✅ Add images
- ✅ Create lists (bullets/numbers)
- ✅ Add page breaks

### Formatting
- ✅ Bold, italic, underline
- ✅ Change colors and fonts
- ✅ Table styling
- ✅ Cell formatting
- ✅ Custom styles

### Advanced
- ✅ Footnotes and endnotes
- ✅ Comment extraction
- ✅ Document protection
- ✅ Search and replace
- ✅ Content merging

---

## 🚀 Next Steps

1. **Start the server:**
   ```powershell
   .\.venv\Scripts\python.exe word_mcp_server.py
   ```

2. **Keep it running in one terminal**

3. **In another terminal or Claude Desktop, start using the tools**

4. **(Optional) Add to Claude Desktop** for permanent integration

---

## 📞 Need Help?

- **Server won't start?** → Check if using `.venv\Scripts\python.exe`
- **ModuleNotFoundError?** → Run `pip install -r requirements.txt`
- **Claude can't find tools?** → Restart Claude Desktop after config change
- **Port errors?** → Change `MCP_PORT` in `.env` file

---

## 💡 Pro Tips

- **Keep a terminal running:** The server needs to keep running while you use it
- **Use STDIO mode locally:** It's simpler and doesn't need network setup
- **Check the logs:** Output in the terminal shows what the server is doing
- **Multiple clients:** One server can serve multiple Claude Desktop instances

---

## ✅ Verification

To verify everything is working:

```powershell
# Check Python in venv
.\.venv\Scripts\python.exe --version

# Check dependencies
.\.venv\Scripts\pip.exe list | grep fastmcp

# Check server starts
.\.venv\Scripts\python.exe word_mcp_server.py
```

If you see `Server running on stdio transport`, you're all set! ✅

---

**Status:** ✅ Ready to Use
**Last Updated:** November 20, 2025
