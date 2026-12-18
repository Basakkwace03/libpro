/* ==========================================================
   Library Pro Management System
   Return Requests Module
========================================================== */

let returnRequests = [];

/* ==========================================================
   Decode JWT / Role Helper
========================================================== */

function getReturnPageRole() {

    const token = getToken();

    if (!token) {
        return "";
    }

    try {

        const payload = JSON.parse(atob(token.split(".")[1]));

        return String(payload.role || "").toUpperCase();

    }
    catch {

        return "";

    }

}

/* ==========================================================
   Load Return Requests
========================================================== */

async function loadReturnRequests() {

    requireAuthentication();

    const role = getReturnPageRole();

    const newReturnBtn = document.getElementById("newReturnBtn");

    if (newReturnBtn) {

        newReturnBtn.style.display = role === "MEMBER"
            ? "inline-block"
            : "none";

    }

    try {

        if (role === "MEMBER") {

            returnRequests = await apiGet("/return-requests/my");

        }
        else if (role === "LIBRARIAN") {

            returnRequests = await apiGet("/return-requests/pending");

        }
        else {

            returnRequests = [];

            alert("This page is only available to members and librarians.");

        }

        populateReturnTable(returnRequests);

    }
    catch (error) {

        alert(error.message);

    }

}

/* ==========================================================
   Populate Return Request Table
========================================================== */

function populateReturnTable(requests) {

    const tbody = document.querySelector("#returnTable tbody");

    tbody.innerHTML = "";

    const role = getReturnPageRole();

    if (!Array.isArray(requests) || requests.length === 0) {

        tbody.innerHTML = `

            <tr>
                <td colspan="6" style="text-align:center;">
                    No return requests found.
                </td>
            </tr>

        `;

        return;

    }

    requests.forEach(function (request) {

        let actions = "-";

        if (
            role === "LIBRARIAN" &&
            String(request.status).toLowerCase() === "pending"
        ) {

            actions = `

                <button onclick="openProcessReturnModal(${request.request_id})">
                    Process
                </button>

            `;

        }

        tbody.innerHTML += `

            <tr>

                <td>${safeText(request.request_id)}</td>

                <td>${safeText(request.borrow_id)}</td>

                <td>${safeText(request.member_id)}</td>

                <td>${safeText(request.request_date)}</td>

                <td>${safeText(request.status)}</td>

                <td>${actions}</td>

            </tr>

        `;

    });

}

/* ==========================================================
   Search Return Requests
========================================================== */

function searchReturnRequests() {

    const keyword = document
        .getElementById("searchKeyword")
        .value
        .toLowerCase();

    document
        .querySelectorAll("#returnTable tbody tr")
        .forEach(function (row) {

            row.style.display = row.innerText.toLowerCase().includes(keyword)
                ? ""
                : "none";

        });

}

/* ==========================================================
   Open Member Return Modal
========================================================== */

async function showReturnModal() {

    const role = getReturnPageRole();

    if (role !== "MEMBER") {

        alert("Only members can submit return requests.");

        return;

    }

    const modal = document.getElementById("returnModal");

    const select = document.getElementById("borrow_id");

    select.innerHTML = "";

    try {

        const borrows = await apiGet("/borrow/my");

        const activeBorrows = borrows.filter(function (borrow) {

            return String(borrow.status).toLowerCase() === "borrowed";

        });

        if (activeBorrows.length === 0) {

            select.innerHTML = `

                <option value="">
                    No active borrowed books available
                </option>

            `;

        }
        else {

            activeBorrows.forEach(function (borrow) {

                select.innerHTML += `

                    <option value="${borrow.borrow_id}">
                        Borrow #${borrow.borrow_id} | Book #${borrow.book_id} | Due: ${borrow.due_date}
                    </option>

                `;

            });

        }

        modal.style.display = "block";

    }
    catch (error) {

        alert(error.message);

    }

}

/* ==========================================================
   Close Member Return Modal
========================================================== */

function closeReturnModal() {

    document.getElementById("returnModal").style.display = "none";

}

/* ==========================================================
   Submit Return Request
   Backend: POST /return-requests/
   Payload: { borrow_id: int }
========================================================== */

async function submitReturnRequest() {

    const borrowId = Number(document.getElementById("borrow_id").value);

    if (!borrowId) {

        alert("Please select a valid borrow record.");

        return;

    }

    try {

        await apiPost(
            "/return-requests/",
            {
                borrow_id: borrowId
            }
        );

        alert("Return request submitted successfully.");

        closeReturnModal();

        loadReturnRequests();

    }
    catch (error) {

        alert(error.message);

    }

}

/* ==========================================================
   Open Librarian Processing Modal
========================================================== */

function openProcessReturnModal(requestId) {

    document.getElementById("return_request_id").value = requestId;

    document.getElementById("returnRemarks").value = "";

    document.getElementById("processReturnModal").style.display = "block";

}

/* ==========================================================
   Close Librarian Processing Modal
========================================================== */

function closeProcessReturnModal() {

    document.getElementById("processReturnModal").style.display = "none";

}

/* ==========================================================
   Approve Return Request
   Backend: PUT /return-requests/{request_id}
   Payload: { approved: true, remarks: string | null }
========================================================== */

async function approveReturnRequest() {

    await processReturnDecision(true);

}

/* ==========================================================
   Reject Return Request
   Backend: PUT /return-requests/{request_id}
   Payload: { approved: false, remarks: string | null }
========================================================== */

async function rejectReturnRequest() {

    await processReturnDecision(false);

}

/* ==========================================================
   Shared Return Decision Processor
========================================================== */

async function processReturnDecision(approved) {

    const requestId = Number(
        document.getElementById("return_request_id").value
    );

    const remarksValue = document
        .getElementById("returnRemarks")
        .value
        .trim();

    if (!requestId) {

        alert("Invalid return request.");

        return;

    }

    try {

        await apiPut(
            `/return-requests/${requestId}`,
            {
                approved: approved,
                remarks: remarksValue === "" ? null : remarksValue
            }
        );

        alert(
            approved
                ? "Return request approved successfully."
                : "Return request rejected successfully."
        );

        closeProcessReturnModal();

        loadReturnRequests();

    }
    catch (error) {

        alert(error.message);

    }

}

/* ==========================================================
   Safe Text Helper
========================================================== */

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

/* ==========================================================
   Close Modal When Clicking Outside
========================================================== */

window.onclick = function (event) {

    const returnModal = document.getElementById("returnModal");

    const processModal = document.getElementById("processReturnModal");

    if (event.target === returnModal) {

        closeReturnModal();

    }

    if (event.target === processModal) {

        closeProcessReturnModal();

    }

};
