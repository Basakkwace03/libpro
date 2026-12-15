/* Library Pro - Trash/Bin */
 
let trashRole = "";
 
document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    if (!configureTrashAccess()) return;
    document.getElementById("applyTrashFilters").addEventListener("click", loadTrashRecords);
    document.getElementById("clearTrashFilters").addEventListener("click", clearTrashFilters);
    loadTrashRecords();
});
 
function configureTrashAccess() {
    trashRole = String(getCurrentAuthRole() || "").toUpperCase();
    const allowed = ["ADMIN", "ADMINISTRATOR", "LIBRARIAN"].includes(trashRole);
    if (!allowed) {
        alert("Trash/Bin is available to administrators and librarians only.");
        window.location.href = "dashboard.html";
        return false;
    }
    document.getElementById("trashRoleLabel").textContent = trashRole === "LIBRARIAN" ? "Librarian" : "Administrator";
    document.getElementById("settingsMenu").style.display = trashRole === "LIBRARIAN" ? "none" : "block";
    return true;
}
 
function isTrashAdministrator() {
    return trashRole === "ADMIN" || trashRole === "ADMINISTRATOR";
}
 
async function loadTrashRecords() {
    const params = new URLSearchParams();
    addParam(params, "status", "statusFilter");
    addParam(params, "record_type", "recordTypeFilter");
    addParam(params, "deleted_by", "deletedByFilter");
    addParam(params, "date_from", "dateFromFilter");
    addParam(params, "date_to", "dateToFilter");
 
    try {
        const records = await apiGet(`/trash/?${params.toString()}`);
        renderTrashRecords(records);
    } catch (error) {
        renderTrashRecords([]);
        showTrashMessage(error.message, "error");
    }
}
 
function renderTrashRecords(records) {
    const tbody = document.querySelector("#trashTable tbody");
    tbody.innerHTML = "";
 
    if (!Array.isArray(records) || records.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" class="empty-cell">No Trash records found.</td></tr>';
        return;
    }
 
    records.forEach(function (record) {
        const row = document.createElement("tr");
        row.innerHTML = `
            <td>${escapeHtml(record.trash_id)}</td>
            <td>${escapeHtml(`${record.record_type} #${record.record_id}`)}</td>
            <td>${escapeHtml(record.display_name)}</td>
            <td>${escapeHtml(record.status)}</td>
            <td>${escapeHtml(record.deleted_by)}</td>
            <td>${escapeHtml(record.deleted_by_role)}</td>
            <td>${escapeHtml(record.deletion_reason)}</td>
            <td>${escapeHtml(formatDateTime(record.deleted_at))}</td>
            <td class="snapshot-cell">${escapeHtml(prettyJson(record.snapshot))}</td>
            <td class="trash-actions"></td>
        `;
 
        const actions = row.querySelector(".trash-actions");
        if (record.status === "Deleted") {
            addButton(actions, "Restore", () => restoreTrashRecord(record));
            if (isTrashAdministrator()) addButton(actions, "Purge", () => purgeTrashRecord(record));
        } else {
            actions.textContent = "-";
        }
        tbody.appendChild(row);
    });
}
 
async function restoreTrashRecord(record) {
    const reason = prompt(`Reason for restoring ${record.display_name}:`);
    if (reason === null) return;
 
    try {
        await apiPut(`/trash/${record.trash_id}/restore`, { reason: reason.trim() || null });
        showTrashMessage("Record restored successfully.", "success");
        loadTrashRecords();
    } catch (error) {
        showTrashMessage(error.message, "error");
    }
}
 
async function purgeTrashRecord(record) {
    const reason = prompt(`Reason for permanently purging ${record.display_name}:`);
    if (reason === null) return;
    if (!confirm("Permanent purge cannot be undone. Continue?")) return;
 
    try {
        await apiDelete(`/trash/${record.trash_id}/purge?reason=${encodeURIComponent(reason.trim())}`);
        showTrashMessage("Record permanently purged.", "success");
        loadTrashRecords();
    } catch (error) {
        showTrashMessage(error.message, "error");
    }
}
 
function clearTrashFilters() {
    document.getElementById("statusFilter").value = "Deleted";
    document.getElementById("recordTypeFilter").value = "BOOK";
    document.getElementById("deletedByFilter").value = "";
    document.getElementById("dateFromFilter").value = "";
    document.getElementById("dateToFilter").value = "";
    loadTrashRecords();
}
 
function addButton(container, label, handler) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", handler);
    container.appendChild(button);
}
 
function addParam(params, name, elementId) {
    const value = document.getElementById(elementId).value.trim();
    if (value) params.set(name, value);
}
 
function prettyJson(value) { if (!value) return "-"; try { return JSON.stringify(JSON.parse(value), null, 2); } catch { return String(value); } }
function showTrashMessage(message, type) { const box = document.getElementById("trashMessage"); box.textContent = message; box.className = `page-message ${type}`; }
function formatDateTime(value) { if (!value) return "-"; const d = new Date(value); return Number.isNaN(d.getTime()) ? String(value) : d.toLocaleString(); }
function escapeHtml(value) { if (value === null || value === undefined || value === "") return "-"; return String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#039;"); }
