const API_BASE = "/api";
const SESSION_STORAGE_KEY = "doisoat_trial_session";
const SESSION_ID = getOrCreateSessionId();

const APP_STATE = {
    sourceMode: null,
    demoPayload: null,
    files: { orders: null, transfers: null, xml: null },
    filesDirty: false,
    result: null,
    activeFilter: "ALL",
    isBusy: false
};

document.addEventListener("DOMContentLoaded", () => {
    initNavigation();
    initEventListeners();
    injectExperienceElements();
    checkApiHealth();
});

function initNavigation() {
    const tabTitles = {
        "tab-dashboard": ["Tổng quan đối soát doanh thu", "Một nguồn dữ liệu thống nhất từ đơn hàng, ngân hàng và hóa đơn điện tử"],
        "tab-upload": ["Tải dữ liệu đối soát", "Hỗ trợ CSV, XLS, XLSX và hóa đơn điện tử XML — tối đa 10 MB mỗi file"],
        "tab-mapping": ["Kiểm tra cấu trúc dữ liệu", "Hệ thống tự nhận diện các tên cột phổ biến bằng tiếng Việt và tiếng Anh"],
        "tab-review": ["Duyệt kết quả cần làm rõ", "Xác nhận hoặc từ chối các trường hợp có độ tin cậy từ 60% đến 89%"],
        "tab-export": ["Báo cáo và xuất kết quả", "Chỉ ghi nhận doanh thu đã khớp tự động hoặc đã được bạn xác nhận"],
        "tab-pricing": ["Chương trình trải nghiệm Pilot", "Dùng thử luồng đối soát hoàn chỉnh trước khi kết nối dữ liệu thật"]
    };

    document.querySelectorAll(".nav-item").forEach((button) => {
        button.addEventListener("click", () => {
            setActiveTab(button.dataset.tab);
            const title = tabTitles[button.dataset.tab];
            if (title) {
                document.getElementById("current-tab-title").textContent = title[0];
                document.getElementById("current-tab-sub").textContent = title[1];
            }
        });
    });
}

function setActiveTab(tabId) {
    document.querySelectorAll(".nav-item").forEach((item) => {
        item.classList.toggle("active", item.dataset.tab === tabId);
    });
    document.querySelectorAll(".tab-pane").forEach((pane) => {
        pane.classList.toggle("active", pane.id === tabId);
    });
}

function initEventListeners() {
    const btnDemo = document.getElementById("btn-load-demo");
    if (btnDemo) btnDemo.addEventListener("click", loadDemoData);
    const btn200 = document.getElementById("btn-load-demo-200");
    if (btn200) btn200.addEventListener("click", loadDemoData200);
    const btnInline = document.getElementById("btn-load-demo-inline");
    if (btnInline) btnInline.addEventListener("click", (e) => { e.preventDefault(); loadDemoData200(); });
    const btnUploadTabDemo = document.getElementById("btn-upload-tab-demo");
    if (btnUploadTabDemo) btnUploadTabDemo.addEventListener("click", loadDemoData200);

    const btnRun = document.getElementById("btn-run-matching");
    if (btnRun) btnRun.addEventListener("click", runMatchingEngine);
    const btnExport = document.getElementById("btn-export-excel");
    if (btnExport) btnExport.addEventListener("click", exportReportCSV);

    const fileOrders = document.getElementById("file-orders");
    if (fileOrders) fileOrders.addEventListener("change", (event) => selectFile(event, "orders"));
    const fileTransfers = document.getElementById("file-transfers");
    if (fileTransfers) fileTransfers.addEventListener("change", (event) => selectFile(event, "transfers"));
    const fileXml = document.getElementById("file-xml");
    if (fileXml) fileXml.addEventListener("change", (event) => selectFile(event, "xml"));

    document.querySelectorAll(".filter-chip").forEach((chip) => {
        chip.addEventListener("click", () => {
            document.querySelectorAll(".filter-chip").forEach((item) => item.classList.remove("active"));
            chip.classList.add("active");
            APP_STATE.activeFilter = chip.dataset.filter;
            renderDashboardTable();
        });
    });
}

