let borrowRequests = [];

// ==========================================================
// PAGE INITIALIZATION
// ==========================================================

document.addEventListener("DOMContentLoaded", function () {

    requireAuthentication();

    initializeBorrowRequestsPage();

});

function initializeBorrowRequestsPage() {

    const role = getCurrentUserRole();

    hideAllBorrowPanels();

    if (role === "MEMBER") {

        document.getElementById("memberBorrowPanel").style.display = "block";

        return;

    }

    if (role === "LIBRARIAN") {

        document.getElementById("librarianBorrowPanel").style.display = "block";

        loadBorrowRequests();

        return;

    }

    document.getElementById("noAccessPanel").style.display = "block";

}

function hideAllBorrowPanels() {

    document.getElementById("memberBorrowPanel").style.display = "none";

    document.getElementById("librarianBorrowPanel").style.display = "none";

    document.getElementById("noAccessPanel").style.display = "none";

}

// ==========================================================
// TOKEN ROLE HELPER
// ==========================================================

function getCurrentUserRole() {

    const token = getToken();

    if (!token) {

        return "";

    }

    try {

        const payload = JSON.parse(atob(token.split(".")[1]));

        return String(payload.role || "").toUpperCase();

    }
    catch (error) {

        return "";

    }

}

// ==========================================================
// MEMBER: SUBMIT BORROW REQUEST
// Backend: POST /borrow-requests/
// Payload: { book_id: int }
// ==========================================================

async function submitBorrowRequestFromForm() {

    const bookIdInput = document.getElementById("borrowBookId");

    const bookId = Number(bookIdInput.value);

    if (!Number.isInteger(bookId) || bookId <= 0) {

        alert("Please enter a valid Book ID.");

        return;

    }

    try {

        await apiPost("/borrow-requests/", {
            book_id: bookId
        });

        alert("Borrow request submitted successfully.");

        bookIdInput.value = "";

    }
    catch (error) {

        alert(error.message);

    }

}

// ==========================================================
// LIBRARIAN: LOAD BORROW REQUESTS
// Backend: GET /borrow-requests/
// ==========================================================

async function loadBorrowRequests() {

    try {

        const data = await apiGet("/borrow-requests/");

        borrowRequests = Array.isArray(data) ? data : [];

        renderBorrowRequests();

    }
    catch (error) {

        alert(error.message);

    }

}

// ==========================================================
// RENDER REQUESTS TABLE
// Uses actual backend response fields only:
// request_id, member_id, book_id, approved_by,
// request_date, approved_date, status, remarks
// ==========================================================

function renderBorrowRequests() {

    const tableBody = document.querySelector("#borrowRequestTable tbody");

    const emptyState = document.getElementById("emptyBorrowRequests");

    tableBody.innerHTML = "";

    if (borrowRequests.length === 0) {

        emptyState.style.display = "block";

        return;

    }

    emptyState.style.display = "none";

    borrowRequests.forEach(function (request) {

        const row = document.createElement("tr");

        row.innerHTML = `

            <td>${safeText(request.request_id)}</td>

            <td>${safeText(request.member_id)}</td>

            <td>${safeText(request.book_id)}</td>

            <td>${safeText(request.request_date)}</td>

            <td>${safeText(request.approved_by)}</td>

            <td>${safeText(request.approved_date)}</td>

            <td>${safeText(request.status)}</td>

            <td>${safeText(request.remarks)}</td>

            <td>
                ${getBorrowRequestActions(request)}
            </td>

        `;

        tableBody.appendChild(row);

    });

}

function getBorrowRequestActions(request) {

    const status = String(request.status || "").toLowerCase();

    if (status === "pending") {

        return `

            <button onclick="openReviewModal(${request.request_id}, true)">
                Approve
            </button>

            <button onclick="openReviewModal(${request.request_id}, false)">
                Reject
            </button>

        `;

    }

    return `<span>Processed</span>`;

}

// ==========================================================
// REVIEW MODAL
// ==========================================================

function openReviewModal(requestId, approved) {

    document.getElementById("review_request_id").value = requestId;

    document.getElementById("review_approved").value = approved ? "true" : "false";

    document.getElementById("review_remarks").value = "";

    document.getElementById("reviewDecisionText").textContent = approved ? "APPROVE" : "REJECT";

    document.getElementById("reviewModalTitle").textContent = approved
        ? "Approve Borrow Request"
        : "Reject Borrow Request";

    document.getElementById("reviewModal").style.display = "block";

}

function closeReviewModal() {

    document.getElementById("reviewModal").style.display = "none";

}

// ==========================================================
// LIBRARIAN: APPROVE / REJECT REQUEST
// Backend: PUT /borrow-requests/{request_id}
// Payload: { approved: boolean, remarks: string | null }
// ==========================================================

async function saveReviewDecision() {

    const requestId = Number(document.getElementById("review_request_id").value);

    const approved = document.getElementById("review_approved").value === "true";

    const remarksValue = document.getElementById("review_remarks").value.trim();

    const payload = {
        approved: approved,
        remarks: remarksValue === "" ? null : remarksValue
    };

    try {

        await apiPut(`/borrow-requests/${requestId}`, payload);

        alert("Borrow request reviewed successfully.");

        closeReviewModal();

        loadBorrowRequests();

    }
    catch (error) {

        alert(error.message);

    }

}

// ==========================================================
// SAFE DISPLAY HELPER
// ==========================================================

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
