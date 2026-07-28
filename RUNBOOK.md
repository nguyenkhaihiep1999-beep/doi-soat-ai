# HƯỚNG DẪN VẬN HÀNH DÀNH CHO KẾ TOÁN VÀ CHỦ HỘ KINH DOANH (RUNBOOK)

Bản tài liệu này hướng dẫn chi tiết quy trình thao tác đối soát hàng ngày, cách xử lý các trường hợp mờ, lệch tiền và quy chuẩn định dạng dữ liệu cho hệ thống **ĐốiSoát.AI**.

---

## 1. Quy Trình Thao Tác 5 Bước Hàng Ngày

1. **Bước 1: Chuẩn bị file**
   - File đơn hàng xuất từ Facebook / Zalo / Sàn TMĐT (định dạng CSV hoặc Excel).
   - File sao kê chuyển khoản từ ứng dụng ngân hàng (Vietcombank, MB, Techcombank, VPBank...).
   - File Hóa đơn điện tử XML (tải từ Tổng cục Thuế hoặc nhà cung cấp hóa đơn).

2. **Bước 2: Tải file lên ứng dụng**
   - Truy cập **[http://localhost:8080](http://localhost:8080)** khi chạy Docker, hoặc **[http://localhost:8000](http://localhost:8000)** khi chạy trực tiếp bằng Python.
   - Chọn thẻ **"2. Tải file đối soát & XML"** để chọn 3 file đã chuẩn bị.

3. **Bước 3: Kiểm tra ánh xạ cột**
   - Chuyển sang thẻ **"3. Ánh xạ cột"** để xác nhận tên cột chứa Số tiền, Mã đơn hàng, Nội dung chuyển khoản.

4. **Bước 4: Duyệt các trường hợp mờ (Human-in-the-loop)**
   - Chuyển sang thẻ **"4. Review & Duyệt"**.
   - Với các lệnh có điểm tin cậy từ 60% đến 89% (do tên khách hàng viết tắt hoặc chuyển lệch 5-10k tiền phí), nhấn **"Xác nhận"** hoặc **"Từ chối"**.

5. **Bước 5: Xuất báo cáo cho kế toán**
   - Chuyển sang thẻ **"5. Báo cáo & Xuất file"**.
   - Kiểm tra khối **Báo Cáo AI** và bấm **"Tải Báo Cáo Đối Soát (.csv)"** để tải file mở được bằng Excel về lưu trữ.

---

## 2. Quy Chuẩn Định Dạng File Đầu Vào

- **Mã đơn hàng**: Nên có tiền tố nhận diện rõ ràng như `DH1001`, `HD8839`, `#5092`.
- **Số tiền**: Hệ thống tự làm sạch dấu phẩy `,` hoặc chấm `.` hàng nghìn (ví dụ `500.000 đ` hay `500000` đều đọc chuẩn).
- **Số điện thoại**: Tự động chuyển đổi `84xxx` hoặc `+84xxx` về dạng `0xxx` tiêu chuẩn.

---

## 3. Cách Xử Lý 3 Cảnh Báo Thường Gặp

| Cảnh Báo | Nguyên Nhân | Cách Xử Lý |
| :--- | :--- | :--- |
| **Trùng tiền (`DUPLICATE_PAYMENT`)** | Khách hàng chuyển khoản 2 lần cho 1 đơn | Kiểm tra sao kê, nếu chuyển thừa 1 khoản thì lập phiếu hoàn tiền cho khách. |
| **Lệch tiền >10% (`HIGH_AMOUNT_DISPARITY`)** | Khách chuyển thiếu tiền hoặc tính sai tiền ship | Nhấn nút "Từ chối" trên màn hình Review và liên hệ khách thu nốt phần thiếu. |
| **Tiền về chưa gán đơn (`UNLINKED_HIGH_VALUE`)** | Chuyển khoản không ghi nội dung mã đơn | Tra cứu SĐT hoặc tên người chuyển trên Zalo/Facebook để gán đúng đơn. |
