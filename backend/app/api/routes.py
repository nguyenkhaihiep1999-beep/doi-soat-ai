from __future__ import annotations

import io
import csv
import re
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, File, Header, HTTPException, UploadFile
from pydantic import BaseModel

from app.engine.anomaly_agent import AnomalyAgent
from app.engine.matcher import MatchingEngine
from app.engine.report_agent import ReportAgent
from app.engine.xml_parser import XmlInvoiceParser

router = APIRouter()


class ReconcileJsonRequest(BaseModel):
    orders: List[Dict[str, Any]]
    transfers: List[Dict[str, Any]]
    xml_content: Optional[str] = None


class ConfirmMatchRequest(BaseModel):
    match_id: str
    action: Literal["CONFIRM", "REJECT"]


SESSION_STORE: Dict[str, Dict[str, Any]] = {}
MAX_SESSIONS = 500
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

ORDER_ALIASES = {
    "order_id": {"order_id", "ma_don", "ma_don_hang", "madon", "madonhang"},
    "customer_name": {"customer_name", "ten_khach", "ten_khach_hang", "khach_hang", "hoten"},
    "phone": {"phone", "sdt", "so_dien_thoai", "dien_thoai"},
    "amount": {"amount", "so_tien", "tong_tien", "gia_tri", "thanh_tien"},
    "date": {"date", "ngay", "ngay_tao", "ngay_dat_hang"},
}

TRANSFER_ALIASES = {
    "tx_id": {"tx_id", "ma_giao_dich", "magiaodich", "transaction_id", "so_but_toan"},
    "description": {"description", "noi_dung", "noi_dung_ck", "dien_giai", "mo_ta"},
    "amount": {"amount", "so_tien", "tien_vao", "ghi_co", "credit"},
    "date": {"date", "ngay", "ngay_giao_dich", "transaction_date"},
}


def _normalize_header(value: Any) -> str:
    text = str(value).strip().lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _get_session(raw_session_id: Any) -> Dict[str, Any]:
    session_id = raw_session_id if isinstance(raw_session_id, str) else "default"
    session_id = re.sub(r"[^a-zA-Z0-9_-]", "", session_id)[:64] or "default"
    if session_id not in SESSION_STORE:
        if len(SESSION_STORE) >= MAX_SESSIONS:
            SESSION_STORE.pop(next(iter(SESSION_STORE)))
        SESSION_STORE[session_id] = {"confirmed_matches": {}, "known_match_ids": set()}
    return SESSION_STORE[session_id]


def _map_columns(records: List[Dict[str, Any]], aliases: Dict[str, set[str]], label: str) -> List[Dict[str, Any]]:
    if not records:
        raise HTTPException(status_code=422, detail=f"File {label} không có dòng dữ liệu.")

    normalized_to_original = {_normalize_header(key): key for key in records[0].keys()}
    mapping: Dict[str, str] = {}
    for target, candidates in aliases.items():
        for candidate in candidates:
            if candidate in normalized_to_original:
                mapping[target] = normalized_to_original[candidate]
                break

    required = {"order_id", "amount"} if label == "đơn hàng" else {"tx_id", "description", "amount"}
    missing = sorted(required - mapping.keys())
    if missing:
        raise HTTPException(
            status_code=422,
            detail=f"File {label} thiếu cột bắt buộc: {', '.join(missing)}.",
        )

    return [
        {target: row.get(source) for target, source in mapping.items()}
        for row in records
    ]


async def _read_table(file: UploadFile, aliases: Dict[str, set[str]], label: str) -> List[Dict[str, Any]]:
    content = await file.read()
    if not content:
        raise HTTPException(status_code=422, detail=f"File {label} đang trống.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File {label} vượt quá giới hạn 10 MB.")

    suffix = Path(file.filename or "").suffix.lower()
    try:
        if suffix in {".xlsx", ".xls"}:
            import pandas as pd
            frame = pd.read_excel(io.BytesIO(content))
            frame = frame.where(pd.notnull(frame), None)
            records = frame.to_dict(orient="records")
        elif suffix == ".csv":
            decoded = None
            for encoding in ("utf-8-sig", "utf-8", "cp1258", "latin1"):
                try:
                    decoded = content.decode(encoding)
                    break
                except UnicodeDecodeError:
                    continue
            if decoded is None:
                raise ValueError("Không xác định được mã hóa CSV")
            records = list(csv.DictReader(io.StringIO(decoded)))
        else:
            raise HTTPException(status_code=415, detail=f"File {label} phải là CSV, XLS hoặc XLSX.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Không đọc được file {label}: {exc}") from exc

    return _map_columns(records, aliases, label)