function injectExperienceElements() {
    const status = document.createElement("div");
    status.id = "api-status";
    status.className = "api-status checking";
    status.innerHTML = '<span class="status-dot"></span><span>Đang kết nối</span>';
    document.querySelector(".header-actions").prepend(status);

    const toastRegion = document.createElement("div");
    toastRegion.id = "toast-region";
    toastRegion.className = "toast-region";
    toastRegion.setAttribute("aria-live", "polite");
    document.body.appendChild(toastRegion);
}

async function checkApiHealth() {
    const status = document.getElementById("api-status");
    try {
        const response = await fetch(`${API_BASE}/health`, { headers: sessionHeaders() });
        if (!response.ok) throw new Error("API unavailable");
        status.className = "api-status online";
        status.innerHTML = '<span class="status-dot"></span><span>Hệ thống sẵn sàng</span>';
    } catch {
        status.className = "api-status offline";
        status.innerHTML = '<span class="status-dot"></span><span>Mất kết nối</span>';
        showToast("Không kết nối được máy chủ đối soát. Hãy khởi động lại ứng dụng.", "error", 7000);
    }
}

function selectFile(event, type) {
    const file = event.target.files[0];
    if (!file) return;

    const allowed = {
        orders: [".csv", ".xls", ".xlsx"],
        transfers: [".csv", ".xls", ".xlsx"],
        xml: [".xml"]
    };
    const extension = `.${file.name.split(".").pop().toLowerCase()}`;
    if (!allowed[type].includes(extension)) {
        showToast(`Định dạng ${extension} chưa được hỗ trợ.`, "error");
        event.target.value = "";
        return;
    }
    if (file.size > 10 * 1024 * 1024) {
        showToast("File vượt quá giới hạn 10 MB.", "error");
        event.target.value = "";
        return;
    }

    APP_STATE.files[type] = file;
    APP_STATE.sourceMode = "files";
    APP_STATE.demoPayload = null;
    if (type !== "xml") {
        APP_STATE.filesDirty = true;
        clearResultView();
    }

    const labels = {
        orders: "file-orders-name",
        transfers: "file-transfers-name",
        xml: "file-xml-name"
    };
    const clearBtns = {
        orders: "btn-clear-orders",
        transfers: "btn-clear-transfers",
        xml: "btn-clear-xml"
    };
    document.getElementById(labels[type]).textContent = `${file.name} · ${formatFileSize(file.size)} · Sẵn sàng`;
    const clearBtn = document.getElementById(clearBtns[type]);
    if (clearBtn) clearBtn.style.display = "inline-block";

    if (APP_STATE.files.orders && APP_STATE.files.transfers) {
        showToast("Đã đủ dữ liệu. Nhấn “Bắt đầu đối soát” để khởi chạy.", "success");
    }
}

function clearUploadedFile(type) {
    APP_STATE.files[type] = null;
    const fileInputs = { orders: "file-orders", transfers: "file-transfers", xml: "file-xml" };
    const labels = { orders: "file-orders-name", transfers: "file-transfers-name", xml: "file-xml-name" };
    const clearBtns = { orders: "btn-clear-orders", transfers: "btn-clear-transfers", xml: "btn-clear-xml" };

    const inputElem = document.getElementById(fileInputs[type]);
    if (inputElem) inputElem.value = "";
    document.getElementById(labels[type]).textContent = "Chưa chọn file";
    const clearBtn = document.getElementById(clearBtns[type]);
    if (clearBtn) clearBtn.style.display = "none";

    if (!APP_STATE.files.orders && !APP_STATE.files.transfers && !APP_STATE.files.xml) {
        APP_STATE.sourceMode = null;
    }
    APP_STATE.filesDirty = true;
    clearResultView();
    const nameMap = { orders: "đơn hàng", transfers: "sao kê ngân hàng", xml: "XML hóa đơn" };
    showToast(`Đã xóa file ${nameMap[type]}. Bạn có thể chọn file khác.`, "info");
}

async function loadDemoData() {
    return loadDemoData200();
}

