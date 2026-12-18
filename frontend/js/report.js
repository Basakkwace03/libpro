/* Library Pro - Custom Reports */
 
let reportOptions = [];
let currentReport = null;
 
const REPORT_MENU_ACCESS = {
    LIBRARIAN: ["booksMenu", "borrowMenu", "returnMenu", "reservationMenu", "finesMenu", "notificationsMenu", "reportsMenu", "usersMenu", "trashMenu"],
    ADMIN: ["notificationsMenu", "reportsMenu", "usersMenu", "auditMenu", "trashMenu", "settingsMenu"],
    ADMINISTRATOR: ["notificationsMenu", "reportsMenu", "usersMenu", "auditMenu", "trashMenu", "settingsMenu"],
};
 
document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    if (!configureReportAccess()) return;
 
    document.getElementById("reportType").addEventListener("change", configureReportFields);
    document.getElementById("reportForm").addEventListener("submit", previewReport);
 
    initializeReports();
});
 
function configureReportAccess() {
    const role = getReportRole();
    if (!["LIBRARIAN", "ADMIN", "ADMINISTRATOR"].includes(role)) {
        alert("You are not authorized to access Reports.");
        window.location.href = "dashboard.html";
        return false;
    }
 
    document.getElementById("reportRoleLabel").textContent =
        role === "LIBRARIAN" ? "Librarian" : "Administrator";
 
    Object.values(REPORT_MENU_ACCESS).flat().forEach(hideMenu);
    (REPORT_MENU_ACCESS[role] || []).forEach(showMenu);
    return true;
}
 
async function initializeReports() {
    try {
        const [options, summary] = await Promise.all([
            apiGet("/reports/options"),
            apiGet("/reports/dashboard"),
        ]);
 
        reportOptions = options.report_types || [];
        populateReportTypes();
        configureReportFields();
        renderSummary(summary);
    } catch (error) {
        showReportMessage(error.message, "error");
    }
}
 
function populateReportTypes() {
    const select = document.getElementById("reportType");
    select.innerHTML = "";
 
    reportOptions.forEach(function (option) {
        const element = document.createElement("option");
        element.value = option.value;
        element.textContent = option.label;
        select.appendChild(element);
    });
}
 
function selectedReportOption() {
    const value = document.getElementById("reportType").value;
    return reportOptions.find(function (option) { return option.value === value; });
}
 
function configureReportFields() {
    const option = selectedReportOption();
    if (!option) return;
 
    populateColumnSelect("sortBy", option.columns, option.default_sort, false);
    populateColumnSelect("groupBy", option.columns, "", true);
    populateColumnCheckboxes(option);
    currentReport = null;
}
 
function populateColumnSelect(id, columns, selectedValue, allowEmpty) {
    const select = document.getElementById(id);
    select.innerHTML = "";
 
    if (allowEmpty) {
        const empty = document.createElement("option");
        empty.value = "";
        empty.textContent = "No grouping";
        select.appendChild(empty);
    }
 
    columns.forEach(function (column) {
        const element = document.createElement("option");
        element.value = column.key;
        element.textContent = column.label;
        element.selected = column.key === selectedValue;
        select.appendChild(element);
    });
}
 
function populateColumnCheckboxes(option) {
    const container = document.getElementById("columnSelector");
    container.innerHTML = "";
 
    option.columns.forEach(function (column) {
        const label = document.createElement("label");
        label.className = "column-option";
 
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.value = column.key;
        checkbox.checked = option.default_columns.includes(column.key);
 
        label.appendChild(checkbox);
        label.appendChild(document.createTextNode(column.label));
        container.appendChild(label);
    });
}
 
function buildReportPayload() {
    const selectedColumns = Array.from(
        document.querySelectorAll("#columnSelector input:checked")
    ).map(function (input) { return input.value; });
 
    if (selectedColumns.length === 0) {
        throw new Error("Select at least one visible column.");
    }
 
    return {
        report_type: document.getElementById("reportType").value,
        date_from: valueOrNull("dateFrom"),
        date_to: valueOrNull("dateTo"),
        status: valueOrNull("statusFilter"),
        member_id: numberOrNull("memberFilter"),
        book_id: numberOrNull("bookFilter"),
        category: valueOrNull("categoryFilter"),
        user_role: valueOrNull("roleFilter"),
        search: valueOrNull("searchFilter"),
        sort_by: valueOrNull("sortBy"),
        sort_direction: document.getElementById("sortDirection").value,
        group_by: valueOrNull("groupBy"),
        columns: selectedColumns,
    };
}
 
async function previewReport(event) {
    event.preventDefault();
    clearReportMessage();
 
    try {
        const payload = buildReportPayload();
        currentReport = await apiPost("/reports/preview", payload);
        renderReport(currentReport);
    } catch (error) {
        showReportMessage(error.message, "error");
    }
}
 
