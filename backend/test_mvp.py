import io
import unittest

from fastapi.testclient import TestClient
from openpyxl import Workbook

from app.api.routes import SESSION_STORE, get_sample_data
from app.main import app


class MvpFlowTests(unittest.TestCase):
    def setUp(self):
        SESSION_STORE.clear()
        self.client = TestClient(app)

    def _sample_result(self):
        sample = get_sample_data()
        response = self.client.post("/api/reconcile-full", json=sample)
        self.assertEqual(response.status_code, 200)
        return sample, response.json()

    def test_sample_reconciliation_is_stable(self):
        _, result = self._sample_result()
        self.assertEqual(result["summary"]["total_orders"], 200)
        self.assertGreaterEqual(result["summary"]["matched_count"], 100)

    def test_confirmation_refreshes_summary_and_report(self):
        sample, before = self._sample_result()
        pending = next(item for item in before["matched_results"] if item["status"] == "NEEDS_CONFIRMATION")

        response = self.client.post(
            "/api/confirm-match",
            json={"match_id": pending["id"], "action": "CONFIRM"},
        )
        self.assertEqual(response.status_code, 200)

        after = self.client.post("/api/reconcile-full", json=sample).json()
        self.assertEqual(after["summary"]["matched_count"], before["summary"]["matched_count"] + 1)
        self.assertEqual(after["summary"]["needs_review_count"], before["summary"]["needs_review_count"] - 1)
        self.assertGreater(after["report"]["matched_amount"], before["report"]["matched_amount"])

    def test_rejection_does_not_count_as_revenue(self):
        sample, before = self._sample_result()
        pending = next(item for item in before["matched_results"] if item["status"] == "NEEDS_CONFIRMATION")

        self.client.post(
            "/api/confirm-match",
            json={"match_id": pending["id"], "action": "REJECT"},
        )
        after = self.client.post("/api/reconcile-full", json=sample).json()
        self.assertEqual(after["summary"]["matched_count"], before["summary"]["matched_count"])
        self.assertEqual(after["summary"]["rejected_count"], 1)
        self.assertEqual(after["report"]["matched_amount"], before["report"]["matched_amount"])

    def test_public_trial_sessions_are_isolated(self):
        sample = get_sample_data()
        headers_a = {"X-Session-ID": "visitor-a"}
        headers_b = {"X-Session-ID": "visitor-b"}

        result_a = self.client.post("/api/reconcile-full", json=sample, headers=headers_a).json()
        result_b = self.client.post("/api/reconcile-full", json=sample, headers=headers_b).json()
        pending_a = next(item for item in result_a["matched_results"] if item["status"] == "NEEDS_CONFIRMATION")

        response = self.client.post(
            "/api/confirm-match",
            json={"match_id": pending_a["id"], "action": "CONFIRM"},
            headers=headers_a,
        )
        self.assertEqual(response.status_code, 200)

        after_a = self.client.post("/api/reconcile-full", json=sample, headers=headers_a).json()
        after_b = self.client.post("/api/reconcile-full", json=sample, headers=headers_b).json()
        self.assertEqual(after_a["summary"]["matched_count"], result_a["summary"]["matched_count"] + 1)
        self.assertEqual(after_b["summary"]["matched_count"], result_b["summary"]["matched_count"])
        self.assertEqual(after_b["summary"]["needs_review_count"], result_b["summary"]["needs_review_count"])

    def test_invalid_confirmation_is_rejected(self):
        response = self.client.post(
            "/api/confirm-match",
            json={"match_id": "unknown", "action": "INVALID"},
        )
        self.assertEqual(response.status_code, 422)

    def test_duplicate_payment_is_detected(self):
        payload = {
            "orders": [
                {"order_id": "DH1", "customer_name": "A", "phone": "0900000000", "amount": 1000000}
            ],
            "transfers": [
                {"tx_id": "T1", "description": "Thanh toan DH1", "amount": 1000000},
                {"tx_id": "T2", "description": "Thanh toan DH1", "amount": 1000000},
            ],
        }
        result = self.client.post("/api/reconcile-full", json=payload).json()
        anomaly_types = [item["type"] for item in result["anomalies"]]
        self.assertIn("DUPLICATE_PAYMENT", anomaly_types)
        self.assertNotIn("UNLINKED_HIGH_VALUE", anomaly_types)

    def test_csv_file_upload_flow(self):
        orders = "order_id,customer_name,phone,amount,date\nDH9,Nguyen Van A,0912345678,250000,2026-07-24\n"
        transfers = "tx_id,description,amount,date\nTX9,Thanh toan DH9,250000,2026-07-24\n"
        response = self.client.post(
            "/api/reconcile-files",
            files={
                "orders_file": ("orders.csv", io.BytesIO(orders.encode("utf-8")), "text/csv"),
                "transfers_file": ("transfers.csv", io.BytesIO(transfers.encode("utf-8")), "text/csv"),
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["summary"]["matched_count"], 1)

    def test_excel_file_upload_flow(self):
        def workbook_bytes(headers, row):
            workbook = Workbook()
            sheet = workbook.active
            sheet.append(headers)
            sheet.append(row)
            stream = io.BytesIO()
            workbook.save(stream)
            stream.seek(0)
            return stream

        response = self.client.post(
            "/api/reconcile-files",
            files={
                "orders_file": (
                    "orders.xlsx",
                    workbook_bytes(
                        ["Mã đơn", "Tên khách", "SĐT", "Số tiền", "Ngày"],
                        ["DH10", "Nguyễn Văn A", "0912345678", 350000, "24/07/2026"],
                    ),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                ),
                "transfers_file": (
                    "transfers.xlsx",
                    workbook_bytes(
                        ["Mã giao dịch", "Nội dung", "Tiền vào", "Ngày giao dịch"],
                        ["TX10", "Thanh toan DH10", 350000, "24/07/2026"],
                    ),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                ),
            },
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["summary"]["matched_count"], 1)

    def test_missing_required_columns_returns_clear_error(self):
        response = self.client.post(
            "/api/reconcile-files",
            files={
                "orders_file": ("orders.csv", io.BytesIO(b"name\nA\n"), "text/csv"),
                "transfers_file": (
                    "transfers.csv",
                    io.BytesIO(b"tx_id,description,amount\nT1,DH1,100000\n"),
                    "text/csv",
                ),
            },
        )
        self.assertEqual(response.status_code, 422)
        self.assertIn("thiếu cột bắt buộc", response.json()["detail"])

    def test_frontend_is_served_by_fastapi(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ĐốiSoát.AI", response.text)
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        self.assertEqual(response.headers["x-frame-options"], "DENY")

    def test_server_files_are_not_publicly_exposed(self):
        response = self.client.get("/backend/app/main.py")
        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