async function loadDemoData200() {
    if (APP_STATE.isBusy) return;
    setBusy(true, "Đang nạp 200 mẫu dữ liệu test đối soát...");
    try {
        await fetch(`${API_BASE}/reset-session`, { method: "POST", headers: sessionHeaders() });
        const response = await fetch(`${API_BASE}/sample-data?count=200`);
        const payload = await parseApiResponse(response);
        APP_STATE.sourceMode = "demo";
        APP_STATE.demoPayload = payload;
        APP_STATE.files = { orders: null, transfers: null, xml: null };
        APP_STATE.filesDirty = false;

        document.getElementById("file-orders-name").textContent = `${payload.orders.length} đơn hàng mẫu · Sẵn sàng`;
        document.getElementById("file-transfers-name").textContent = `${payload.transfers.length} giao dịch mẫu · Sẵn sàng`;
        document.getElementById("file-xml-name").textContent = "Hóa đơn mẫu 1K26TAA_0001001 · Sẵn sàng";

        ["btn-clear-orders", "btn-clear-transfers", "btn-clear-xml"].forEach((id) => {
            const b = document.getElementById(id);
            if (b) b.style.display = "none";
        });

        await reconcileCurrentSource();
        setActiveTab("tab-dashboard");
        showToast("Đã đối soát 200 dữ liệu mẫu thành công!", "success");
    } catch (error) {
        showToast(error.message, "error", 7000);
    } finally {
        setBusy(false);
    }
}
async function runMatchingEngine() {
    if (APP_STATE.isBusy) return;
    if (!APP_STATE.sourceMode) {
        showToast("Hãy nạp dữ liệu mẫu hoặc chọn hai file đối soát trước.", "warning");
        setActiveTab("tab-upload");
        return;
    }
    if (APP_STATE.sourceMode === "files" && (!APP_STATE.files.orders || !APP_STATE.files.transfers)) {
        showToast("Cần chọn cả file đơn hàng và file sao kê ngân hàng.", "warning");
        setActiveTab("tab-upload");
        return;
    }

    setBusy(true, "Đang phân tích và ghép giao dịch...");
    try {
        await reconcileCurrentSource();
        setActiveTab("tab-dashboard");
        showToast("Đối soát hoàn tất. Các trường hợp cần chú ý đã được đánh dấu.", "success");
    } catch (error) {
        showToast(error.message, "error", 8000);
    } finally {
        setBusy(false);
    }
}

async function reconcileCurrentSource() {
    let response;
    if (APP_STATE.sourceMode === "demo") {
        response = await fetch(`${API_BASE}/reconcile-full`, {
            method: "POST",
            headers: sessionHeaders({ "Content-Type": "application/json" }),
            body: JSON.stringify({
                ...APP_STATE.demoPayload,
                xml_content: demoXmlContent()
            })
        });
    } else {
        if (APP_STATE.filesDirty) {
            await fetch(`${API_BASE}/reset-session`, { method: "POST", headers: sessionHeaders() });
            APP_STATE.filesDirty = false;
        }
        const form = new FormData();
        form.append("orders_file", APP_STATE.files.orders);
        form.append("transfers_file", APP_STATE.files.transfers);
        if (APP_STATE.files.xml) form.append("xml_file", APP_STATE.files.xml);
        response = await fetch(`${API_BASE}/reconcile-files`, {
            method: "POST",
            headers: sessionHeaders(),
            body: form
        });
    }

    APP_STATE.result = await parseApiResponse(response);
    updateUI();
}

async function parseApiResponse(response) {
    let payload;
    try {
        payload = await response.json();
    } catch {
        throw new Error("Máy chủ trả về dữ liệu không hợp lệ.");
    }
    if (!response.ok) {
        const detail = Array.isArray(payload.detail)
            ? payload.detail.map((item) => item.msg).join(", ")
            : payload.detail;
        throw new Error(detail || "Không thể xử lý yêu cầu.");
    }
    return payload;
}

function demoXmlContent() {
    return `<?xml version="1.0" encoding="UTF-8"?>
<HDon>
  <DLHDonId="HD1001">
    <TTChung>
      <KHMSHDon>1</KHMSHDon>
      <KHHDon>K26TAA</KHHDon>
      <SHDon>0001001</SHDon>
      <NLap>2026-07-20</NLap>
    </TTChung>
    <NDHDon>
      <NBan><Ten>CÔNG TY TNHH ĐỐI SOÁT VÀ NGUYÊN TẮC THIẾT KẾ</Ten><MST>0109988776</MST></NBan>
      <NMua><Ten>Nguyễn Văn An</Ten><MST></MST></NMua>
      <DSHHang>
        <HHDVu><TCat>Đơn hàng DH1001</TCat><STT>1</STT><Tien>450000</Tien></HHDVu>
      </DSHHang>
      <TToan><TgTTien>450000</TgTTien></TToan>
    </NDHDon>
  </DLHDonId>
</HDon>`;
}