function renderReport(report) {
    document.getElementById("reportTitle").textContent = report.title;
    document.getElementById("reportMeta").textContent =
        `${report.total_records} record(s) | Generated by ${report.generated_by} ` +
        `(${formatRole(report.generated_by_role)}) | ${formatDateTime(report.generated_at)} | ` +
        `Filters: ${formatFilters(report.applied_filters)}`;
 
    const thead = document.querySelector("#reportOutputTable thead");
    const tbody = document.querySelector("#reportOutputTable tbody");
    thead.innerHTML = "";
    tbody.innerHTML = "";
 
    const headerRow = document.createElement("tr");
    report.columns.forEach(function (column) {
        const th = document.createElement("th");
        th.textContent = report.column_labels[column] || formatColumnName(column);
        headerRow.appendChild(th);
    });
    thead.appendChild(headerRow);
 
    if (report.total_records === 0) {
        tbody.innerHTML = `<tr><td colspan="${report.columns.length}" style="text-align:center;padding:22px;">No records matched the selected settings.</td></tr>`;
        return;
    }
 
    if (report.group_by && report.groups.length) {
        report.groups.forEach(function (group) {
            const groupRow = document.createElement("tr");
            groupRow.className = "group-row";
 
            const groupCell = document.createElement("td");
            groupCell.colSpan = report.columns.length;
            groupCell.textContent = `${safeText(report.column_labels[report.group_by])}: ${safeText(group.value)} (${group.count})`;
            groupRow.appendChild(groupCell);
            tbody.appendChild(groupRow);
 
            group.records.forEach(function (record) { appendReportRow(tbody, record, report.columns); });
        });
    } else {
        report.records.forEach(function (record) { appendReportRow(tbody, record, report.columns); });
    }
}
 
function appendReportRow(tbody, record, columns) {
    const row = document.createElement("tr");
    columns.forEach(function (column) {
        const cell = document.createElement("td");
        cell.textContent = safeText(record[column]);
        row.appendChild(cell);
    });
    tbody.appendChild(row);
}
 
async function downloadReport(format) {
    clearReportMessage();
 
    try {
        const payload = buildReportPayload();
        const response = await fetch(`${API_BASE_URL}/reports/export/${format}`, {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify(payload),
        });
 
        if (response.status === 401) {
            removeToken();
            window.location.href = "login.html";
            return;
        }
 
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Report download failed.");
        }
 
        const blob = await response.blob();
        const disposition = response.headers.get("Content-Disposition") || "";
        const match = disposition.match(/filename="?([^";]+)"?/i);
        const filename = match ? match[1] : `library_pro_report.${format}`;
 
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
        URL.revokeObjectURL(url);
 
        showReportMessage(`${format.toUpperCase()} report downloaded successfully.`, "success");
    } catch (error) {
        showReportMessage(error.message, "error");
    }
}
 
function resetReportForm() {
    document.getElementById("reportForm").reset();
    configureReportFields();
    document.getElementById("reportTitle").textContent = "Report Preview";
    document.getElementById("reportMeta").textContent = "Configure a report and select Preview.";
    document.querySelector("#reportOutputTable thead").innerHTML = "";
    document.querySelector("#reportOutputTable tbody").innerHTML = '<tr><td style="text-align:center;padding:22px;">No report loaded.</td></tr>';
    clearReportMessage();
}
 
function renderSummary(summary) {
    setText("totalBooks", summary.total_books || 0);
    setText("borrowedBooks", summary.borrowed_books || 0);
    setText("outstandingFines", formatCurrency(summary.outstanding_fines || 0));
    setText("totalReservations", summary.total_reservations || 0);
}
 
function getReportRole() { return String(getCurrentAuthRole() || "").toUpperCase(); }
function valueOrNull(id) { const value = document.getElementById(id).value.trim(); return value || null; }
function numberOrNull(id) { const value = valueOrNull(id); return value ? Number(value) : null; }
function setText(id, value) { const element = document.getElementById(id); if (element) element.textContent = value; }
function showMenu(id) { const element = document.getElementById(id); if (element) element.style.display = "block"; }
function hideMenu(id) { const element = document.getElementById(id); if (element) element.style.display = "none"; }
function formatCurrency(value) { const amount = Number(value || 0); return `₦${Number.isFinite(amount) ? amount.toFixed(2) : "0.00"}`; }
function formatDateTime(value) { const dateValue = new Date(value); return Number.isNaN(dateValue.getTime()) ? String(value || "-") : dateValue.toLocaleString(); }
function formatColumnName(value) { return String(value || "").replaceAll("_", " ").replace(/\b\w/g, function (letter) { return letter.toUpperCase(); }); }
function formatRole(value) { const role = String(value || "").toUpperCase(); return role === "ADMIN" || role === "ADMINISTRATOR" ? "Administrator" : formatColumnName(role); }
function formatFilters(filters) { const entries = Object.entries(filters || {}); return entries.length ? entries.map(function ([key, value]) { return `${formatColumnName(key)}=${value}`; }).join(", ") : "None"; }
function safeText(value) { return value === null || value === undefined || value === "" ? "-" : String(value); }
function showReportMessage(message, type) { const box = document.getElementById("reportMessage"); box.textContent = message; box.className = `report-message ${type}`; }
function clearReportMessage() { const box = document.getElementById("reportMessage"); box.textContent = ""; box.className = "report-message"; }
