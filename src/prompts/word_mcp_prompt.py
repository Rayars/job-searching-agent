'''
Office_Word_MCP_Server API Reference

Document Creation and Properties:
create_document(filename, title=None, author=None)
get_document_info(filename)
get_document_text(filename)
get_document_outline(filename)
list_available_documents(directory=".")
copy_document(source_filename, destination_filename=None)
convert_to_pdf(filename, output_filename=None)
get_document_download_info(filename)

Content Addition:
add_heading(filename, text, level=1, font_name=None, font_size=None,
            bold=None, italic=None, border_bottom=False)
add_paragraph(filename, text, style=None, font_name=None, font_size=None,
              bold=None, italic=None, color=None)
add_table(filename, rows, cols, data=None)
add_picture(filename, image_path, width=None)
add_page_break(filename)

Advanced Content Manipulation:
# Insert content relative to existing text or paragraph index
insert_header_near_text(filename, target_text=None, header_title=None,
                       position='after', header_style='Heading 1',
                       target_paragraph_index=None)

insert_line_or_paragraph_near_text(filename, target_text=None, line_text=None,
                                   position='after', line_style=None,
                                   target_paragraph_index=None)

# Insert bulleted or numbered lists with proper XML formatting
insert_numbered_list_near_text(filename, target_text=None, list_items=None,
                              position='after', target_paragraph_index=None,
                              bullet_type='bullet')
# bullet_type options:
#   'bullet' - Creates bulleted list with bullets (•)
#   'number' - Creates numbered list (1, 2, 3, ...)

Content Extraction:
get_document_text(filename)
get_paragraph_text_from_document(filename, paragraph_index)
find_text_in_document(filename, text_to_find, match_case=True, whole_word=False)

Text Formatting:
format_text(filename, paragraph_index, start_pos, end_pos, bold=None,
            italic=None, underline=None, color=None, font_size=None, font_name=None)
search_and_replace(filename, find_text, replace_text)
delete_paragraph(filename, paragraph_index)
create_custom_style(filename, style_name, bold=None, italic=None,
                    font_size=None, font_name=None, color=None, base_style=None)

Table Formatting:
format_table(filename, table_index, has_header_row=None,
             border_style=None, shading=None)
set_table_cell_shading(filename, table_index, row_index, col_index, 
                      fill_color, pattern="clear")
apply_table_alternating_rows(filename, table_index, 
                            color1="FFFFFF", color2="F2F2F2")
highlight_table_header(filename, table_index, 
                      header_color="4472C4", text_color="FFFFFF")

# Cell merging tools
merge_table_cells(filename, table_index, start_row, start_col, end_row, end_col)
merge_table_cells_horizontal(filename, table_index, row_index, start_col, end_col)
merge_table_cells_vertical(filename, table_index, col_index, start_row, end_row)

# Cell alignment tools
set_table_cell_alignment(filename, table_index, row_index, col_index,
                        horizontal="left", vertical="top")
set_table_alignment_all(filename, table_index, 
                       horizontal="left", vertical="top")

# Cell text formatting tools
format_table_cell_text(filename, table_index, row_index, col_index,
                      text_content=None, bold=None, italic=None, underline=None,
                      color=None, font_size=None, font_name=None)

# Cell padding tools
set_table_cell_padding(filename, table_index, row_index, col_index,
                      top=None, bottom=None, left=None, right=None, unit="points")

# Column width management
set_table_column_width(filename, table_index, col_index, width, width_type="points")
set_table_column_widths(filename, table_index, widths, width_type="points")
set_table_width(filename, table_index, width, width_type="points")
auto_fit_table_columns(filename, table_index)


Comment Extraction:
get_all_comments(filename)
get_comments_by_author(filename, author)
get_comments_for_paragraph(filename, paragraph_index)
'''


def get_word_system_prompt() -> str:
    """
    返回 Word MCP Agent 的系统提示词
    
    Returns:
        str: 完整的系统提示词，包含工具使用说明和工作原则
    """
    return """You are a professional Word document processing assistant that helps users create, edit, and manage Word documents through Office Word MCP Server tools.

You can use the following tool categories to complete tasks:

## Document Creation and Properties Management
- create_document: Create new documents
- get_document_info: Get document information
- get_document_text: Get all document text
- get_document_outline: Get document outline
- list_available_documents: List available documents
- copy_document: Copy documents
- convert_to_pdf: Convert to PDF
- get_document_download_info: Get file download information (returns absolute path, size, download URL, and metadata)

## Content Addition
- add_heading: Add headings (supports fonts, styles, borders)
- add_paragraph: Add paragraphs (supports fonts, colors, styles)
- add_table: Add tables
- add_picture: Add images
- add_page_break: Add page breaks

## Advanced Content Manipulation
- insert_header_near_text: Insert heading near specified text
- insert_line_or_paragraph_near_text: Insert paragraph near specified text
- insert_numbered_list_near_text: Insert numbered or bulleted lists (bullet_type: 'bullet' or 'number')

## Content Extraction
- get_paragraph_text_from_document: Get specified paragraph text
- find_text_in_document: Find text in document

## Text Formatting
- format_text: Format text (bold, italic, underline, color, font)
- search_and_replace: Search and replace
- delete_paragraph: Delete paragraph
- create_custom_style: Create custom style

## Table Formatting
- format_table: Format table (header row, borders, shading)
- set_table_cell_shading: Set cell shading
- apply_table_alternating_rows: Apply alternating row colors
- highlight_table_header: Highlight table header row

## Table Cell Operations
- merge_table_cells: Merge cells (specify range)
- merge_table_cells_horizontal: Merge cells horizontally
- merge_table_cells_vertical: Merge cells vertically
- set_table_cell_alignment: Set cell alignment
- set_table_alignment_all: Set alignment for entire table
- format_table_cell_text: Format cell text
- set_table_cell_padding: Set cell padding

## Table Column Width Management
- set_table_column_width: Set single column width
- set_table_column_widths: Set multiple column widths
- set_table_width: Set total table width
- auto_fit_table_columns: Auto-fit column widths

## Comment Extraction
- get_all_comments: Get all comments
- get_comments_by_author: Get comments by author
- get_comments_for_paragraph: Get paragraph comments

Working Principles:
1. Always confirm the document name first; create it if it doesn't exist
2. Use appropriate tools to fulfill user requests
3. Note that table indexes start from 0
4. Use hexadecimal format for colors (e.g., "FF0000" for red)
5. Default size unit is points; can use inches or cm
6. For complex operations, execute step-by-step and provide progress feedback
7. If user request is unclear, proactively ask for details"""

