import sys
import os
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.api.routes import reconcile_full, ReconcileJsonRequest, get_sample_data

def run_test():
    sample = get_sample_data()
    
    xml_sample = """<?xml version="1.0" encoding="UTF-8"?>
    <HDon>
        <DLHDon>
            <TTin><KHHDon>1K26TAA</KHHDon><SHDon>0001001</SHDon></TTin>
            <NDHDon>
                <NMua><TenNM>Nguyễn Văn An</TenNM></NMua>
                <TToan><TgTTTBSo>450000</TgTTTBSo></TToan>
            </NDHDon>
        </DLHDon>
    </HDon>"""

    req = ReconcileJsonRequest(
        orders=sample["orders"],
        transfers=sample["transfers"],
        xml_content=xml_sample
    )

    print("\n==================================================")
    print("      TEST FULL BACKEND AGENTS PIPELINE           ")
    print("==================================================")
    result = reconcile_full(req)

    print(f"✅ Tự động khớp: {result['summary']['matched_count']} đơn")
    print(f"⚠️ Cần xác nhận: {result['summary']['needs_review_count']} đơn")
    print(f"🚨 Số cảnh báo bất thường: {len(result['anomalies'])} cảnh báo")
    
    if result["xml_invoice"]:
        print(f"🧾 Hóa đơn XML: {result['xml_invoice']['invoice_id']} ({result['xml_invoice']['buyer_name']}) - {result['xml_invoice']['total_amount']:,.0f}đ")

    print("\n--------------------------------------------------")
    print("BÁO CÁO KẾT XUẤT TỪ REPORT AGENT:")
    print("--------------------------------------------------")
    print(result["report"]["report_text"])

    print("\n📌 ACTION ITEMS CHECKLIST:")
    for idx, item in enumerate(result["report"]["action_items"], 1):
        print(f"  {idx}. {item}")

if __name__ == "__main__":
    run_test()
