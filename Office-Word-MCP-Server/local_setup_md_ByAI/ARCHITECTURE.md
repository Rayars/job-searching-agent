# Word MCP Server - Architecture & Features Deep Dive

## Server Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    FastMCP Framework                         │
│  (Handles protocol, routing, and transport abstraction)     │
└─────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────┐
│                  word_document_server/main.py                │
│  (Core server initialization and tool registration)         │
└─────────────────────────────────────────────────────────────┘
                            ↓
        ┌───────────────────┬───────────────────┐
        ↓                   ↓                   ↓
   ┌─────────┐          ┌─────────┐      ┌─────────┐
   │  Tools  │          │  Core   │      │ Utils   │
   │ Modules │          │ Modules │      │ Modules │
   └─────────┘          └─────────┘      └─────────┘
        ↓                   ↓                   ↓
   ┌──────────────────┐ ┌──────────┐  ┌────────────┐
   │ • document_tools │ │Comments  │  │document_   │
   │ • content_tools  │ │Footnotes │  │ utils      │
   │ • format_tools   │ │Styles    │  │file_utils  │
   │ • protection_... │ │Tables    │  │extended_...│
   │ • footnote_tools │ │Protection│  │            │
   │ • comment_tools  │ │          │  │            │
   └──────────────────┘ └──────────┘  └────────────┘
        ↓                   ↓                   ↓
┌─────────────────────────────────────────────────────────────┐
│                   python-docx Library                        │
│         (Manipulates .docx XML structure directly)          │
└─────────────────────────────────────────────────────────────┘
        ↓
┌─────────────────────────────────────────────────────────────┐
│               Word Document Files (.docx)                    │
│    (Office Open XML format - ZIP with XML documents)        │
└─────────────────────────────────────────────────────────────┘
```

---

## Transport Layer

The server supports three distinct transport mechanisms:

### 1. STDIO (Standard Input/Output)
```
┌──────────────┐                          ┌──────────────┐
│ Claude       │                          │ Word MCP     │
│ Desktop      │ ←─ JSON-RPC via STDIO ─→ │ Server       │
│              │                          │              │
└──────────────┘                          └──────────────┘
```
- **Communication:** Direct process pipes
- **Protocol:** JSON-RPC 2.0
- **Best for:** Local development, Claude Desktop integration
- **Network:** None (same machine only)
- **Setup:** Zero configuration needed

### 2. Streamable HTTP
```
┌──────────────┐                          ┌──────────────┐
│ Client       │                          │ Word MCP     │
│              │ ←─ HTTP Request/Response ─→ │ Server       │
│              │       (JSON Streaming)    │              │
└──────────────┘                          └──────────────┘
   (Network)              FastAPI           (Port 9000+)
```
- **Communication:** HTTP with streaming JSON
- **Protocol:** HTTP POST with FastAPI
- **Best for:** Web integrations, network access
- **Scalability:** Can handle multiple concurrent clients
- **Setup:** Requires environment variables

### 3. SSE (Server-Sent Events)
```
┌──────────────┐                          ┌──────────────┐
│ Browser      │                          │ Word MCP     │
│ Client       │ ←─ SSE (HTTP Streaming) ─→ │ Server       │
│              │                          │              │
└──────────────┘                          └──────────────┘
   (Network)           One-way stream      (Port 9000+)
