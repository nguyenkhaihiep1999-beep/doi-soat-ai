"""
Script tự động tạo file PDF Hướng dẫn sử dụng cho ĐốiSoát.AI
Sử dụng Microsoft Edge Headless để render PDF từ HTML template.
"""
import subprocess
import os
import sys
import shutil

if sys.stdout:
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def generate_pdf():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    html_template = os.path.join(base_dir, "docs", "pdf_template.html")
    output_pdf_root = os.path.join(base_dir, "Huong_Dan_Su_Dung_DoiSoatAI.pdf")
    output_pdf_docs = os.path.join(base_dir, "docs", "Huong_Dan_Su_Dung_DoiSoatAI.pdf")

    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    
    if not os.path.exists(html_template):
        print(f"Error: HTML template not found at {html_template}")
        return False

    html_url = "file:///" + html_template.replace('\\', '/')

    cmd = [
        edge_path,
        "--headless",
        "--disable-gpu",
        f"--print-to-pdf={output_pdf_root}",
        "--no-pdf-header-footer",
        html_url
    ]

    print("Generating PDF from HTML template...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if os.path.exists(output_pdf_root):
        shutil.copy(output_pdf_root, output_pdf_docs)
        print("Successfully created PDF files at:")
        print(f"1. {output_pdf_root}")
        print(f"2. {output_pdf_docs}")
        return True
    else:
        print(f"Error generating PDF: {result.stderr}")
        return False

if __name__ == "__main__":
    generate_pdf()
