# ĐốiSoát.AI - Nền tảng đối chiếu đơn hàng, chuyển khoản và hóa đơn cho hộ kinh doanh

> **Tầm nhìn**: Bắt đầu bằng một công cụ đối soát file Excel/CSV có thể thu phí; mở rộng thành hệ điều hành tài chính (Financial Operations OS) dành cho hộ kinh doanh Việt Nam.

---

## 🛠️ Kiến Trúc Công Nghệ & 4 Agent Nghiệp Vụ

Dự án được xây dựng theo kiến trúc **4 Agent Nghiệp Vụ Cốt Lõi** theo bản kế hoạch 12 tuần:

1. **Ingestion Agent (`normalizer.py`)**:
   - Tự động làm sạch dữ liệu tiền tệ (VND), chuẩn hóa số điện thoại dạng 10 số `0x...` và bóc tách mã đơn hàng từ nội dung chuyển khoản ngân hàng.

2. **Matching Engine (`matcher.py`)**:
   - Thuật toán ghép đối soát đa quy tắc (Rule-based & Fuzzy matching) tính điểm **Confidence Score**:
     - `>= 90%`: Tự động khớp (`AUTO_MATCHED`).
     - `60% - 89%`: Yêu cầu duyệt thủ công (`NEEDS_CONFIRMATION` - Human-in-the-loop).
     - `< 60%`: Chưa khớp.

3. **Anomaly Agent (`anomaly_agent.py`)**:
   - Tự động quét và phát hiện các rủi ro tài chính:
     - **Duplicate Payment**: 1 đơn nhận được nhiều chuyển khoản.
     - **High Amount Disparity**: Chuyển khoản lệch >10% so với tiền đơn.
     - **Unlinked High Value**: Khoản chuyển khoản từ 1.000.000đ trở lên chưa gán được đơn hàng.

4. **Report Agent (`report_agent.py`)**:
   - Tổng hợp báo cáo doanh thu ngôn ngữ tự nhiên tiếng Việt và tự động lập **Danh Sách Việc Cần Làm (Checklist Action Items)** dành cho chủ shop & cố vấn kế toán.

5. **XML E-Invoice Parser (`xml_parser.py`)**:
   - Đọc và bóc tách Hóa đơn điện tử XML theo Thông tư 78 / Nghị định 123 của Tổng cục Thuế để hỗ trợ **3-Way Matching**.

---

## 🚀 Hướng Dẫn Khởi Chạy Nhanh

### 1. Chạy trực tiếp bằng Python
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Mở **[http://localhost:8000](http://localhost:8000)** và bấm **"Nạp Dữ Liệu Mẫu 1-Click"**.

### 2. Chạy bộ kiểm thử MVP
```bash
cd backend
python -m unittest -v test_mvp.py
python test_engine.py
```

### 3. Khởi Chạy Bằng Docker
```bash
docker-compose up --build
```

Sau khi container khởi động, mở **[http://localhost:8080](http://localhost:8080)**.

### 4. Tạo link dùng thử công khai, không cần tên miền

Mở PowerShell tại thư mục dự án và chạy:

```powershell
.\START_PUBLIC_TRIAL.ps1
```

Script sẽ build ứng dụng, chạy Docker và in ra link ngẫu nhiên dạng
`https://...trycloudflare.com` để chia sẻ. Giữ Docker Desktop và máy tính hoạt
động để link tiếp tục truy cập được. Link có thể thay đổi khi container tunnel
được tạo lại; đây là chế độ thử nghiệm, chưa phải hạ tầng production.

---

## 📁 Cấu Trúc Thư Mục Dự Án

```
d:\Đối soát.AI\
├── backend/
│   ├── app/
│   │   ├── engine/
│   │   │   ├── normalizer.py      # Data Ingestion & Cleaning
│   │   │   ├── matcher.py         # Multi-rule Matching Engine
│   │   │   ├── xml_parser.py      # XML E-Invoice Parser (Thông tư 78)
│   │   │   ├── anomaly_agent.py   # Risk & Anomaly Detection Agent
│   │   │   └── report_agent.py    # Report Generator Agent
│   │   └── api/
│   │       └── routes.py          # Unified REST API Endpoints
│   ├── requirements.txt
│   ├── app/main.py                # FastAPI Service + giao diện web
│   └── test_engine.py             # Independent Pipeline Test
├── frontend/
│   ├── index.html                 # Web UI 5 màn hình MVP
│   ├── styles.css                 # Styling hiện đại (Dark/Light mode)
│   └── app.js                     # Live Web Matching, Anomaly Alert & Export
├── sample_data/
│   ├── orders_sample.csv          # File đơn hàng mẫu
│   ├── bank_statement_sample.csv  # File sao kê ngân hàng mẫu
│   └── invoice_sample.xml         # File hóa đơn điện tử XML mẫu
├── Dockerfile
├── docker-compose.yml
└── RUNBOOK.md                     # Hướng dẫn vận hành dành cho Kế toán & Chủ shop
```
