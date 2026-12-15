/* Library Pro - Administrative Audit Centre */
 
document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    if (!requireAdministratorAuditAccess()) return;
 
    document.getElementById("applyAuditFilters")
        .addEventListener("click", loadAuditLogs);
    document.getElementById("clearAuditFilters")
        .addEventListener("click", clearAuditFilters);
 
    loadAuditLogs();
});
 
function requireAdministratorAuditAccess() {
    const role = String(getCurrentAuthRole() || "").toUpperCase();
    const allowed = role === "ADMIN" || role === "ADMINISTRATOR";
 
    if (!allowed) {
        alert("Audit Centre is available to administrators only.");
        window.location.href = "dashboard.html";
        return false;
    }
 
    document.getElementById("auditRoleLabel").textContent = "Administrator";
    return true;
}
 
async function loadAuditLogs() {
    const params = new URLSearchParams();
    addParam(params, "actor", "actorFilter");
    addParam(params, "actor_role", "roleFilter");
    addParam(params, "action", "actionFilter");
    addParam(params, "date_from", "dateFromFilter");
    addParam(params, "date_to", "dateToFilter");
    params.set("limit", "500");
 
    clearAuditMessage();
 
    try {
        const logs = await apiGet(`/audit/?${params.toString()}`);
        renderAuditLogs(logs);
    } catch (error) {
        renderAuditLogs([]);
        showAuditError(error.message);
    }
}
 
function renderAuditLogs(logs) {
    const tbody = document.querySelector("#auditTable tbody");
    tbody.innerHTML = "";
 
    if (!Array.isArray(logs) || logs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="empty-cell">No audit records found.</td></tr>';
        return;
    }
 
    logs.forEach(function (log) {
        const row = document.createElement("tr");
        row.innerHTML = `
            <td>${escapeHtml(formatDateTime(log.created_at))}</td>
            <td>${escapeHtml(log.actor)}</td>
            <td>${escapeHtml(formatRole(log.actor_role))}</td>
            <td>${escapeHtml(formatAction(log.action))}</td>
        `;
        tbody.appendChild(row);
    });
}
 
function clearAuditFilters() {
    ["actorFilter", "roleFilter", "actionFilter", "dateFromFilter", "dateToFilter"]
        .forEach(function (id) {
            document.getElementById(id).value = "";
        });
    loadAuditLogs();
}
 
function addParam(params, name, elementId) {
    const value = document.getElementById(elementId).value.trim();
    if (value) params.set(name, value);
}
 
function formatRole(value) {
    const role = String(value || "").toUpperCase();
    if (role === "ADMIN" || role === "ADMINISTRATOR") return "Administrator";
    if (role === "SYSTEM") return "System";
    if (role === "LIBRARIAN") return "Librarian";
    if (role === "MEMBER") return "Member";
    if (role === "PUBLIC") return "Public";
    return value || "-";
}
 
function formatAction(value) {
    return String(value || "-")
        .replaceAll("_", " ")
        .toLowerCase()
        .replace(/\b\w/g, function (letter) { return letter.toUpperCase(); });
}
 
function showAuditError(message) {
    const box = document.getElementById("auditMessage");
    box.textContent = message || "Audit data could not be loaded.";
    box.className = "page-message error";
}
 
function clearAuditMessage() {
    const box = document.getElementById("auditMessage");
    box.textContent = "";
    box.className = "page-message";
}
 
function formatDateTime(value) {
    if (!value) return "-";
    const dateValue = new Date(value);
    return Number.isNaN(dateValue.getTime())
        ? String(value)
        : dateValue.toLocaleString();
}
 
function escapeHtml(value) {
    if (value === null || value === undefined || value === "") return "-";
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}
