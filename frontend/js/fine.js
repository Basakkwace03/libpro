/* Library Pro - Fine Management */
 
let finesList = [];
let selectedFineId = null;
 
const FINE_MENU_ACCESS = {
    MEMBER: ["booksMenu", "borrowMenu", "returnMenu", "reservationMenu", "finesMenu", "notificationsMenu"],
    LIBRARIAN: ["booksMenu", "borrowMenu", "returnMenu", "reservationMenu", "finesMenu", "notificationsMenu", "reportsMenu", "usersMenu", "trashMenu"],
    ADMIN: ["notificationsMenu", "reportsMenu", "usersMenu", "auditMenu", "trashMenu", "settingsMenu", "finesMenu"],
    ADMINISTRATOR: ["notificationsMenu", "reportsMenu", "usersMenu", "auditMenu", "trashMenu", "settingsMenu", "finesMenu"],
};
 
document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    configureFinePageByRole();
    loadFines();
});
 
function getFinePageRole() { return String(getCurrentAuthRole() || "").toUpperCase(); }
 
function configureFinePageByRole() {
    const role = getFinePageRole();
    Object.values(FINE_MENU_ACCESS).flat().forEach(hideMenu);
    (FINE_MENU_ACCESS[role] || []).forEach(showMenu);
 
    const label = role === "MEMBER" ? "Member" : role === "LIBRARIAN" ? "Librarian" : "Administrator";
    document.getElementById("fineRoleLabel").textContent = label;
}
 
async function loadFines() {
    const role = getFinePageRole();
    clearFinePageMessage();
    setFinePageBusy(true);
 
    try {
        if (role === "MEMBER") {
            finesList = await apiGet("/fines/my");
        } else if (["LIBRARIAN", "ADMIN", "ADMINISTRATOR"].includes(role)) {
            finesList = await apiGet("/fines/");
        } else {
            throw new Error("Fine Management is not available for this account.");
        }
 
        if (!Array.isArray(finesList)) throw new Error("The fine response is invalid.");
        populateFineTable(finesList);
        updateFineSummary(finesList);
    } catch (error) {
        finesList = [];
        populateFineTable([]);
        updateFineSummary([]);
        setFinePageMessage(error.message || "Fines could not be loaded.", "error");
    } finally {
        setFinePageBusy(false);
    }
}
 
function populateFineTable(fines) {
    const tbody = document.querySelector("#fineTable tbody");
    tbody.innerHTML = "";
 
    if (!Array.isArray(fines) || fines.length === 0) {
        tbody.innerHTML = '<tr><td colspan="11" class="empty-table-cell">No fines found.</td></tr>';
        return;
    }
 
    fines.forEach(function (fine) {
        const row = document.createElement("tr");
        const remarks = fine.withdrawal_reason || fine.remarks || "-";
        const finalDate = fine.paid_date || fine.withdrawn_date;
 
        row.innerHTML = `
            <td>${safeText(fine.fine_id)}</td>
            <td>${safeText(fine.user_id)}</td>
            <td>${safeText(fine.borrow_id)}</td>
            <td>${formatCurrency(fine.amount)}</td>
            <td>${formatCurrency(fine.daily_rate)}</td>
            <td>${safeText(fine.overdue_days)}</td>
            <td>${safeText(formatDate(fine.issued_date))}</td>
            <td>${safeText(formatDate(finalDate))}</td>
            <td>${safeText(fine.status)}</td>
            <td class="remarks-cell" title="${safeAttribute(remarks)}">${safeText(remarks)}</td>
            <td class="fine-actions"></td>
        `;
 
        addFineActions(
            row.querySelector(".fine-actions"),
            Number(fine.fine_id),
            String(fine.status || "")
        );
        tbody.appendChild(row);
    });
}
 
function addFineActions(actionsCell, fineId, status) {
    const role = getFinePageRole();
    const isUnpaid = status.toLowerCase() === "unpaid";
 
    if (isUnpaid && role === "LIBRARIAN") {
        actionsCell.appendChild(makeActionButton("Process", function () {
            openFineModal(fineId, true, true, true);
        }));
    } else if (isUnpaid && ["ADMIN", "ADMINISTRATOR"].includes(role)) {
        actionsCell.appendChild(makeActionButton("Waive/Withdraw", function () {
            openFineModal(fineId, false, true, true);
        }));
    }
 
    if (["LIBRARIAN", "ADMIN", "ADMINISTRATOR"].includes(role)) {
        actionsCell.appendChild(makeActionButton("History", function () {
            openFineHistory(fineId);
        }));
    }
 
    if (actionsCell.children.length === 0) actionsCell.textContent = "-";
}
 
function makeActionButton(label, callback) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", callback);
    return button;
}
 
function updateFineSummary(fines) {
    const counts = { unpaid:0, paid:0, waived:0, withdrawn:0 };
    let outstanding = 0;
 
    fines.forEach(function (fine) {
        const status = String(fine.status || "").toLowerCase();
        if (Object.prototype.hasOwnProperty.call(counts, status)) counts[status] += 1;
        if (status === "unpaid") outstanding += Number(fine.amount || 0);
    });
 
    setText("totalFinesValue", fines.length);
    setText("unpaidFinesValue", counts.unpaid);
    setText("paidFinesValue", counts.paid);
    setText("waivedFinesValue", counts.waived);
    setText("withdrawnFinesValue", counts.withdrawn);
    setText("outstandingAmountValue", formatCurrency(outstanding));
}
 
