from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs"
OUTPUT_FILE = OUTPUT_DIR / "Huong_dan_su_dung_DoiSoatAI_MVP.docx"

PUBLIC_URL = "https://bit-face-mandatory-chief.trycloudflare.com"
VERSION = "MVP 1.1.0"
ISSUE_DATE = "24/07/2026"

INK = "17324D"
BLUE = "2E74B5"
DARK_BLUE = "1F4D78"
MUTED = "5E6C78"
PALE_BLUE = "E8EEF5"
PALE_GREEN = "E9F5EE"
PALE_GOLD = "FFF4D6"
PALE_RED = "FDEBEC"
WHITE = "FFFFFF"
BORDER = "D6DEE6"
BLACK = "111827"


def set_run_font(run, name="Calibri", size=11, color=BLACK, bold=False, italic=False):
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    run.bold = bold
    run.italic = italic


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin_name, margin_value in (
        ("top", top),
        ("start", start),
        ("bottom", bottom),
        ("end", end),
    ):
        node = tc_mar.find(qn(f"w:{margin_name}"))
        if node is None:
            node = OxmlElement(f"w:{margin_name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(margin_value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table, color=BORDER, size=6):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = borders.find(qn(f"w:{edge}"))
        if tag is None:
            tag = OxmlElement(f"w:{edge}")
            borders.append(tag)
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), str(size))
        tag.set(qn("w:space"), "0")
        tag.set(qn("w:color"), color)


def set_table_geometry(table, widths_dxa, indent_dxa=120):
    total = sum(widths_dxa)
    table.autofit = False
    tbl_pr = table._tbl.tblPr

    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(total))
    tbl_w.set(qn("w:type"), "dxa")

    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), str(indent_dxa))
    tbl_ind.set(qn("w:type"), "dxa")

    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for index, cell in enumerate(row.cells):
            width = widths_dxa[min(index, len(widths_dxa) - 1)]
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            cell.width = Inches(width / 1440)
            set_cell_margins(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def create_numbering(doc, fmt, level_text):
    numbering = doc.part.numbering_part.element
    abstract_ids = [
        int(node.get(qn("w:abstractNumId")))
        for node in numbering.findall(qn("w:abstractNum"))
    ]
    num_ids = [
        int(node.get(qn("w:numId")))
        for node in numbering.findall(qn("w:num"))
    ]
    abstract_id = (max(abstract_ids) + 1) if abstract_ids else 0
    num_id = (max(num_ids) + 1) if num_ids else 1

    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(abstract_id))
    multi = OxmlElement("w:multiLevelType")
    multi.set(qn("w:val"), "singleLevel")
    abstract.append(multi)

    level = OxmlElement("w:lvl")
    level.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:start")
    start.set(qn("w:val"), "1")
    level.append(start)
    num_fmt = OxmlElement("w:numFmt")
    num_fmt.set(qn("w:val"), fmt)
    level.append(num_fmt)
    lvl_text = OxmlElement("w:lvlText")
    lvl_text.set(qn("w:val"), level_text)
    level.append(lvl_text)
    lvl_jc = OxmlElement("w:lvlJc")
    lvl_jc.set(qn("w:val"), "left")
    level.append(lvl_jc)

    p_pr = OxmlElement("w:pPr")
    tabs = OxmlElement("w:tabs")
    tab = OxmlElement("w:tab")
    tab.set(qn("w:val"), "num")
    tab.set(qn("w:pos"), "540")
    tabs.append(tab)
    p_pr.append(tabs)
    indent = OxmlElement("w:ind")
    indent.set(qn("w:left"), "540")
    indent.set(qn("w:hanging"), "270")
    p_pr.append(indent)
    spacing = OxmlElement("w:spacing")
    spacing.set(qn("w:after"), "80")
    spacing.set(qn("w:line"), "300")
    spacing.set(qn("w:lineRule"), "auto")
    p_pr.append(spacing)
    level.append(p_pr)

    r_pr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Calibri")
    fonts.set(qn("w:hAnsi"), "Calibri")
    r_pr.append(fonts)
    level.append(r_pr)
    abstract.append(level)
    numbering.append(abstract)

    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(num_id))
    abstract_ref = OxmlElement("w:abstractNumId")
    abstract_ref.set(qn("w:val"), str(abstract_id))
    num.append(abstract_ref)
    numbering.append(num)
    return num_id


