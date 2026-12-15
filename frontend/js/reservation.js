/* ==========================================================
   Library Pro Management System
   Reservation Queue Module
========================================================== */
 
let reservationsList = [];
 
 
document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    configureReservationPageByRole();
    loadReservations();
});
 
 
function getReservationPageRole() {
    return String(getCurrentAuthRole() || "").toUpperCase();
}
 
 
function configureReservationPageByRole() {
    const role = getReservationPageRole();
    const reserveButton = document.getElementById("reserveBtn");
    const usersMenu = document.getElementById("usersMenu");
 
    if (reserveButton) {
        reserveButton.style.display = role === "MEMBER"
            ? "inline-block"
            : "none";
    }
 
    if (usersMenu) {
        usersMenu.style.display = (
            role === "ADMIN" || role === "ADMINISTRATOR"
        ) ? "block" : "none";
    }
}
 
 
async function loadReservations() {
    const role = getReservationPageRole();
    setReservationPageBusy(true);
 
    try {
        if (role === "MEMBER") {
            reservationsList = await apiGet("/reservations/my");
        }
        else if (role === "LIBRARIAN") {
            reservationsList = await apiGet("/reservations/");
        }
        else {
            throw new Error(
                "Reservations are available only to members and librarians."
            );
        }
 
        if (!Array.isArray(reservationsList)) {
            throw new Error("The reservation response is invalid.");
        }
 
        populateReservationTable(reservationsList);
    }
    catch (error) {
        reservationsList = [];
        populateReservationTable([]);
        alert(error.message || "Reservations could not be loaded.");
    }
    finally {
        setReservationPageBusy(false);
    }
}
 
 
function populateReservationTable(reservations) {
    const tbody = document.querySelector("#reservationTable tbody");
    const role = getReservationPageRole();
 
    if (!tbody) {
        return;
    }
 
    tbody.innerHTML = "";
 
    if (!Array.isArray(reservations) || reservations.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="11" style="text-align:center;padding:20px;">
                    No reservations found.
                </td>
            </tr>
        `;
        return;
    }
 
    reservations.forEach(function (reservation) {
        const row = document.createElement("tr");
        const status = String(reservation.status || "");
        const normalizedStatus = status.toLowerCase();
        const actionsCell = document.createElement("td");
 
        row.innerHTML = `
            <td>${safeText(reservation.reservation_id)}</td>
            <td>${safeText(reservation.book_id)}</td>
            <td>${safeText(reservation.member_id)}</td>
            <td>${formatQueuePosition(reservation)}</td>
            <td>${safeText(status)}</td>
            <td>${safeText(formatDate(reservation.reservation_date))}</td>
            <td>${safeText(formatDate(reservation.ready_date))}</td>
            <td>${safeText(formatDate(reservation.expiry_date))}</td>
            <td>${safeText(formatDate(reservation.collected_date))}</td>
            <td>${safeText(reservation.remarks)}</td>
        `;
 
        if (
            role === "MEMBER"
            && (
                normalizedStatus === "pending"
                || normalizedStatus === "ready for pickup"
            )
        ) {
            const cancelButton = document.createElement("button");
            cancelButton.type = "button";
            cancelButton.textContent = "Cancel";
            cancelButton.addEventListener("click", function () {
                cancelReservation(reservation.reservation_id);
            });
            actionsCell.appendChild(cancelButton);
        }
        else if (
            role === "LIBRARIAN"
            && normalizedStatus === "ready for pickup"
        ) {
            const collectButton = document.createElement("button");
            collectButton.type = "button";
            collectButton.textContent = "Collect";
            collectButton.addEventListener("click", function () {
                openCollectReservationModal(reservation.reservation_id);
            });
            actionsCell.appendChild(collectButton);
        }
        else {
            actionsCell.textContent = "-";
        }
 
        row.appendChild(actionsCell);
        tbody.appendChild(row);
    });
}
 
 
function formatQueuePosition(reservation) {
    if (reservation.status === "Ready for Pickup") {
        return '<span class="queue-badge ready">Ready</span>';
    }
 
    if (
        reservation.queue_position === null
        || reservation.queue_position === undefined
    ) {
        return "-";
    }
 
    return `<span class="queue-badge">${safeText(
        reservation.queue_position
    )}</span>`;
}
 
 
function searchReservations() {
    const input = document.getElementById("searchKeyword");
    const keyword = String(input ? input.value : "")
        .trim()
        .toLowerCase();
 
    if (!keyword) {
        populateReservationTable(reservationsList);
        return;
    }
 
    const filtered = reservationsList.filter(function (reservation) {
        return Object.values(reservation).some(function (value) {
            return String(value ?? "").toLowerCase().includes(keyword);
        });
    });
 
    populateReservationTable(filtered);
}
 
 
function clearReservationSearch() {
    const input = document.getElementById("searchKeyword");
 
    if (input) {
        input.value = "";
    }
 
    populateReservationTable(reservationsList);
}
 
 
function showReservationModal() {
    if (getReservationPageRole() !== "MEMBER") {
        alert("Only members can create reservations.");
        return;
    }
 
    document.getElementById("book_id").value = "";
    document.getElementById("reservationModal").style.display = "block";
}
 
 
function closeReservationModal() {
    document.getElementById("reservationModal").style.display = "none";
}
 
 
async function submitReservation() {
    const bookId = Number(document.getElementById("book_id").value);
 
    if (!Number.isInteger(bookId) || bookId <= 0) {
        alert("Please enter a valid Book ID.");
        return;
    }
 
    try {
        const reservation = await apiPost(
            "/reservations/",
            { book_id: bookId }
        );
 
        alert(
            `Reservation submitted successfully. Queue position: ${
                reservation.queue_position ?? "Pending"
            }.`
        );
 
        closeReservationModal();
        await loadReservations();
    }
    catch (error) {
        alert(error.message);
    }
}
 
 
async function cancelReservation(reservationId) {
    if (!confirm("Cancel this reservation?")) {
        return;
    }
 
    try {
        await apiDelete(`/reservations/${reservationId}`);
        alert("Reservation cancelled successfully.");
        await loadReservations();
    }
    catch (error) {
        alert(error.message);
    }
}
 
 
function openCollectReservationModal(reservationId) {
    document.getElementById("reservation_id").value = reservationId;
    document.getElementById("remarks").value = "";
    document.getElementById("collectReservationModal").style.display = "block";
}
 
 
function closeCollectReservationModal() {
    document.getElementById("collectReservationModal").style.display = "none";
}
 
 
async function collectBook() {
    const reservationId = Number(
        document.getElementById("reservation_id").value
    );
    const remarks = document.getElementById("remarks").value.trim();
 
    if (!reservationId) {
        alert("Invalid reservation.");
        return;
    }
 
    try {
        await apiPut(
            `/reservations/${reservationId}/collect`,
            { remarks: remarks || null }
        );
 
        alert("Reserved book collected successfully.");
        closeCollectReservationModal();
        await loadReservations();
    }
    catch (error) {
        alert(error.message);
    }
}
 
 
function setReservationPageBusy(isBusy) {
    const button = document.getElementById("refreshReservationsButton");
 
    if (!button) {
        return;
    }
 
    button.disabled = isBusy;
    button.textContent = isBusy ? "Loading..." : "Refresh";
}
 
 
function formatDate(value) {
    if (!value) {
        return "-";
    }
 
    const dateValue = new Date(`${value}T00:00:00`);
 
    if (Number.isNaN(dateValue.getTime())) {
        return String(value);
    }
 
    return dateValue.toLocaleDateString();
}
 
 
function safeText(value) {
    if (value === null || value === undefined || value === "") {
        return "-";
    }
 
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}
 
 
window.addEventListener("click", function (event) {
    const reservationModal = document.getElementById("reservationModal");
    const collectModal = document.getElementById("collectReservationModal");
 
    if (event.target === reservationModal) {
        closeReservationModal();
    }
 
    if (event.target === collectModal) {
        closeCollectReservationModal();
    }
});
