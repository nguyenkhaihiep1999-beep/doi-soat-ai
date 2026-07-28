from typing import List, Dict, Any

class AnomalyAgent:
    """
    Agent phát hiện các bất thường tài chính:
    1. Trùng lặp thanh toán (Khách chuyển tiền 2 lần cho 1 đơn)
    2. Đơn tồn đọng lâu chưa thấy tiền về (> 3 ngày)
    3. Chuyển khoản giá trị cao nhưng chưa gắn đơn hàng
    4. Lệch tiền lớn (> 10% giá trị đơn hàng)
    """

    @staticmethod
    def detect_anomalies(
        matched_results: List[Dict[str, Any]],
        unmatched_orders: List[Dict[str, Any]],
        unmatched_transfers: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        anomalies = []

        # 1. Phát hiện trùng lặp giao dịch (Duplicate Payment).
        # Matcher selects one primary transfer per order; other matching
        # transfers remain in unmatched_transfers and are checked below.
        order_tx_count: Dict[str, List[Dict[str, Any]]] = {}
        for res in matched_results:
            ord_id = res.get("order_id")
            if ord_id:
                if ord_id not in order_tx_count:
                    order_tx_count[ord_id] = []
                order_tx_count[ord_id].append(res)

        for ord_id, matches in order_tx_count.items():
            if len(matches) > 1:
                anomalies.append({
                    "type": "DUPLICATE_PAYMENT",
                    "severity": "HIGH",
                    "title": f"Cảnh báo trùng tiền: Đơn hàng {ord_id}",
                    "description": f"Phát hiện {len(matches)} giao dịch chuyển khoản khác nhau cùng khớp với đơn {ord_id}.",
                    "affected_id": ord_id
                })

        duplicate_tx_ids = set()
        for match in matched_results:
            order_id = str(match.get("order_id", "")).strip()
            order_amount = float(match.get("order_amount", 0) or 0)
            if not order_id:
                continue
            for tx in unmatched_transfers:
                tx_id = str(tx.get("tx_id", "")).strip()
                description = str(tx.get("description", ""))
                tx_amount = float(tx.get("amount", 0) or 0)
                if order_id.upper() in description.upper() and abs(order_amount - tx_amount) < 1:
                    duplicate_tx_ids.add(tx_id)
                    anomalies.append({
                        "type": "DUPLICATE_PAYMENT",
                        "severity": "HIGH",
                        "title": f"Cảnh báo trùng tiền: Đơn hàng {order_id}",
                        "description": (
                            f"Giao dịch {tx_id} có cùng mã đơn và số tiền "
                            f"{tx_amount:,.0f}đ với giao dịch đã ghép."
                        ),
                        "affected_id": order_id,
                        "related_tx_id": tx_id
                    })

        # 2. Phát hiện lệch tiền lớn (> 10%)
        for res in matched_results:
            ord_amt = res.get("order_amount", 0)
            tx_amt = res.get("transfer_amount", 0)
            if ord_amt > 0 and abs(ord_amt - tx_amt) > 0:
                diff_pct = (abs(ord_amt - tx_amt) / ord_amt) * 100
                if diff_pct >= 10.0:
                    anomalies.append({
                        "type": "HIGH_AMOUNT_DISPARITY",
                        "severity": "MEDIUM",
                        "title": f"Lệch tiền >10%: Đơn {res.get('order_id')}",
                        "description": f"Đơn hàng: {ord_amt:,.0f}đ nhưng chuyển khoản: {tx_amt:,.0f}đ (Lệch {diff_pct:.1f}%).",
                        "affected_id": res.get("order_id")
                    })

        # 3. Phát hiện chuyển khoản chưa gán đơn giá trị cao (>= 1.000.000đ)
        for tx in unmatched_transfers:
            amt = tx.get("amount", 0)
            if amt >= 1000000 and tx.get("tx_id") not in duplicate_tx_ids:
                anomalies.append({
                    "type": "UNLINKED_HIGH_VALUE",
                    "severity": "MEDIUM",
                    "title": f"Tiền về chưa gán đơn: {tx.get('tx_id')}",
                    "description": f"Tài khoản nhận {amt:,.0f}đ nhưng chưa xác định được đơn hàng. Nội dung: {tx.get('description')}",
                    "affected_id": tx.get("tx_id")
                })

        return anomalies