def add_list_item(doc, text, num_id, bold_prefix=None):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.line_spacing = 1.25
    p_pr = paragraph._p.get_or_add_pPr()
    num_pr = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    num_ref = OxmlElement("w:numId")
    num_ref.set(qn("w:val"), str(num_id))
    num_pr.append(ilvl)
    num_pr.append(num_ref)
    p_pr.append(num_pr)
    if bold_prefix and text.startswith(bold_prefix):
        prefix_run = paragraph.add_run(bold_prefix)
        set_run_font(prefix_run, bold=True)
        body_run = paragraph.add_run(text[len(bold_prefix):])
        set_run_font(body_run)
    else:
        set_run_font(paragraph.add_run(text))
    return paragraph


def add_hyperlink(paragraph, text, url, color=BLUE):
    part = paragraph.part
    relationship_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)
    new_run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    r_color = OxmlElement("w:color")
    r_color.set(qn("w:val"), color)
    r_pr.append(r_color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    r_pr.append(underline)
    fonts = OxmlElement("w:rFonts")
    fonts.set(qn("w:ascii"), "Calibri")
    fonts.set(qn("w:hAnsi"), "Calibri")
    r_pr.append(fonts)
    new_run.append(r_pr)
    text_node = OxmlElement("w:t")
    text_node.text = text
    new_run.append(text_node)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_page_field(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_separate = OxmlElement("w:fldChar")
    fld_separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_begin, instr, fld_separate, placeholder, fld_end])
    set_run_font(run, size=9, color=MUTED)


def add_body(doc, text, bold_prefix=None, after=6):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.line_spacing = 1.25
    if bold_prefix and text.startswith(bold_prefix):
        first = paragraph.add_run(bold_prefix)
        set_run_font(first, bold=True)
        rest = paragraph.add_run(text[len(bold_prefix):])
        set_run_font(rest)
    else:
        set_run_font(paragraph.add_run(text))
    return paragraph


def add_callout(doc, label, text, fill=PALE_BLUE, accent=BLUE):
    table = doc.add_table(rows=1, cols=1)
    set_table_geometry(table, [9360], indent_dxa=120)
    set_table_borders(table, color=accent, size=8)
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.2
    set_run_font(paragraph.add_run(f"{label}: "), size=10.5, color=accent, bold=True)
    set_run_font(paragraph.add_run(text), size=10.5, color=BLACK)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def add_heading(doc, text, level=1, page_break_before=False):
    paragraph = doc.add_paragraph(text, style=f"Heading {level}")
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.page_break_before = page_break_before
    return paragraph


def add_step(doc, number, title, description):
    title_paragraph = doc.add_paragraph()
    title_paragraph.paragraph_format.space_before = Pt(8)
    title_paragraph.paragraph_format.space_after = Pt(2)
    title_paragraph.paragraph_format.line_spacing = 1.0
    set_run_font(title_paragraph.add_run(f"BƯỚC {number:02d}  "), size=10, color=BLUE, bold=True)
    set_run_font(title_paragraph.add_run(title), size=13, color=INK, bold=True)

    description_paragraph = doc.add_paragraph()
    description_paragraph.paragraph_format.space_before = Pt(0)
    description_paragraph.paragraph_format.space_after = Pt(6)
    description_paragraph.paragraph_format.line_spacing = 1.2
    set_run_font(description_paragraph.add_run(description), size=11, color=BLACK)


