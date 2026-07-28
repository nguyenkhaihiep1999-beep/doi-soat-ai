from typing import Dict, Any, List

class ReportAgent:
    """
    Agent tự động tổng hợp báo cáo bằng tiếng Việt, tạo danh sách việc cần xử lý
    dành cho chủ hộ kinh doanh và kế toán đối ngoại.
    """

    @staticmethod
    def generate_summary_report(
        summary: Dict[str, int],
        matched_results: List[Dict[str, Any]],
        unmatched_orders: List[Dict[str, Any]],
        unmatched_transfers: List[Dict[str, Any]],
        anomalies: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        
        total_orders_amt = sum(r.get("order_amount", 0) for r in matched_results) + sum(o.get("amount", 0) for o in unmatched_orders)
        final_statuses = ("AUTO_MATCHED", "CONFIRMED_BY_USER")
        matched_amt = sum(r.get("transfer_amount", 0) for r in matched_results if r.get("status") in final_statuses)
        pending_amt = sum(r.get("transfer_amount", 0) for r in matched_results if r.get("status") == "NEEDS_CONFIRMATION")
        unpaid_amt = sum(o.get("amount", 0) for o in unmatched_orders)
        unlinked_amt = sum(t.get("amount", 0) for t in unmatched_transfers)

        # Generate Action Items
        action_items = []
        if summary.get("needs_review_count", 0) > 0:
            action_items.append(f"Cần duyệt thủ công {summary['needs_review_count']} đơn hàng có độ tin cậy mờ (60-89%).")

        if summary.get("rejected_count", 0) > 0:
            action_items.append(
                f"Xem lại {summary['rejected_count']} giao dịch đã từ chối; các khoản này chưa được ghi nhận vào doanh thu."
            )
        
        if summary.get("unmatched_orders_count", 0) > 0:
            action_items.append(f"Kiểm tra {summary['unmatched_orders_count']} đơn hàng chưa thấy tiền về tài khoản (Tổng tiền: {unpaid_amt:,.0f}đ).")
        
        if summary.get("unmatched_transfers_count", 0) > 0:
            action_items.append(f"Xác minh {summary['unmatched_transfers_count']} khoản chuyển khoản chưa gán được đơn (Tổng tiền: {unlinked_amt:,.0f}đ).")

        if anomalies:
            action_items.append(f"Xử lý {len(anomalies)} cảnh báo bất thường tài chính (trùng tiền hoặc lệch tiền lớn).")

        # Natural language report text
        report_text = f"""
📋 **BÁO CÁO TỔNG HỢP ĐỐI SOÁT DOANH THU**
- **Tổng số đơn hàng ghi nhận**: {summary.get('total_orders', 0)} đơn (Tổng giá trị: {total_orders_amt:,.0f}đ)
- **Doanh thu đã đối soát khớp tiền**: {matched_amt:,.0f}đ ({summary.get('matched_count', 0)} đơn đã khớp)
- **Tiền đang chờ xác nhận**: {pending_amt:,.0f}đ ({summary.get('needs_review_count', 0)} đơn)
- **Tiền tồn đọng chưa thu được**: {unpaid_amt:,.0f}đ ({summary.get('unmatched_orders_count', 0)} đơn chưa chuyển khoản)
- **Tiền thừa chưa rõ nguồn gốc**: {unlinked_amt:,.0f}đ ({summary.get('unmatched_transfers_count', 0)} giao dịch ngân hàng)

📌 **ĐÁNH GIÁ CHUNG**: 
Hệ thống đạt tỷ lệ đối soát hoàn tất {round((summary.get('matched_count', 0) / max(1, summary.get('total_orders', 1))) * 100)}%. Dữ liệu đã xác nhận có thể xuất gửi cho kế toán.
"""

        return {
            "total_orders_amount": total_orders_amt,
            "matched_amount": matched_amt,
            "pending_amount": pending_amt,
            "unpaid_amount": unpaid_amt,
            "unlinked_amount": unlinked_amt,
            "action_items": action_items,
            "report_text": report_text.strip()
        }