```
- **Communication:** Server-Sent Events (unidirectional stream)
- **Protocol:** HTTP GET with event stream
- **Best for:** Browser-based clients, real-time updates
- **Compatibility:** Works through HTTP proxies
- **Setup:** Requires environment variables

---

## Tool Organization

### Document Tools (`document_tools.py`)
Operations on document lifecycle and properties:

| Function | Purpose | Parameters |
|----------|---------|------------|
| `create_document()` | Create new .docx file | filename, title, author |
| `copy_document()` | Duplicate existing doc | source, destination |
| `get_document_info()` | Retrieve metadata | filename |
| `get_document_text()` | Extract all text | filename |
| `get_document_outline()` | Get structure (headings) | filename |
| `list_available_documents()` | Find .docx files | directory |
| `convert_to_pdf()` | Export to PDF | filename, output |
| `get_document_download_info()` | Get download URL | filename |

### Content Tools (`content_tools.py`)
Adding and inserting document content:

| Function | Purpose | Returns |
|----------|---------|---------|
| `add_paragraph()` | Add text with formatting | Success message |
| `add_heading()` | Add heading with level | Success message |
| `add_table()` | Create table structure | Success message |
| `add_picture()` | Insert image | Success message |
| `add_page_break()` | Create new page | Success message |
| `insert_header_near_text()` | Add heading near location | Success message |
| `insert_line_or_paragraph_near_text()` | Add paragraph near location | Success message |
| `insert_numbered_list_near_text()` | Add bullets/numbers | Success message |
| `delete_paragraph()` | Remove paragraph | Success message |
| `search_and_replace()` | Text replacement | Count of replacements |

### Format Tools (`format_tools.py`)
Styling and appearance modifications:

| Category | Functions |
|----------|-----------|
| Text Formatting | `format_text()`, `create_custom_style()` |
| Table Formatting | `format_table()`, `highlight_table_header()`, `apply_table_alternating_rows()` |
| Cell Styling | `set_table_cell_shading()`, `format_table_cell_text()`, `set_table_cell_padding()` |
| Cell Merging | `merge_table_cells()`, `merge_table_cells_horizontal()`, `merge_table_cells_vertical()` |
| Cell Alignment | `set_table_cell_alignment()`, `set_table_alignment_all()` |
| Column Sizing | `set_table_column_width()`, `set_table_column_widths()`, `auto_fit_table_columns()` |

### Footnote/Endnote Tools (`footnote_tools.py`)
Reference note management:

```python
add_footnote_to_document()          # Add footnote at paragraph
add_footnote_after_text()           # Add footnote after text string
add_footnote_enhanced()             # Enhanced version with formatting
add_endnote_to_document()           # Add endnote (end of doc)
delete_footnote_from_document()     # Remove footnote by ID
customize_footnote_style()          # Configure numbering format
validate_footnotes_tool()           # Check for issues
add_footnote_robust()               # Production-ready version
delete_footnote_robust()            # Production-ready deletion
```

### Protection Tools (`protection_tools.py`)
Document security features:

| Function | Purpose |
|----------|---------|
| `protect_document()` | Add password protection |
| `unprotect_document()` | Remove password protection |

### Comment Tools (`comment_tools.py`)
Comment extraction and querying:

| Function | Purpose |
|----------|---------|
| `get_all_comments()` | Extract all document comments |
| `get_comments_by_author()` | Filter by comment author |
| `get_comments_for_paragraph()` | Get comments in specific paragraph |

### Extended Tools (`extended_document_tools.py`)
Advanced document operations:

| Function | Purpose |
|----------|---------|
| `get_paragraph_text_from_document()` | Extract single paragraph |
| `find_text_in_document()` | Search with options (case, whole word) |
| `convert_to_pdf()` | PDF export |
| `replace_paragraph_block_below_header()` | Replace content after heading |
| `replace_block_between_manual_anchors()` | Replace between markers |

---

## Core Modules

### Comments Module (`core/comments.py`)
Handles Word document comment extraction:
- XML parsing of comments.xml
- Author and date metadata
- Paragraph association
- Thread-based comment hierarchies

### Footnotes Module (`core/footnotes.py`)
Manages footnote/endnote operations:
- Superscript formatting
- Numbering scheme management
- XML relationship handling
- Cross-reference validation

### Styles Module (`core/styles.py`)
Manages document styling:
- Built-in style application
- Custom style creation
- Style inheritance
- Font and color properties

### Tables Module (`core/tables.py`)
Complex table operations:
- Cell merging algorithms
- Border and shading application
- Column width calculation
- Cell alignment management

### Protection Module (`core/protection.py`)
Document security:
- Password encryption/decryption
- Tracked changes protection
- Restricted editing regions
- Digital signature validation

---

## Feature Matrix

### Document Capability Level

```
Level 1: Basic Operations
├─ Create documents         ✓
├─ Read text                ✓
├─ Add paragraphs           ✓
└─ Basic formatting         ✓

Level 2: Content Management
├─ Insert tables            ✓
├─ Add images               ✓
├─ Insert lists             ✓
├─ Page breaks              ✓
└─ Search & replace         ✓

Level 3: Advanced Formatting
├─ Text color/font          ✓
├─ Custom styles            ✓
├─ Table cell styling       ✓
├─ Cell merging             ✓
├─ Column management        ✓
└─ Alternating row colors   ✓

Level 4: Document Intelligence
├─ Comments extraction      ✓
├─ Footnotes/endnotes       ✓
├─ Document structure       ✓
├─ Content blocks           ✓
└─ Anchor-based operations  ✓

Level 5: Security & Conversion
├─ Password protection      ✓
├─ PDF conversion           ✓
├─ Digital signatures       ✓
└─ Encryption support       ✓
```

---

## Data Flow Example: Creating a Formatted Document

```
User Request to Claude
    ↓
"Create a report with title, table, and formatting"
    ↓
Claude calls MCP Tools (in sequence)
    ├─ create_document("report.docx")
    ├─ add_heading("Monthly Report", level=1, font_size=24, bold=True)
    ├─ add_paragraph("Period: November 2025")
    ├─ add_table(3, 3, [["Name", "Sales", "Status"], [...], [...]])
    ├─ format_table(0, has_header_row=True)
    ├─ highlight_table_header(0, header_color="4472C4", text_color="FFFFFF")
    └─ add_paragraph("End of Report")
    ↓
Each tool call:
    1. Opens document with python-docx
    2. Modifies XML structure
    3. Saves document
    4. Returns success/error message
    ↓