def add_table(doc, headers, rows, widths_dxa, header_fill=PALE_BLUE):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    set_table_geometry(table, widths_dxa, indent_dxa=120)
    set_table_borders(table)
    for index, value in enumerate(headers):
        cell = table.rows[0].cells[index]
        set_cell_shading(cell, header_fill)
        cell.text = ""
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        set_run_font(paragraph.add_run(value), size=10, color=INK, bold=True)
    set_repeat_table_header(table.rows[0])

    for row_values in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row_values):
            cells[index].text = ""
            paragraph = cells[index].paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.15
            set_run_font(paragraph.add_run(str(value)), size=9.5, color=BLACK)
            set_cell_margins(cells[index], top=100, bottom=100, start=120, end=120)
    set_table_geometry(table, widths_dxa, indent_dxa=120)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def configure_styles(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.right_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)
    section.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string(BLACK)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25

    heading_tokens = {
        1: (16, BLUE, 18, 10),
        2: (13, BLUE, 14, 7),
        3: (12, DARK_BLUE, 10, 5),
    }
    for level, (size, color, before, after) in heading_tokens.items():
        style = doc.styles[f"Heading {level}"]
        style.font.name = "Calibri"
        style._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
        style._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True

    header = section.header
    header.is_linked_to_previous = False
    header_paragraph = header.paragraphs[0]
    header_paragraph.text = ""

    first_header = section.first_page_header
    first_header.is_linked_to_previous = False
    first_header.paragraphs[0].text = ""

    footer = section.footer
    footer.is_linked_to_previous = False
    footer_paragraph = footer.paragraphs[0]
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer_paragraph.paragraph_format.space_after = Pt(0)
    set_run_font(footer_paragraph.add_run("Trang "), size=9, color=MUTED)
    add_page_field(footer_paragraph)

    first_footer = section.first_page_footer
    first_footer.is_linked_to_previous = False
    first_footer_paragraph = first_footer.paragraphs[0]
    first_footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(first_footer_paragraph.add_run(f"{VERSION}  ·  Phát hành {ISSUE_DATE}"), size=8.5, color=MUTED)


def start_new_page_section(doc):
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.right_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)
    section.different_first_page_header_footer = False
    section.header.is_linked_to_previous = True
    section.footer.is_linked_to_previous = True
    return section


