import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Optional
from app.engine.normalizer import DataNormalizer

class XmlInvoiceParser:
    """
    Parser cho Hóa đơn điện tử Việt Nam (Định dạng XML theo Thông tư 78 / Nghị định 123).
    Trích xuất: Số hóa đơn, Ký hiệu, Ngày lập, Tên người mua, Mã số thuế, Tổng tiền thanh toán.
    """
    @staticmethod
    def parse_xml_invoice(xml_content: str) -> Dict[str, Any]:
        try:
            root = ET.fromstring(xml_content)
            
            # Helper to find text safely handling namespaces or variations
            def get_text(tags: List[str]) -> Optional[str]:
                for elem in root.iter():
                    # Strip namespace tag prefix if present e.g. {http://...}THDon -> THDon
                    tag_name = elem.tag.split('}')[-1] if '}' in elem.tag else elem.tag
                    if tag_name in tags and elem.text:
                        return elem.text.strip()
                return None

            # Extract fields
            invoice_no = get_text(["SHDon", "SoHoaDon", "InvoiceNo"]) or "HD_UNK"
            symbol = get_text(["KHHDon", "KyHieuHoaDon", "InvoiceSymbol"]) or ""
            date_str = get_text(["NLap", "NgayLap", "InvoiceDate"]) or ""
            buyer_name = get_text(["TenNM", "TenNguoiMua", "BuyerName"]) or "Khách hàng cá nhân"
            buyer_tax = get_text(["MSTNM", "MaSoThueNguoiMua", "BuyerTaxCode"]) or ""
            total_amount_str = get_text(["TgTTTBSo", "TongTienThanhToan", "TotalAmount"]) or "0"

            total_amount = DataNormalizer.clean_amount(total_amount_str)
            parsed_date = DataNormalizer.parse_datetime(date_str)

            return {
                "invoice_id": f"{symbol}_{invoice_no}".strip("_"),
                "invoice_no": invoice_no,
                "symbol": symbol,
                "invoice_date": str(parsed_date) if parsed_date else date_str,
                "buyer_name": buyer_name,
                "buyer_tax": buyer_tax,
                "total_amount": total_amount,
                "raw_xml_valid": True
            }
        except Exception as e:
            return {
                "invoice_id": "ERR_PARSING",
                "error": f"Lỗi đọc file XML hóa đơn: {str(e)}",
                "raw_xml_valid": False,
                "total_amount": 0.0
            }