function searchFines() {
    const keyword = String(document.getElementById("searchKeyword").value || "").trim().toLowerCase();
    const filtered = keyword
        ? finesList.filter(function (fine) {
            return Object.values(fine).some(function (value) {
                return String(value ?? "").toLowerCase().includes(keyword);
            });
        })
        : finesList;
    populateFineTable(filtered);
}
 
function clearFineSearch() {
    document.getElementById("searchKeyword").value = "";
    populateFineTable(finesList);
}
 
function openFineModal(fineId, allowPayment, allowWaiver, allowWithdrawal) {
    selectedFineId = Number(fineId);
    document.getElementById("remarks").value = "";
    document.getElementById("payFineButton").style.display = allowPayment ? "inline-block" : "none";
    document.getElementById("waiveFineButton").style.display = allowWaiver ? "inline-block" : "none";
    document.getElementById("withdrawFineButton").style.display = allowWithdrawal ? "inline-block" : "none";
    document.getElementById("fineModal").style.display = "block";
}
 
function closeFineModal() {
    selectedFineId = null;
    document.getElementById("fineModal").style.display = "none";
}
 
async function processFineAction(endpoint, successMessage) {
    if (!selectedFineId) return;
    const remarks = getFineRemarks();
    if (!remarks) {
        setFinePageMessage("A meaningful remark or reason is required.", "error");
        return;
    }
 
    try {
        setModalButtonsDisabled(true);
        await apiPut(`/fines/${selectedFineId}/${endpoint}`, { remarks: remarks });
        closeFineModal();
        await loadFines();
        setFinePageMessage(successMessage, "success");
    } catch (error) {
        setFinePageMessage(error.message || "The fine action failed.", "error");
    } finally {
        setModalButtonsDisabled(false);
    }
}
 
function payFine() {
    if (getFinePageRole() !== "LIBRARIAN") {
        setFinePageMessage("Only librarians can record fine payments.", "error");
        return;
    }
    processFineAction("pay", "Fine payment recorded successfully.");
}
 
function waiveFine() { processFineAction("waive", "Fine waived successfully."); }
function withdrawFine() { processFineAction("withdraw", "Fine withdrawn successfully."); }
 
async function openFineHistory(fineId) {
    const modal = document.getElementById("historyModal");
    const list = document.getElementById("fineHistoryList");
    modal.style.display = "block";
    list.textContent = "Loading...";
 
    try {
        const history = await apiGet(`/fines/${fineId}/history`);
        if (!Array.isArray(history) || history.length === 0) {
            list.textContent = "No fine actions have been recorded.";
            return;
        }
        list.innerHTML = history.map(function (item) {
            return `<div class="history-item"><strong>${safeText(formatAction(item.action))}</strong><br>${safeText(item.actor)} (${safeText(formatRole(item.actor_role))})<br>${safeText(formatDateTime(item.created_at))}<br>Reason: ${safeText(item.reason)}</div>`;
        }).join("");
    } catch (error) {
        list.textContent = error.message || "History could not be loaded.";
    }
}
 
function closeHistoryModal() { document.getElementById("historyModal").style.display = "none"; }
function getFineRemarks() { const value = document.getElementById("remarks").value.trim(); return value.length >= 3 ? value : null; }
function setFinePageBusy(value) { const button = document.getElementById("refreshFinesButton"); button.disabled = value; button.textContent = value ? "Loading..." : "Refresh"; }
function setModalButtonsDisabled(value) { ["payFineButton", "waiveFineButton", "withdrawFineButton"].forEach(function (id) { document.getElementById(id).disabled = value; }); }
function setFinePageMessage(message, type) { const box = document.getElementById("finePageMessage"); box.textContent = message; box.className = `fine-page-message ${type}`; }
function clearFinePageMessage() { const box = document.getElementById("finePageMessage"); box.textContent = ""; box.className = "fine-page-message"; }
function setText(id, value) { const element = document.getElementById(id); if (element) element.textContent = value; }
function showMenu(id) { const element = document.getElementById(id); if (element) element.style.display = "block"; }
function hideMenu(id) { const element = document.getElementById(id); if (element) element.style.display = "none"; }
function formatCurrency(value) { const amount = Number(value || 0); return `₦${Number.isFinite(amount) ? amount.toFixed(2) : "0.00"}`; }
function formatDate(value) { if (!value) return "-"; const dateValue = new Date(`${value}T00:00:00`); return Number.isNaN(dateValue.getTime()) ? String(value) : dateValue.toLocaleDateString(); }
function formatDateTime(value) { if (!value) return "-"; const dateValue = new Date(value); return Number.isNaN(dateValue.getTime()) ? String(value) : dateValue.toLocaleString(); }
function formatAction(value) { return String(value || "-").replaceAll("_", " ").toLowerCase().replace(/\b\w/g, function (letter) { return letter.toUpperCase(); }); }
function formatRole(value) { const role = String(value || "").toUpperCase(); return role === "ADMIN" || role === "ADMINISTRATOR" ? "Administrator" : formatAction(role); }
function safeText(value) { if (value === null || value === undefined || value === "") return "-"; return String(value).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#039;"); }
function safeAttribute(value) { return safeText(value).replaceAll("`", "&#096;"); }
 
window.addEventListener("click", function (event) {
    if (event.target === document.getElementById("fineModal")) closeFineModal();
    if (event.target === document.getElementById("historyModal")) closeHistoryModal();
});