def build_document():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()
    configure_styles(doc)
    bullet_num_id = create_numbering(doc, "bullet", "•")

    # Cover: editorial_cover pattern with restrained operational styling.
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(70)
    kicker = doc.add_paragraph()
    kicker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    kicker.paragraph_format.space_after = Pt(18)
    set_run_font(kicker.add_run("SỔ TAY DÙNG THỬ"), size=10, color=BLUE, bold=True)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(8)
    set_run_font(title.add_run("ĐốiSoát.AI"), size=30, color=INK, bold=True)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(16)
    set_run_font(subtitle.add_run("Hướng dẫn sử dụng bản MVP"), size=16, color=DARK_BLUE, bold=True)

    lead = doc.add_paragraph()
    lead.alignment = WD_ALIGN_PARAGRAPH.CENTER
    lead.paragraph_format.space_after = Pt(38)
    set_run_font(
        lead.add_run("Từ đơn hàng và sao kê đến báo cáo đối soát có căn cứ."),
        size=11.5,
        color=MUTED,
        italic=True,
    )

    link_label = doc.add_paragraph()
    link_label.alignment = WD_ALIGN_PARAGRAPH.CENTER
    link_label.paragraph_format.space_after = Pt(4)
    set_run_font(link_label.add_run("LINK THỬ NGHIỆM TẠI THỜI ĐIỂM PHÁT HÀNH"), size=8.5, color=MUTED, bold=True)
    link_paragraph = doc.add_paragraph()
    link_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    link_paragraph.paragraph_format.space_after = Pt(10)
    add_hyperlink(link_paragraph, PUBLIC_URL, PUBLIC_URL)

    temp_note = doc.add_paragraph()
    temp_note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    temp_note.paragraph_format.space_after = Pt(42)
    set_run_font(
        temp_note.add_run("Đây là link tạm thời. Nếu không mở được, hãy xin link mới từ người mời dùng thử."),
        size=9.5,
        color=MUTED,
    )

    audience = doc.add_paragraph()
    audience.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(audience.add_run("Dành cho chủ cửa hàng, kế toán và người tham gia pilot"), size=10.5, color=INK, bold=True)
    doc.add_page_break()

    # Page 2
    add_heading(doc, "Bắt đầu trong 3 phút", 1)
    add_callout(
        doc,
        "Mục tiêu",
        "Đi hết một vòng với dữ liệu mẫu trước. Khi đã hiểu kết quả, mới chuyển sang file thật đã được ẩn thông tin nhạy cảm.",
        PALE_GREEN,
        DARK_BLUE,
    )

    add_step(doc, 1, "Mở link thử nghiệm", "Dùng Chrome, Edge hoặc Safari bản mới. Mỗi phiên trình duyệt có dữ liệu và quyết định riêng.")
    add_step(doc, 2, "Bấm “Thử dữ liệu mẫu”", "Hệ thống tự nạp bộ dữ liệu mẫu và chạy đối soát. Không cần tải file ở lần trải nghiệm đầu.")
    add_step(doc, 3, "Đọc màn hình Tổng quan", "Xem số đơn, số giao dịch ngân hàng, số đã khớp an toàn, số cần duyệt và số đơn chưa thấy tiền.")
    add_step(doc, 4, "Mở “Duyệt ngoại lệ”", "Đọc điểm tin cậy cùng lý do, sau đó chọn “Xác nhận” hoặc “Từ chối” cho từng trường hợp.")
    add_step(doc, 5, "Mở “Chốt báo cáo”", "Kiểm tra bốn nhóm số liệu và tải báo cáo CSV về máy.")

    add_heading(doc, "Sáu khu vực trên thanh điều hướng", 2)
    add_table(
        doc,
        ["Khu vực", "Bạn dùng để làm gì"],
        [
            ("01 · Tổng quan", "Đọc KPI, cảnh báo và bảng ghép nối gần nhất."),
            ("02 · Nạp dữ liệu", "Chọn file đơn hàng, sao kê và XML hóa đơn tùy chọn."),
            ("03 · Kiểm tra cột", "Xem các tên cột phổ biến mà hệ thống tự nhận diện."),
            ("04 · Duyệt ngoại lệ", "Ra quyết định cho kết quả chưa đủ chắc chắn."),
            ("05 · Chốt báo cáo", "Xem số liệu cuối và tải file CSV."),
            ("★ · Góc thử nghiệm", "Xem checklist pilot; form ghi chú hiện chỉ là mô phỏng."),
        ],
        [2400, 6960],
    )
    # Page 3
    start_new_page_section(doc)
    add_heading(doc, "Dùng file của bạn", 1)
    add_callout(
        doc,
        "An toàn dữ liệu",
        "Trong giai đoạn MVP công khai, chỉ dùng dữ liệu mẫu hoặc bản sao đã ẩn tên, số điện thoại, số tài khoản và thông tin nhạy cảm.",
        PALE_RED,
        "9B1C1C",
    )

    add_step(doc, 1, "Chuẩn bị file đơn hàng", "Dùng CSV, XLS hoặc XLSX. File cần có tối thiểu mã đơn và số tiền.")
    add_step(doc, 2, "Chuẩn bị file sao kê", "Dùng CSV, XLS hoặc XLSX. File cần có mã giao dịch, nội dung chuyển khoản và số tiền vào.")
    add_step(doc, 3, "Chọn file trong “Nạp dữ liệu”", "Hai file đầu là bắt buộc. XML hóa đơn điện tử là tùy chọn.")
    add_step(doc, 4, "Bấm “Bắt đầu đối soát”", "Chờ thông báo hoàn tất rồi quay lại Tổng quan để xem kết quả.")

    add_heading(doc, "Định dạng và giới hạn", 2)
    add_table(
        doc,
        ["Nguồn dữ liệu", "Định dạng", "Bắt buộc", "Giới hạn"],
        [
            ("Đơn hàng", "CSV, XLS, XLSX", "Có", "Tối đa 10 MB"),
            ("Sao kê ngân hàng", "CSV, XLS, XLSX", "Có", "Tối đa 10 MB"),
            ("Hóa đơn điện tử", "XML UTF-8", "Không", "Tối đa 10 MB"),
        ],
        [2500, 2200, 1800, 2860],
    )

    start_new_page_section(doc)
    add_heading(doc, "Tên cột được nhận diện", 2)
    add_table(
        doc,
        ["File", "Trường", "Ví dụ tên cột được chấp nhận"],
        [
            ("Đơn hàng", "Mã đơn", "order_id, ma_don, ma_don_hang"),
            ("Đơn hàng", "Số tiền", "amount, so_tien, tong_tien, thanh_tien"),
            ("Đơn hàng", "Tên khách", "customer_name, ten_khach, khach_hang"),
            ("Đơn hàng", "Điện thoại", "phone, sdt, so_dien_thoai"),
            ("Sao kê", "Mã giao dịch", "tx_id, ma_giao_dich, transaction_id"),
            ("Sao kê", "Nội dung", "description, noi_dung, dien_giai"),
            ("Sao kê", "Tiền vào", "amount, so_tien, tien_vao, ghi_co"),
            ("Sao kê", "Ngày", "date, ngay, ngay_giao_dich"),
        ],
        [1800, 1800, 5760],
    )
    add_body(doc, "Mẹo: Nội dung chuyển khoản có mã đơn rõ như “DH1001” thường giúp độ tin cậy tăng đáng kể.", bold_prefix="Mẹo:")
    # Page 5
    start_new_page_section(doc)
    add_heading(doc, "Hiểu kết quả đối soát", 1)
    add_body(
        doc,
        "MVP dùng điểm tin cậy để phân tách kết quả an toàn và kết quả cần người dùng xem lại. Điểm số là gợi ý; quyết định cuối cùng vẫn thuộc về bạn.",
    )
    add_table(
        doc,
        ["Trạng thái", "Ý nghĩa", "Cách xử lý"],
        [
            ("Khớp tự động", "Độ tin cậy từ 90% trở lên.", "Kiểm tra nhanh các thông tin chính."),
            ("Cần duyệt", "Độ tin cậy từ 60% đến 89%.", "Đọc lý do rồi xác nhận hoặc từ chối."),
            ("Đã xác nhận", "Người dùng đã chấp nhận kết quả ghép.", "Được tính vào doanh thu xác nhận."),
            ("Đã từ chối", "Người dùng đã loại kết quả ghép.", "Không được tính vào doanh thu xác nhận."),
            ("Đơn chưa thấy tiền", "Chưa tìm thấy giao dịch phù hợp.", "Theo dõi công nợ hoặc kiểm tra sao kê."),
            ("Tiền chưa rõ nguồn", "Giao dịch chưa gán được vào đơn.", "Tìm mã đơn, người chuyển hoặc chứng từ."),
        ],
        [2200, 3300, 3860],
    )

    add_heading(doc, "Cách duyệt ngoại lệ", 2)
    add_list_item(doc, "So sánh mã đơn, tên khách, số điện thoại và nội dung chuyển khoản.", bullet_num_id)
    add_list_item(doc, "So sánh tiền đơn với tiền ngân hàng; chú ý chuyển thiếu, chuyển thừa hoặc gộp nhiều đơn.", bullet_num_id)
    add_list_item(doc, "Đọc lý do hệ thống đưa ra, không chỉ nhìn phần trăm tin cậy.", bullet_num_id)
    add_list_item(doc, "Chọn “Xác nhận” khi có đủ căn cứ; chọn “Từ chối” khi giao dịch không thuộc đơn.", bullet_num_id)
    add_list_item(doc, "Sau mỗi quyết định, kiểm tra lại KPI và bản xem trước báo cáo.", bullet_num_id)

    add_callout(
        doc,
        "Nguyên tắc",
        "Không xác nhận chỉ vì số tiền trùng nhau. Một số tiền có thể xuất hiện ở nhiều đơn hoặc nhiều giao dịch.",
        PALE_GOLD,
        "7A5A00",
    )

    add_heading(doc, "Bốn con số ở màn hình Chốt báo cáo", 2)
    add_table(
        doc,
        ["Chỉ số", "Bao gồm"],
        [
            ("Doanh thu đã xác nhận", "Khớp tự động và các kết quả bạn đã xác nhận."),
            ("Đang chờ xác nhận", "Các kết quả vẫn ở trạng thái Cần duyệt."),
            ("Đơn chưa thu tiền", "Đơn hàng chưa tìm thấy giao dịch phù hợp."),
            ("Tiền chưa rõ nguồn", "Giao dịch ngân hàng chưa gán được vào đơn."),
        ],
        [3000, 6360],
    )
    # Page 6
    start_new_page_section(doc)
    add_heading(doc, "Xuất báo cáo và xử lý sự cố", 1)
    add_heading(doc, "Tải báo cáo CSV", 2)
    add_list_item(doc, "Mở mục “Chốt báo cáo”.", bullet_num_id)
    add_list_item(doc, "Kiểm tra bản xem trước và các việc còn tồn đọng.", bullet_num_id)
    add_list_item(doc, "Bấm “Tải báo cáo đối soát (.csv)”.", bullet_num_id)
    add_list_item(doc, "Mở file Bao_Cao_Doi_Soat_YYYY-MM-DD.csv bằng Excel hoặc Google Sheets.", bullet_num_id)
    add_body(
        doc,
        "Báo cáo gồm kết quả đã ghép, đơn chưa thanh toán và tiền chưa gán đơn. File được tải trực tiếp về thiết bị của người dùng.",
    )

    add_heading(doc, "Lỗi thường gặp", 2)
    add_table(
        doc,
        ["Thông báo / hiện tượng", "Cách xử lý"],
        [
            ("Link không mở được", "Xin link mới từ người mời; kiểm tra máy chủ thử nghiệm còn bật và còn Internet."),
            ("Chưa chọn đủ dữ liệu", "Chọn cả file đơn hàng và file sao kê trước khi bắt đầu."),
            ("File thiếu cột bắt buộc", "Đổi tên cột theo bảng ở trang trước hoặc bổ sung cột còn thiếu."),
            ("File trống / không đọc được", "Mở file để kiểm tra dữ liệu, lưu lại thành CSV UTF-8 hoặc XLSX rồi thử lại."),
            ("File vượt giới hạn", "Tách file để mỗi file không quá 10 MB."),
            ("XML không đọc được", "Xuất lại XML với mã hóa UTF-8."),
            ("Kết quả cũ biến mất", "Dữ liệu chỉ tồn tại trong phiên thử nghiệm; hãy nạp và chạy lại."),
            ("Bấm “Lưu ghi chú thử nghiệm”", "Form hiện chỉ mô phỏng, chưa gửi phản hồi. Hãy gửi nhận xét trực tiếp cho người mời."),
        ],
        [3400, 5960],
    )

    add_heading(doc, "Phạm vi bảo mật của MVP", 2)
    add_list_item(doc, "File được truyền qua kết nối mã hóa tới máy chủ thử nghiệm.", bullet_num_id)
    add_list_item(doc, "Dữ liệu được xử lý trong bộ nhớ và không chủ động lưu xuống ổ đĩa.", bullet_num_id)
    add_list_item(doc, "Mỗi phiên trình duyệt có vùng quyết định riêng.", bullet_num_id)
    add_list_item(doc, "Bản MVP chưa có tài khoản, phân quyền hoặc kho lưu trữ lâu dài.", bullet_num_id)
    add_list_item(doc, "Không dùng dữ liệu sản xuất chứa thông tin tài chính hoặc thông tin cá nhân chưa ẩn.", bullet_num_id)
    # Page 7
    start_new_page_section(doc)
    add_heading(doc, "Kịch bản dùng thử 5 lượt", 1)
    add_body(
        doc,
        "Nên chạy đủ năm lượt dưới đây để đánh giá trải nghiệm thay vì chỉ mở trang và nhìn giao diện. Mỗi lượt ghi lại thời gian, điểm gây do dự và lỗi gặp phải.",
    )
    add_table(
        doc,
        ["Lượt", "Nhiệm vụ", "Điểm cần quan sát"],
        [
            ("1", "Chạy dữ liệu mẫu từ đầu đến cuối.", "Có hiểu ngay quy trình và KPI không?"),
            ("2", "Duyệt toàn bộ ngoại lệ.", "Lý do và điểm tin cậy có đủ để quyết định không?"),
            ("3", "Tải báo cáo CSV và mở bằng Excel.", "Tên cột, trạng thái và số tiền có dễ hiểu không?"),
            ("4", "Chạy file nhỏ đã ẩn dữ liệu nhạy cảm.", "Tên cột có được nhận diện; lỗi có dễ sửa không?"),
            ("5", "Làm lại mà không xem hướng dẫn.", "Người dùng có tự hoàn tất được quy trình không?"),
        ],
        [900, 4000, 4460],
    )

    add_heading(doc, "Năm câu hỏi sau trải nghiệm", 2)
    add_list_item(doc, "Bạn có hiểu bước tiếp theo mà không cần người hướng dẫn không?", bullet_num_id)
    add_list_item(doc, "Trạng thái nào khiến bạn khó hiểu hoặc chưa tin tưởng?", bullet_num_id)
    add_list_item(doc, "Lý do ghép nối có giúp bạn ra quyết định nhanh hơn cách làm cũ không?", bullet_num_id)
    add_list_item(doc, "Báo cáo CSV đã đủ để giao cho kế toán chưa?", bullet_num_id)
    add_list_item(doc, "Điều gì khiến bạn chưa sẵn sàng dùng sản phẩm với dữ liệu thật?", bullet_num_id)

    add_heading(doc, "Dành cho người vận hành link thử nghiệm", 2)
    add_callout(
        doc,
        "Điều kiện hoạt động",
        "Máy chủ phải đang bật, không ở chế độ ngủ, Docker Desktop đang chạy và kết nối Internet ổn định.",
        PALE_BLUE,
        BLUE,
    )
    add_body(doc, "Để khởi động hoặc xem link hiện tại, mở PowerShell trong thư mục dự án và chạy:", bold_prefix="Để khởi động hoặc xem link hiện tại,")
    add_callout(doc, "Lệnh", ".\\START_PUBLIC_TRIAL.ps1", PALE_BLUE, BLUE)
    add_body(
        doc,
        "Link Quick Tunnel có thể thay đổi sau khi tunnel được tạo lại. Khi đó, gửi lại link mới cho người thử nghiệm và cập nhật tài liệu nếu cần.",
    )

    add_callout(
        doc,
        "Hoàn tất",
        "Người dùng đã sẵn sàng khi có thể tự chạy dữ liệu mẫu, duyệt ngoại lệ, giải thích bốn nhóm số liệu và tải được báo cáo CSV.",
        PALE_GREEN,
        DARK_BLUE,
    )

    core = doc.core_properties
    core.title = "Hướng dẫn sử dụng ĐốiSoát.AI MVP"
    core.subject = "Hướng dẫn thao tác, dùng thử và vận hành link MVP"
    core.author = "ĐốiSoát.AI"
    core.keywords = "ĐốiSoát.AI, MVP, hướng dẫn sử dụng, đối soát"
    core.comments = "Tài liệu dành cho thử nghiệm MVP; không dùng làm quy trình kế toán chính thức."

    doc.save(OUTPUT_FILE)
    return OUTPUT_FILE


if __name__ == "__main__":
    path = build_document()
    print(path.name)