def _refresh_summary(
    base_summary: Dict[str, int],
    matched_results: List[Dict[str, Any]],
    unmatched_orders: List[Dict[str, Any]],
    unmatched_transfers: List[Dict[str, Any]],
) -> Dict[str, int]:
    auto_count = sum(item["status"] == "AUTO_MATCHED" for item in matched_results)
    confirmed_count = sum(item["status"] == "CONFIRMED_BY_USER" for item in matched_results)
    review_count = sum(item["status"] == "NEEDS_CONFIRMATION" for item in matched_results)
    rejected_count = sum(item["status"] == "REJECTED_BY_USER" for item in matched_results)
    return {
        "total_orders": base_summary.get("total_orders", 0),
        "total_transfers": base_summary.get("total_transfers", 0),
        "auto_matched_count": auto_count,
        "confirmed_count": confirmed_count,
        "matched_count": auto_count + confirmed_count,
        "needs_review_count": review_count,
        "rejected_count": rejected_count,
        "unmatched_orders_count": len(unmatched_orders),
        "unmatched_transfers_count": len(unmatched_transfers),
    }


def _run_reconciliation(data: ReconcileJsonRequest, session_id: Any = "default") -> Dict[str, Any]:
    session = _get_session(session_id)
    confirmed_matches = session["confirmed_matches"]
    known_match_ids = session["known_match_ids"]
    result = MatchingEngine().match_orders_with_transfers(data.orders, data.transfers)

    for match in result["matched_results"]:
        known_match_ids.add(match["id"])
        if match["id"] in confirmed_matches:
            match["status"] = confirmed_matches[match["id"]]

    summary = _refresh_summary(
        result["summary"],
        result["matched_results"],
        result["unmatched_orders"],
        result["unmatched_transfers"],
    )
    anomalies = AnomalyAgent.detect_anomalies(
        result["matched_results"],
        result["unmatched_orders"],
        result["unmatched_transfers"],
    )
    report = ReportAgent.generate_summary_report(
        summary,
        result["matched_results"],
        result["unmatched_orders"],
        result["unmatched_transfers"],
        anomalies,
    )
    xml_invoice = XmlInvoiceParser.parse_xml_invoice(data.xml_content) if data.xml_content else None

    return {
        "summary": summary,
        "matched_results": result["matched_results"],
        "unmatched_orders": result["unmatched_orders"],
        "unmatched_transfers": result["unmatched_transfers"],
        "anomalies": anomalies,
        "report": report,
        "xml_invoice": xml_invoice,
    }


@router.get("/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "app": "ĐốiSoát.AI API Service",
        "version": "1.1.0-mvp",
        "agents": ["IngestionAgent", "MatchingEngine", "AnomalyAgent", "ReportAgent", "XmlInvoiceParser"],
    }


@router.post("/reconcile-full")
def reconcile_full(
    data: ReconcileJsonRequest,
    x_session_id: str = Header(default="default", alias="X-Session-ID"),
) -> Dict[str, Any]:
    if not data.orders or not data.transfers:
        raise HTTPException(status_code=422, detail="Cần có cả đơn hàng và giao dịch ngân hàng.")
    return _run_reconciliation(data, x_session_id)


@router.post("/reconcile-files")
async def reconcile_files(
    orders_file: UploadFile = File(...),
    transfers_file: UploadFile = File(...),
    xml_file: Optional[UploadFile] = File(None),
    x_session_id: str = Header(default="default", alias="X-Session-ID"),
) -> Dict[str, Any]:
    orders = await _read_table(orders_file, ORDER_ALIASES, "đơn hàng")
    transfers = await _read_table(transfers_file, TRANSFER_ALIASES, "sao kê")

    xml_content = None
    if xml_file and xml_file.filename:
        xml_bytes = await xml_file.read()
        if len(xml_bytes) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File XML vượt quá giới hạn 10 MB.")
        try:
            xml_content = xml_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=422, detail="File XML không dùng mã hóa UTF-8.") from exc

    return _run_reconciliation(
        ReconcileJsonRequest(orders=orders, transfers=transfers, xml_content=xml_content),
        x_session_id,
    )