function updateUI() {
    const { summary } = APP_STATE.result;
    document.getElementById("kpi-total-orders").textContent = summary.total_orders;
    document.getElementById("kpi-total-transfers").textContent = summary.total_transfers;
    document.getElementById("kpi-auto-matched").textContent = summary.matched_count;
    document.getElementById("kpi-auto-rate").textContent =
        `Tỷ lệ hoàn tất: ${Math.round((summary.matched_count / Math.max(summary.total_orders, 1)) * 100)}%`;
    document.getElementById("kpi-needs-review").textContent = summary.needs_review_count;
    document.getElementById("kpi-unpaid").textContent = summary.unmatched_orders_count;
    document.getElementById("review-pending-badge").textContent = summary.needs_review_count;

    renderAnomalies();
    renderDashboardTable();
    renderReviewTable();
    renderExportPreview();
    updateRevenueUI();
}

function updateRevenueUI() {
    if (!APP_STATE.result || !APP_STATE.result.report) return;
    const report = APP_STATE.result.report;
    const totalAmt = report.total_orders_amount || 0;
    const matchedAmt = report.matched_amount || 0;
    const pendingAmt = report.pending_amount || 0;
    const unpaidAmt = report.unpaid_amount || 0;

    const matchedPct = totalAmt > 0 ? Math.round((matchedAmt / totalAmt) * 100) : 0;
    const pendingPct = totalAmt > 0 ? Math.round((pendingAmt / totalAmt) * 100) : 0;
    const unpaidPct = totalAmt > 0 ? Math.round((unpaidAmt / totalAmt) * 100) : 0;

    const fmt = (v) => new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(v);

    document.getElementById("rev-total-amt").textContent = fmt(totalAmt);
    document.getElementById("rev-total-count").textContent = `${APP_STATE.result.summary.total_orders} đơn phát sinh`;

    document.getElementById("rev-matched-amt").textContent = fmt(matchedAmt);
    document.getElementById("rev-matched-pct").textContent = `Chiếm ${matchedPct}% tổng doanh thu`;

    document.getElementById("rev-pending-amt").textContent = fmt(pendingAmt);
    document.getElementById("rev-pending-count").textContent = `${APP_STATE.result.summary.needs_review_count} giao dịch cần duyệt`;

    document.getElementById("rev-unpaid-amt").textContent = fmt(unpaidAmt);
    document.getElementById("rev-unpaid-count").textContent = `${APP_STATE.result.summary.unmatched_orders_count} đơn chưa thấy tiền`;

    document.getElementById("rev-rate-text").textContent = `Đã thu: ${matchedPct}% | Chờ duyệt: ${pendingPct}% | Chưa thu: ${unpaidPct}%`;

    document.getElementById("bar-matched").style.width = `${matchedPct}%`;
    document.getElementById("bar-pending").style.width = `${pendingPct}%`;
    document.getElementById("bar-unpaid").style.width = `${unpaidPct}%`;
}

function clearResultView() {
    APP_STATE.result = null;
    ["kpi-total-orders", "kpi-total-transfers", "kpi-auto-matched", "kpi-needs-review", "kpi-unpaid", "review-pending-badge"]
        .forEach((id) => { document.getElementById(id).textContent = "0"; });
    document.getElementById("kpi-auto-rate").textContent = "Tỷ lệ hoàn tất: 0%";
    document.getElementById("anomaly-container").innerHTML = "";
    document.getElementById("dashboard-table-body").innerHTML =
        '<tr><td colspan="8" class="text-center empty-state">Dữ liệu đã thay đổi. Nhấn “Chạy Engine Đối Soát” để cập nhật kết quả.</td></tr>';
    document.getElementById("review-table-body").innerHTML =
        '<tr><td colspan="5" class="text-center empty-state">Chưa có giao dịch cần duyệt.</td></tr>';
    document.getElementById("export-preview-stats").innerHTML =
        '<div class="empty-state">Chạy đối soát để xem báo cáo.</div>';
}

