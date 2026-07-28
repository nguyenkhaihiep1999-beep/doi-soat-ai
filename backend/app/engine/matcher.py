import difflib
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.engine.normalizer import DataNormalizer

class MatchingEngine:
    def __init__(self, confidence_auto_threshold: float = 0.90, confidence_review_threshold: float = 0.60):
        self.auto_thresh = confidence_auto_threshold
        self.review_thresh = confidence_review_threshold

    def match_orders_with_transfers(
        self,
        orders: List[Dict[str, Any]],
        transfers: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Main matching engine.
        
        `orders` schema expectation:
        [
          { "order_id": "DH1001", "customer_name": "Nguyễn Văn A", "phone": "0912345678", "amount": 500000, "date": "2026-07-20" },
          ...
        ]
        
        `transfers` schema expectation:
        [
          { "tx_id": "FT26001", "description": "Chuyen tien DH1001 Nguyen Van A", "amount": 500000, "date": "2026-07-20" },
          ...
        ]
        """
        results = []
        matched_tx_ids = set()
        matched_order_ids = set()

        # Pre-normalize records
        normalized_orders = []
        for ord_item in orders:
            ord_id = str(ord_item.get("order_id", "")).strip()
            amount = DataNormalizer.clean_amount(ord_item.get("amount"))
            phone = DataNormalizer.normalize_phone(ord_item.get("phone"))
            name = str(ord_item.get("customer_name", "")).strip()
            dt = DataNormalizer.parse_datetime(ord_item.get("date"))
            
            normalized_orders.append({
                "raw": ord_item,
                "order_id": ord_id,
                "customer_name": name,
                "normalized_name": DataNormalizer.normalize_text(name),
                "phone": phone,
                "amount": amount,
                "date": dt
            })

        normalized_transfers = []
        for tx_item in transfers:
            tx_id = str(tx_item.get("tx_id", "")).strip()
            amount = DataNormalizer.clean_amount(tx_item.get("amount"))
            desc = str(tx_item.get("description", "")).strip()
            dt = DataNormalizer.parse_datetime(tx_item.get("date"))
            extracted_codes = DataNormalizer.extract_order_codes(desc)
            phone_in_desc = DataNormalizer.extract_phone(desc)
            
            normalized_transfers.append({
                "raw": tx_item,
                "tx_id": tx_id,
                "description": desc,
                "normalized_description": DataNormalizer.normalize_text(desc),
                "amount": amount,
                "date": dt,
                "extracted_codes": extracted_codes,
                "extracted_phone": phone_in_desc
            })

        # Phase 1: High confidence exact matching (Order ID match + Amount match)
        for ord_data in normalized_orders:
            ord_id = ord_data["order_id"]
            if not ord_id:
                continue

            best_tx = None
            best_score = 0.0
            best_reason = ""

            for tx_data in normalized_transfers:
                tx_id = tx_data["tx_id"]
                if tx_id in matched_tx_ids:
                    continue

                desc_upper = tx_data["description"].upper()
                normalized_desc = tx_data["normalized_description"]
                codes = tx_data["extracted_codes"]
                
                # Check direct order code containment
                code_matched = (ord_id.upper() in desc_upper) or (ord_id.upper() in codes)
                amount_matched = (abs(ord_data["amount"] - tx_data["amount"]) < 1.0)
                phone_matched = (ord_data["phone"] and tx_data["extracted_phone"] and ord_data["phone"] == tx_data["extracted_phone"])

                score = 0.0
                reasons = []

                if code_matched and amount_matched:
                    score = 0.98
                    reasons.append("Mã đơn & Số tiền khớp 100%")
                elif code_matched and not amount_matched:
                    score = 0.75
                    reasons.append(f"Mã đơn khớp nhưng lệch tiền (Đơn: {ord_data['amount']:,.0f}đ, CK: {tx_data['amount']:,.0f}đ)")
                elif amount_matched and phone_matched:
                    score = 0.88
                    reasons.append("SĐT & Số tiền khớp")
                elif amount_matched:
                    # Accent-insensitive name matching in bank descriptions.
                    name_similarity = 0.0
                    normalized_name = ord_data["normalized_name"]
                    if normalized_name and normalized_name in normalized_desc:
                        name_similarity = 1.0
                    elif normalized_name:
                        name_similarity = difflib.SequenceMatcher(
                            None, normalized_name, normalized_desc
                        ).ratio()
                    
                    if name_similarity >= 0.4:
                        score = min(0.88, 0.70 + (name_similarity * 0.18))
                        reasons.append(f"Số tiền khớp & Tên gần giống ({int(name_similarity*100)}%)")
                    else:
                        score = 0.50
                        reasons.append("Số tiền khớp (Chưa rõ thông tin người chuyển)")

                if score > best_score:
                    best_score = score
                    best_tx = tx_data
                    best_reason = " + ".join(reasons)

            if best_tx and best_score >= self.review_thresh:
                status = "AUTO_MATCHED" if best_score >= self.auto_thresh else "NEEDS_CONFIRMATION"
                
                matched_tx_ids.add(best_tx["tx_id"])
                matched_order_ids.add(ord_id)

                results.append({
                    "id": f"{ord_id}_{best_tx['tx_id']}",
                    "order_id": ord_id,
                    "tx_id": best_tx["tx_id"],
                    "customer_name": ord_data["customer_name"],
                    "phone": ord_data["phone"],
                    "order_amount": ord_data["amount"],
                    "transfer_amount": best_tx["amount"],
                    "amount_diff": ord_data["amount"] - best_tx["amount"],
                    "transfer_desc": best_tx["description"],
                    "confidence": round(best_score, 2),
                    "status": status,
                    "reason": best_reason,
                    "order_raw": ord_data["raw"],
                    "transfer_raw": best_tx["raw"]
                })

        # Phase 2: Unmatched Orders
        unmatched_orders = []
        for ord_data in normalized_orders:
            if ord_data["order_id"] not in matched_order_ids:
                unmatched_orders.append({
                    "order_id": ord_data["order_id"],
                    "customer_name": ord_data["customer_name"],
                    "amount": ord_data["amount"],
                    "date": str(ord_data["date"]) if ord_data["date"] else None,
                    "status": "UNPAID_ORDER",
                    "reason": "Chưa tìm thấy giao dịch chuyển khoản tương ứng"
                })

        # Phase 3: Unmatched Transfers
        unmatched_transfers = []
        for tx_data in normalized_transfers:
            if tx_data["tx_id"] not in matched_tx_ids:
                unmatched_transfers.append({
                    "tx_id": tx_data["tx_id"],
                    "description": tx_data["description"],
                    "amount": tx_data["amount"],
                    "date": str(tx_data["date"]) if tx_data["date"] else None,
                    "status": "UNLINKED_TRANSFER",
                    "reason": "Tiền về tài khoản nhưng chưa ghép được đơn hàng"
                })

        summary = {
            "total_orders": len(orders),
            "total_transfers": len(transfers),
            "matched_count": len([r for r in results if r["status"] == "AUTO_MATCHED"]),
            "needs_review_count": len([r for r in results if r["status"] == "NEEDS_CONFIRMATION"]),
            "unmatched_orders_count": len(unmatched_orders),
            "unmatched_transfers_count": len(unmatched_transfers),
        }

        return {
            "summary": summary,
            "matched_results": results,
            "unmatched_orders": unmatched_orders,
            "unmatched_transfers": unmatched_transfers
        }