@router.post("/confirm-match")
def confirm_match(
    req: ConfirmMatchRequest,
    x_session_id: str = Header(default="default", alias="X-Session-ID"),
) -> Dict[str, str]:
    session = _get_session(x_session_id)
    if req.match_id not in session["known_match_ids"]:
        raise HTTPException(status_code=404, detail="Không tìm thấy kết quả ghép cần duyệt.")
    new_status = "CONFIRMED_BY_USER" if req.action == "CONFIRM" else "REJECTED_BY_USER"
    session["confirmed_matches"][req.match_id] = new_status
    return {"status": "success", "match_id": req.match_id, "new_status": new_status}


@router.post("/reset-session")
def reset_session(
    x_session_id: str = Header(default="default", alias="X-Session-ID"),
) -> Dict[str, str]:
    session = _get_session(x_session_id)
    session["confirmed_matches"].clear()
    session["known_match_ids"].clear()
    return {"status": "success"}


from app.engine.sample_generator import generate_200_sample_data

@router.get("/sample-data")
def get_sample_data(count: int = 8) -> Dict[str, List[Dict[str, Any]]]:
    if count >= 100:
        orders, transfers = generate_200_sample_data()
        return {"orders": orders, "transfers": transfers}
        
    sample_orders = [
        {"order_id": "DH1001", "customer_name": "Nguyễn Văn An", "phone": "0912345678", "amount": 450000, "date": "2026-07-20 10:30"},
        {"order_id": "DH1002", "customer_name": "Trần Thị Bình", "phone": "0988776655", "amount": 1250000, "date": "2026-07-20 11:15"},
        {"order_id": "DH1003", "customer_name": "Lê Hoàng Cường", "phone": "0903112233", "amount": 320000, "date": "2026-07-20 14:00"},
        {"order_id": "DH1004", "customer_name": "Phạm Minh Đức", "phone": "0971223344", "amount": 890000, "date": "2026-07-21 09:20"},
        {"order_id": "DH1005", "customer_name": "Vũ Anh Dung", "phone": "0934556677", "amount": 600000, "date": "2026-07-21 15:45"},
        {"order_id": "DH1006", "customer_name": "Hoàng Tuyết Mai", "phone": "0966889900", "amount": 1500000, "date": "2026-07-22 08:30"},
        {"order_id": "DH1007", "customer_name": "Đặng Quốc Hùng", "phone": "0918223344", "amount": 2100000, "date": "2026-07-22 16:10"},
        {"order_id": "DH1008", "customer_name": "Ngô Bích Ngọc", "phone": "0944551122", "amount": 750000, "date": "2026-07-23 10:00"},
    ]
    sample_transfers = [
        {"tx_id": "FT26072001", "description": "CK TIEN DON DH1001 NGUYEN VAN AN", "amount": 450000, "date": "2026-07-20 10:35"},
        {"tx_id": "FT26072002", "description": "Tran Thi Binh chuyen khoan DH1002", "amount": 1250000, "date": "2026-07-20 11:20"},
        {"tx_id": "FT26072003", "description": "Le Hoang Cuong tra tien don hang", "amount": 320000, "date": "2026-07-20 14:10"},
        {"tx_id": "FT26072101", "description": "CK DON HANG DH1004 PHAM MINH DUC", "amount": 850000, "date": "2026-07-21 09:30"},
        {"tx_id": "FT26072102", "description": "CHUYEN KHOAN MOI 0934556677", "amount": 600000, "date": "2026-07-21 16:00"},
        {"tx_id": "FT26072201", "description": "CK HANG HOANG TUYET MAI DH1006", "amount": 1500000, "date": "2026-07-22 08:45"},
        {"tx_id": "FT26072301", "description": "TIEN HANG KHONG RO NOI DUNG", "amount": 1200000, "date": "2026-07-23 11:00"},
    ]
    return {"orders": sample_orders, "transfers": sample_transfers}