function renderAnomalies() {
    const container = document.getElementById("anomaly-container");
    const anomalies = APP_STATE.result?.anomalies || [];
    if (!anomalies.length) {
        container.innerHTML = '<div class="all-clear"><span>✓</span><div><strong>Không phát hiện bất thường nghiêm trọng</strong><p>Bạn chỉ cần xử lý các giao dịch đang chờ duyệt.</p></div></div>';
        return;
    }

    container.innerHTML = anomalies.map((item) => `
        <article class="anomaly-card ${item.severity === "HIGH" ? "danger" : "warning"}">
            <div class="anomaly-icon">${item.severity === "HIGH" ? "!" : "⚠"}</div>
            <div>
                <strong>${escapeHtml(item.title)}</strong>
                <p>${escapeHtml(item.description)}</p>
            </div>
        </article>
    `).join("");
}

function renderDashboardTable() {
    const tbody = document.getElementById("dashboard-table-body");
    let rows = APP_STATE.result?.matched_results || [];
    if (APP_STATE.activeFilter !== "ALL") {
        rows = rows.filter((item) => item.status === APP_STATE.activeFilter);
    }
    if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center empty-state">Không có giao dịch phù hợp với bộ lọc.</td></tr>';
        return;
    }

    tbody.innerHTML = rows.map((item) => `
        <tr>
            <td><strong>${escapeHtml(item.order_id)}</strong></td>
            <td>${escapeHtml(item.customer_name)}</td>
            <td>${formatMoney(item.order_amount)}</td>
            <td><strong>${formatMoney(item.transfer_amount)}</strong></td>
            <td><span class="xml-note">${escapeHtml(getXmlInfo(item))}</span></td>
            <td class="muted-cell">${escapeHtml(item.transfer_desc)}</td>
            <td><strong class="${item.confidence >= 0.9 ? "confidence-high" : "confidence-review"}">${Math.round(item.confidence * 100)}%</strong></td>
            <td><span class="status-badge ${item.status}">${getStatusLabel(item.status)}</span></td>
        </tr>
    `).join("");
}

function renderReviewTable() {
    const tbody = document.getElementById("review-table-body");
    const rows = (APP_STATE.result?.matched_results || []).filter((item) =>
        ["NEEDS_CONFIRMATION", "CONFIRMED_BY_USER", "REJECTED_BY_USER"].includes(item.status)
    );
    if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center empty-state">Không có giao dịch cần duyệt. Dữ liệu đã sẵn sàng để xuất báo cáo.</td></tr>';
        return;
    }

    tbody.innerHTML = rows.map((item) => `
        <tr data-match-id="${escapeHtml(item.id)}">
            <td>
                <strong>Đơn ${escapeHtml(item.order_id)}</strong>
                <div class="cell-sub">${escapeHtml(item.customer_name)} · ${escapeHtml(item.phone || "Không có SĐT")}</div>
                <div class="money-primary">${formatMoney(item.order_amount)}</div>
            </td>
            <td>
                <strong>${escapeHtml(item.tx_id)}</strong>
                <div class="cell-sub">${escapeHtml(item.transfer_desc)}</div>
                <div class="money-success">${formatMoney(item.transfer_amount)}</div>
            </td>
            <td>
                <strong class="confidence-review">${Math.round(item.confidence * 100)}%</strong>
                <div class="cell-sub">${escapeHtml(item.reason)}</div>
            </td>
            <td><span class="status-badge ${item.status}">${getStatusLabel(item.status)}</span></td>
            <td>
                ${item.status === "NEEDS_CONFIRMATION" ? `
                    <div class="review-actions">
                        <button class="btn btn-sm btn-success" onclick="confirmReview('${escapeJs(item.id)}', true)">Xác nhận</button>
                        <button class="btn btn-sm btn-danger" onclick="confirmReview('${escapeJs(item.id)}', false)">Từ chối</button>
                    </div>
                ` : '<span class="processed-label">Đã xử lý</span>'}
            </td>
        </tr>
    `).join("");
}

