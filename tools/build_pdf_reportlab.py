import os
import sys

if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, KeepTogether
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def build_pdf():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pdf_path = os.path.join(base_dir, "Huong_Dan_Su_Dung_DoiSoatAI.pdf")
    pdf_docs_path = os.path.join(base_dir, "docs", "Huong_Dan_Su_Dung_DoiSoatAI.pdf")

    # Register Unicode font for Vietnamese support
    font_path = r"C:\Windows\Fonts\arial.ttf"
    font_bold_path = r"C:\Windows\Fonts\arialbd.ttf"
    
    if os.path.exists(font_path) and os.path.exists(font_bold_path):
        pdfmetrics.registerFont(TTFont('Arial', font_path))
        pdfmetrics.registerFont(TTFont('Arial-Bold', font_bold_path))
        main_font = 'Arial'
        bold_font = 'Arial-Bold'
    else:
        main_font = 'Helvetica'
        bold_font = 'Helvetica-Bold'

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName=bold_font,
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1e1b4b"),
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName=main_font,
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#4338ca"),
        spaceAfter=15
    )

    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName=bold_font,
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#1e1b4b"),
        spaceBefore=12,
        spaceAfter=6
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName=main_font,
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#334155"),
        spaceAfter=6
    )

    bold_body_style = ParagraphStyle(
        'BoldBodyDark',
        parent=styles['Normal'],
        fontName=bold_font,
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#1e1b4b")
    )

    code_style = ParagraphStyle(
        'CodeStyle',
        parent=styles['Normal'],
        fontName=main_font,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#0284c7"),
        backColor=colors.HexColor("#f1f5f9"),
        borderColor=colors.HexColor("#cbd5e1"),
        borderWidth=0.5,
        borderPadding=6,
        spaceBefore=4,
        spaceAfter=8
    )

    story = []

    # Title Banner Block
    story.append(Paragraph("<b>ĐốiSoát.AI — Hướng Dẫn Sử Dụng Hệ Thống</b>", title_style))
    story.append(Paragraph("Nền tảng Đối chiếu Đơn hàng, Sao kê Ngân hàng & Hóa đơn Điện tử dành cho Kế toán & Hộ Kinh Doanh", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#4338ca"), spaceBefore=0, spaceAfter=12))

    # Section 1
    story.append(Paragraph("1. Tổng Quan Kiến Trúc 4 Agent AI Nghiệp Vụ", h2_style))
    story.append(Paragraph("Hệ thống bao gồm 4 Agent chuyên biệt tự động hóa toàn bộ chuỗi nghiệp vụ đối soát tài chính:", body_style))

    agent_data = [
        [Paragraph("<b>Agent / Engine</b>", bold_body_style), Paragraph("<b>Nhiệm Vụ & Chức Năng Cốt Lõi</b>", bold_body_style)],
        [Paragraph("<b>1. Ingestion Agent</b><br/>(normalizer.py)", body_style), Paragraph("Tự động làm sạch dữ liệu tiền tệ (VND), chuẩn hóa SĐT 10 số (0x...) và bóc tách mã đơn hàng từ nội dung chuyển khoản.", body_style)],
        [Paragraph("<b>2. Matching Engine</b><br/>(matcher.py)", body_style), Paragraph("Thuật toán ghép đối soát đa quy tắc (Rule-based & Fuzzy). Phân loại: ≥90% Khớp tự động (AUTO_MATCHED), 60-89% Chờ duyệt (NEEDS_CONFIRMATION).", body_style)],
        [Paragraph("<b>3. Anomaly Agent</b><br/>(anomaly_agent.py)", body_style), Paragraph("Quét và phát hiện rủi ro: Trùng tiền chuyển (DUPLICATE_PAYMENT), Lệch tiền >10% (HIGH_AMOUNT_DISPARITY), Tiền về chưa gán đơn (UNLINKED_HIGH_VALUE).", body_style)],
        [Paragraph("<b>4. Report Agent & XML Parser</b><br/>(report_agent.py / xml_parser.py)", body_style), Paragraph("Biên soạn báo cáo tiếng Việt tự nhiên, lập Checklist việc cần làm và bóc tách Hóa đơn điện tử XML (Thông tư 78 / Nghị định 123).", body_style)]
    ]

    t1 = Table(agent_data, colWidths=[150, 370])
    t1.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#e0e7ff")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#cbd5e1")),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t1)
    story.append(Spacer(1, 10))

    # Section 2
    story.append(Paragraph("2. Quy Trình Thao Tác 5 Bước Hàng Ngày", h2_style))
    
    steps = [
        ("Bước 1: Chuẩn bị file dữ liệu", "Chuẩn bị 3 file: Đơn hàng (.csv/.xlsx), Sao kê ngân hàng (Vietcombank, MB, Techcombank...), Hóa đơn điện tử (.xml)."),
        ("Bước 2: Tải file lên ứng dụng", "Truy cập giao diện web (http://localhost:8080 hoặc http://localhost:8000). Chọn thẻ '2. Tải file' hoặc bấm 'Nạp Dữ Liệu Mẫu 1-Click'."),
        ("Bước 3: Kiểm tra ánh xạ cột", "Vào thẻ '3. Ánh xạ cột' để xác nhận đúng cột Số tiền, Mã đơn, Nội dung chuyển khoản."),
        ("Bước 4: Review các ca mờ (Human-in-the-Loop)", "Vào thẻ '4. Review & Duyệt'. Nhấn 'Xác nhận' hoặc 'Từ chối' các ca có điểm tin cậy từ 60% đến 89%."),
        ("Bước 5: Xuất báo cáo cho kế toán", "Vào thẻ '5. Báo cáo & Xuất file'. Đọc phân tích từ Report Agent, kiểm tra Checklist và bấm 'Tải Báo Cáo Đối Soát (.csv)'.")
    ]

    for title, desc in steps:
        story.append(Paragraph(f"<b>• {title}</b>", bold_body_style))
        story.append(Paragraph(desc, body_style))

    story.append(Spacer(1, 10))

    # Section 3
    story.append(Paragraph("3. Hướng Dẫn Xử Lý Các Cảnh Báo Rủi Ro (Anomaly Alerts)", h2_style))

    anomaly_data = [
        [Paragraph("<b>Cảnh Báo</b>", bold_body_style), Paragraph("<b>Nguyên Nhân</b>", bold_body_style), Paragraph("<b>Quy Trình Xử Lý Khuyên Dùng</b>", bold_body_style)],
        [Paragraph("<b>DUPLICATE_PAYMENT</b><br/>(Trùng tiền chuyển)", body_style), Paragraph("Khách chuyển khoản 2 lần cho cùng 1 đơn hàng.", body_style), Paragraph("Xác nhận lịch sử ngân hàng và lập phiếu hoàn tiền khoản chuyển thừa.", body_style)],
        [Paragraph("<b>HIGH_AMOUNT_DISPARITY</b><br/>(Lệch tiền >10%)", body_style), Paragraph("Khách chuyển thiếu tiền hoặc tính sai tiền ship.", body_style), Paragraph("Bấm 'Từ chối' tại màn hình Review, liên hệ khách để thu nốt phần thiếu.", body_style)],
        [Paragraph("<b>UNLINKED_HIGH_VALUE</b><br/>(Tiền về chưa gán đơn)", body_style), Paragraph("Chuyển khoản ≥ 1.000.000đ nhưng không ghi mã đơn.", body_style), Paragraph("Tra cứu SĐT/tên chuyển khoản trên Zalo/Facebook để gán thủ công.", body_style)]
    ]

    t2 = Table(anomaly_data, colWidths=[130, 160, 230])
    t2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#fee2e2")),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#fca5a5")),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(t2)
    story.append(Spacer(1, 10))

    # Section 4
    story.append(Paragraph("4. Hướng Dẫn Khởi Chạy Hệ Thống", h2_style))
    story.append(Paragraph("<b>Khởi chạy bằng Python:</b>", body_style))
    story.append(Paragraph("cd backend &nbsp;|&nbsp; pip install -r requirements.txt &nbsp;|&nbsp; python -m uvicorn app.main:app --reload", code_style))
    
    story.append(Paragraph("<b>Khởi chạy bằng Docker:</b>", body_style))
    story.append(Paragraph("docker-compose up --build", code_style))

    story.append(Paragraph("<b>Tạo Link Dùng Thử Công Khai (Cloudflare Tunnel):</b>", body_style))
    story.append(Paragraph(".\\START_PUBLIC_TRIAL.ps1", code_style))

    # Build PDF
    doc.build(story)

    # Copy output to docs folder as well
    import shutil
    shutil.copy(pdf_path, pdf_docs_path)

    print("Successfully built PDF using ReportLab:")
    print(f"- Root: {pdf_path}")
    print(f"- Docs: {pdf_docs_path}")

if __name__ == "__main__":
    build_pdf()