Final Result: Formatted .docx file with all requested changes
```

---

## FastMCP Framework Integration

The server uses **FastMCP 2.8.1+** which provides:

### Automatic Tool Registration
```python
@mcp.tool()
def my_tool(param: str):
    """Tool description for AI"""
    return result
```
- Automatically exposes function as MCP tool
- Generates schema from type hints
- No manual tool definition needed

### Multi-Transport Support
```python
# Single code, multiple transports
mcp.run(transport='stdio')        # STDIO mode
mcp.run(transport='streamable-http')  # HTTP mode
mcp.run(transport='sse')          # SSE mode
```

### Built-in HTTP Server
- FastAPI internally manages routing
- Custom endpoints via `@mcp.custom_route()`
- File download endpoint for Word/PDF files
- Health check endpoint: `/health`

---

## Configuration Priority

Settings are resolved in this order (highest to lowest):

```
1. Environment Variables (MCP_TRANSPORT, MCP_HOST, etc.)
2. .env file (loaded via python-dotenv)
3. Hardcoded defaults in main.py
4. Transport-specific defaults

Example:
├─ MCP_PORT=9001        (env var - highest priority)
├─ .env: MCP_PORT=9000  (file - second)
├─ Default: 9000        (code - third)
└─ Auto: 0              (system - lowest)
```

---

## Performance Characteristics

| Operation | Time | Memory |
|-----------|------|--------|
| Server startup | 2-3s | ~80 MB |
| Create document | 0.1s | +10 MB |
| Add paragraph | 0.05s | Minimal |
| Format text | 0.1s | Minimal |
| Create 10x10 table | 0.2s | ~2 MB |
| Convert to PDF | 0.5-2s | ~50 MB |
| Large document ops | Varies | Depends on size |

---

## Error Handling Strategy

```python
# All tools follow this pattern:
try:
    # Validate inputs
    if not filename.endswith('.docx'):
        raise ValueError("Must be .docx file")
    
    # Perform operation
    doc = Document(filename)
    # ... modifications ...
    doc.save(filename)
    
    # Return success
    return {"status": "success", "message": "..."}
    
except FileNotFoundError:
    return {"status": "error", "message": "File not found: ..."}
except PermissionError:
    return {"status": "error", "message": "Permission denied: ..."}
except Exception as e:
    return {"status": "error", "message": f"Unexpected error: {str(e)}"}
```

---

## Security Considerations

### File Access
- ✓ Can read/write files in current directory
- ✓ Can read/write in output/ subdirectory
- ✗ Cannot access files outside working directory (by default)
- ✗ Download endpoint validates file types (.docx, .pdf, .doc only)

### Document Operations
- ✓ Password protection available
- ✓ Restricted editing regions supported
- ✓ Digital signatures can be added
- ✗ No validation of Word macro safety

### Network (HTTP/SSE modes)
- ✓ Binding to 127.0.0.1 by default (localhost only)
- ✓ Can bind to 0.0.0.0 for network access (explicit)
- ✗ No authentication layer (add reverse proxy in production)
- ✗ No SSL/TLS by default (use nginx/caddy for HTTPS)

---

## Extensibility

### Adding New Tools

1. **Create function in appropriate module:**
```python
# In word_document_server/tools/document_tools.py
def my_new_tool(filename: str, param: str):
    """Description of what this does."""
    doc = Document(filename)
    # ... implementation ...
    doc.save(filename)
    return {"status": "success", ...}
```

2. **Register in main.py:**
```python
@mcp.tool()
def my_new_tool(filename: str, param: str):
    """Register new tool with MCP."""
    return tools.document_tools.my_new_tool(filename, param)
```

3. **Restart server** - tool automatically available

### Custom Routes

Add HTTP endpoints:
```python
@mcp.custom_route('/custom/{path:path}', methods=['GET', 'POST'])
async def custom_endpoint(request):
    # Handle request
    return Response(content="...", status_code=200)
```

---

## Debugging & Logging

### Enable Debug Output
```powershell
$env:FASTMCP_LOG_LEVEL="DEBUG"
python word_mcp_server.py
```

### View Configuration
```python
# In main.py, get_transport_config() prints:
# - Transport type
# - Host and port
# - Path configuration
```

### Common Debug Scenarios

| Issue | Debug Method |
|-------|-------------|
| Tool not found | Check tool registration in main.py |
| Parameter errors | Verify type hints match function signature |
| File errors | Check PYTHONPATH and working directory |
| Transport issues | View logs with FASTMCP_LOG_LEVEL=DEBUG |
| XML corruption | Manually inspect .docx (it's a ZIP file) |

---

## Version Information

- **Package:** office-word-mcp-server
- **Version:** 1.1.10
- **Python:** 3.11+
- **FastMCP:** 2.8.1+
- **python-docx:** 1.1.2+
- **License:** MIT

---

**Architecture Documentation Updated:** November 20, 2025