async function confirmReview(matchId, approved) {
    if (APP_STATE.isBusy) return;
    setBusy(true, approved ? "Đang xác nhận giao dịch..." : "Đang từ chối giao dịch...");
    try {
        const response = await fetch(`${API_BASE}/confirm-match`, {
            method: "POST",
            headers: sessionHeaders({ "Content-Type": "application/json" }),
            body: JSON.stringify({ match_id: matchId, action: approved ? "CONFIRM" : "REJECT" })
        });
        await parseApiResponse(response);
        await reconcileCurrentSource();
        setActiveTab("tab-review");
        showToast(approved ? "Đã ghi nhận giao dịch vào doanh thu." : "Đã loại giao dịch khỏi doanh thu.", "success");
    } catch (error) {
        showToast(error.message, "error");
    } finally {
        setBusy(false);
    }
}

function renderExportPreview() {
    const container = document.getElementById("export-preview-stats");
    if (!APP_STATE.result) {
        container.innerHTML = '<div class="empty-state">Chạy đối soát để xem báo cáo.</div>';
        return;
    }

    const { report, summary } = APP_STATE.result;
    container.innerHTML = `
        <div class="report-panel">
            <div class="report-kpis">
                <div class="report-kpi success"><span>Doanh thu đã xác nhận</span><strong>${formatMoney(report.matched_amount)}</strong><small>${summary.matched_count} đơn hoàn tất</small></div>
                <div class="report-kpi warning"><span>Đang chờ xác nhận</span><strong>${formatMoney(report.pending_amount)}</strong><small>${summary.needs_review_count} đơn cần duyệt</small></div>
                <div class="report-kpi danger"><span>Đơn chưa thu tiền</span><strong>${formatMoney(report.unpaid_amount)}</strong><small>${summary.unmatched_orders_count} đơn cần theo dõi</small></div>
                <div class="report-kpi neutral"><span>Tiền chưa rõ nguồn</span><strong>${formatMoney(report.unlinked_amount)}</strong><small>${summary.unmatched_transfers_count} giao dịch</small></div>
            </div>
            <div class="action-list">
                <h5>Việc cần xử lý tiếp theo</h5>
                ${report.action_items.length
                    ? `<ol>${report.action_items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ol>`
                    : '<div class="all-done">✓ Không còn việc tồn đọng. Báo cáo đã sẵn sàng.</div>'}
            </div>
        </div>
    `;
}

function exportReportCSV() {
    if (!APP_STATE.result) {
        showToast("Chưa có dữ liệu đối soát để xuất.", "warning");
        return;
    }

    const rows = [["Loại bản ghi", "Mã đơn", "Khách hàng", "Mã giao dịch", "Tiền đơn", "Tiền ngân hàng", "Độ tin cậy", "Trạng thái", "Ghi chú"]];
    APP_STATE.result.matched_results.forEach((item) => rows.push([
        "Đối soát", item.order_id, item.customer_name, item.tx_id, item.order_amount,
        item.transfer_amount, `${Math.round(item.confidence * 100)}%`, getStatusLabel(item.status), item.reason
    ]));
    APP_STATE.result.unmatched_orders.forEach((item) => rows.push([
        "Đơn chưa thanh toán", item.order_id, item.customer_name, "", item.amount, "", "", "Chưa thu tiền", item.reason
    ]));
    APP_STATE.result.unmatched_transfers.forEach((item) => rows.push([
        "Tiền chưa gán đơn", "", "", item.tx_id, "", item.amount, "", "Chưa xác định", item.description
    ]));

    const csv = `\uFEFF${rows.map((row) => row.map(csvCell).join(",")).join("\r\n")}`;
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `Bao_Cao_Doi_Soat_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast("Đã tạo báo cáo CSV đầy đủ.", "success");
}

function submitLeadForm() {
    const name = document.getElementById("lead-name").value.trim();
    const phone = document.getElementById("lead-phone").value.trim();
    if (!name || !phone) {
        showToast("Vui lòng nhập họ tên và số điện thoại/Zalo.", "warning");
        return;
    }
    document.getElementById("lead-name").value = "";
    document.getElementById("lead-phone").value = "";
    showToast(`Cảm ơn ${name}. Đây là form minh họa trong bản MVP; chưa gửi dữ liệu ra ngoài.`, "success", 7000);
}

function setBusy(busy, message = "") {
    APP_STATE.isBusy = busy;
    const runButton = document.getElementById("btn-run-matching");
    const demoButton = document.getElementById("btn-load-demo");
    const demo200Button = document.getElementById("btn-load-demo-200");
    const demoUploadButton = document.getElementById("btn-upload-tab-demo");

    const allButtons = [runButton, demoButton, demo200Button, demoUploadButton].filter(Boolean);

    allButtons.forEach((btn) => {
        btn.disabled = busy;
        btn.classList.toggle("is-loading", busy);
        if (!btn.dataset.defaultText) btn.dataset.defaultText = btn.innerHTML;
    });

    if (busy) {
        if (message.includes("200")) {
            if (demo200Button) demo200Button.innerHTML = `<span class="spinner"></span>${escapeHtml(message)}`;
            if (demoUploadButton) demoUploadButton.innerHTML = `<span class="spinner"></span>${escapeHtml(message)}`;
            if (runButton) runButton.innerHTML = `<span class="spinner"></span>Đang xử lý...`;
        } else if (runButton) {
            runButton.innerHTML = `<span class="spinner"></span>${escapeHtml(message || "Đang xử lý...")}`;
        }
    } else {
        allButtons.forEach((btn) => {
            if (btn.dataset.defaultText) btn.innerHTML = btn.dataset.defaultText;
        });
    }
}

function showToast(message, type = "info", duration = 4000) {
    const region = document.getElementById("toast-region");
    if (!region) return;
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span>${type === "success" ? "✓" : type === "error" ? "!" : "i"}</span><p>${escapeHtml(message)}</p>`;
    region.appendChild(toast);
    requestAnimationFrame(() => toast.classList.add("visible"));
    setTimeout(() => {
        toast.classList.remove("visible");
        setTimeout(() => toast.remove(), 250);
    }, duration);
}

function getXmlInfo(item) {
    const invoice = APP_STATE.result?.xml_invoice;
    if (!invoice || !invoice.raw_xml_valid) return "Chưa có XML";
    if (Math.abs((invoice.total_amount || 0) - item.order_amount) < 1) {
        return `HĐ ${invoice.invoice_id} · ${formatMoney(invoice.total_amount)}`;
    }
    return "Không trùng giá trị";
}

function demoXmlContent() {
    return `<?xml version="1.0" encoding="UTF-8"?>
<HDon><DLHDon><TTin><KHHDon>1K26TAA</KHHDon><SHDon>0001001</SHDon></TTin>
<NDHDon><NMua><TenNM>Nguyễn Văn An</TenNM></NMua><TToan><TgTTTBSo>450000</TgTTTBSo></TToan></NDHDon></DLHDon></HDon>`;
}

function formatMoney(amount) {
    return new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND", maximumFractionDigits: 0 }).format(Number(amount) || 0);
}

function formatFileSize(bytes) {
    return bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function getStatusLabel(status) {
    return {
        AUTO_MATCHED: "Khớp tự động",
        NEEDS_CONFIRMATION: "Cần duyệt",
        CONFIRMED_BY_USER: "Đã xác nhận",
        REJECTED_BY_USER: "Đã từ chối"
    }[status] || status;
}

function csvCell(value) {
    return `"${String(value ?? "").replaceAll('"', '""')}"`;
}

function escapeHtml(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function escapeJs(value) {
    return String(value ?? "").replaceAll("\\", "\\\\").replaceAll("'", "\\'");
}

function getOrCreateSessionId() {
    try {
        let sessionId = sessionStorage.getItem(SESSION_STORAGE_KEY);
        if (!sessionId) {
            sessionId = globalThis.crypto?.randomUUID?.() || `trial-${Date.now()}-${Math.random().toString(16).slice(2)}`;
            sessionStorage.setItem(SESSION_STORAGE_KEY, sessionId);
        }
        return sessionId;
    } catch {
        return `trial-${Date.now()}-${Math.random().toString(16).slice(2)}`;
    }
}

function sessionHeaders(extra = {}) {
    return { "X-Session-ID": SESSION_ID, ...extra };
}
