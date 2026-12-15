/* Library Pro - individual copy and barcode management */

let currentBookId = null;
let currentBook = null;
let currentCopies = [];
let editingCopyId = null;
let printableCopy = null;

document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    const role = String(getCurrentAuthRole() || "").toUpperCase();
    if (role !== "LIBRARIAN") {
        alert("Only librarians can manage physical book copies.");
        window.location.href = "dashboard.html";
        return;
    }
    currentBookId = Number(new URLSearchParams(window.location.search).get("book_id"));
    if (!Number.isInteger(currentBookId) || currentBookId <= 0) {
        alert("A valid Book ID is required.");
        window.location.href = "books.html";
        return;
    }
    document.getElementById("copy_status").addEventListener("change", updateReasonVisibility);
    loadCopyPage();
});

async function loadCopyPage() {
    try {
        const [book, copies, summary] = await Promise.all([
            apiGet(`/books/${currentBookId}`),
            apiGet(`/book-copies/book/${currentBookId}`),
            apiGet(`/book-copies/book/${currentBookId}/summary`),
        ]);
        currentBook = book;
        currentCopies = Array.isArray(copies) ? copies : [];
        renderBookSummary(summary);
        renderCopies(currentCopies);
    } catch (error) {
        alert(error.message);
    }
}

function renderBookSummary(summary) {
    document.getElementById("bookSummary").innerHTML = `
        <div class="section-heading">
            <div>
                <h3>${copyText(currentBook.title)}</h3>
                <p class="muted">${copyText(currentBook.author)} · ISBN ${copyText(currentBook.isbn)} · ${copyText(currentBook.edition)}</p>
            </div>
            <a href="books.html" class="btn btn-secondary"><i class="fas fa-arrow-left"></i> Back to Books</a>
        </div>
        <div class="summary-grid" style="margin-top:16px;">
            ${summaryCard("Total Copies", summary.total_copies, "fa-copy")}
            ${summaryCard("Available", summary.available, "fa-circle-check")}
            ${summaryCard("Borrowed", summary.borrowed, "fa-hand-holding")}
            ${summaryCard("Reserved", summary.reserved, "fa-bookmark")}
            ${summaryCard("Unavailable", summary.unavailable, "fa-triangle-exclamation")}
        </div>
    `;
}

function summaryCard(label, value, icon) {
    return `<div class="card"><span class="dashboard-card-icon"><i class="fas ${icon}"></i></span><h3>${copyText(label)}</h3><p>${copyText(value)}</p></div>`;
}

function renderCopies(copies) {
    const tbody = document.querySelector("#copyTable tbody");
    const empty = document.getElementById("emptyCopies");
    tbody.innerHTML = "";
    empty.hidden = copies.length !== 0;

    copies.forEach((copy) => {
        const row = document.createElement("tr");
        row.innerHTML = `
            <td>${copyText(copy.copy_number)}</td>
            <td><strong>${copyText(copy.barcode)}</strong></td>
            <td>${copyText(copy.shelf_location || "Not assigned")}</td>
            <td><span class="status-badge ${statusClass(copy.condition)}">${copyText(copy.condition)}</span></td>
            <td><span class="status-badge ${statusClass(copy.status)}">${copyText(copy.status)}</span></td>
            <td>${copyText(copy.acquisition_date || "-")}</td>
            <td>
                <div class="action-group">
                    <button type="button" class="btn-secondary" onclick="showBarcode(${copy.copy_id})">Print Barcode</button>
                    <button type="button" onclick="editCopy(${copy.copy_id})">Update</button>
                </div>
            </td>
        `;
        tbody.appendChild(row);
    });
}

function statusClass(value) {
    return `status-${String(value || "").toLowerCase().replaceAll(" ", "-")}`;
}

function openCopyModal() {
    editingCopyId = null;
    document.getElementById("copyModalTitle").textContent = "Add Copy";
    document.getElementById("copy_id").value = "";
    document.getElementById("copy_barcode").value = "";
    document.getElementById("shelf_location").value = currentBook?.location || "";
    document.getElementById("copy_condition").value = "Good";
    document.getElementById("acquisition_date").value = new Date().toISOString().slice(0, 10);
    document.getElementById("statusRow").hidden = true;
    document.getElementById("reasonRow").hidden = true;
    document.getElementById("copy_reason").value = "";
    document.getElementById("copyModal").style.display = "flex";
}

function closeCopyModal() {
    document.getElementById("copyModal").style.display = "none";
}

async function editCopy(copyId) {
    const copy = currentCopies.find((item) => item.copy_id === copyId);
    if (!copy) return;
    editingCopyId = copyId;
    document.getElementById("copyModalTitle").textContent = `Update Copy ${copy.copy_number}`;
    document.getElementById("copy_id").value = copy.copy_id;
    document.getElementById("copy_barcode").value = copy.barcode;
    document.getElementById("shelf_location").value = copy.shelf_location || "";
    document.getElementById("copy_condition").value = copy.condition;
    document.getElementById("copy_status").value = copy.status;
    document.getElementById("acquisition_date").value = copy.acquisition_date || "";
    document.getElementById("copy_reason").value = "";
    document.getElementById("statusRow").hidden = ["Borrowed", "Reserved"].includes(copy.status);
    updateReasonVisibility();
    document.getElementById("copyModal").style.display = "flex";
}

function updateReasonVisibility() {
    const status = document.getElementById("copy_status").value;
    document.getElementById("reasonRow").hidden = status !== "Withdrawn";
}

async function saveCopy() {
    const barcode = document.getElementById("copy_barcode").value.trim();
    const shelfLocation = document.getElementById("shelf_location").value.trim();
    const condition = document.getElementById("copy_condition").value;
    const acquisitionDate = document.getElementById("acquisition_date").value || null;

    try {
        if (editingCopyId === null) {
            await apiPost("/book-copies/", {
                book_id: currentBookId,
                barcode: barcode || null,
                shelf_location: shelfLocation || null,
                condition,
                acquisition_date: acquisitionDate,
            });
            alert("Physical copy created successfully.");
        } else {
            const existing = currentCopies.find((item) => item.copy_id === editingCopyId);
            const payload = {
                barcode,
                shelf_location: shelfLocation || null,
                condition,
                acquisition_date: acquisitionDate,
            };
            if (!["Borrowed", "Reserved"].includes(existing.status)) {
                payload.status = document.getElementById("copy_status").value;
                payload.reason = document.getElementById("copy_reason").value.trim() || null;
                if (payload.status === "Withdrawn" && (!payload.reason || payload.reason.length < 3)) {
                    alert("A meaningful withdrawal reason is required.");
                    return;
                }
            }
            await apiPut(`/book-copies/${editingCopyId}`, payload);
            alert("Physical copy updated successfully.");
        }
        closeCopyModal();
        await loadCopyPage();
    } catch (error) {
        alert(error.message);
    }
}

async function searchBarcode() {
    const barcode = document.getElementById("barcodeSearch").value.trim();
    if (!barcode) {
        renderCopies(currentCopies);
        return;
    }
    try {
        const copy = await apiGet(`/book-copies/barcode/${encodeURIComponent(barcode)}`);
        if (copy.book_id !== currentBookId) {
            const openOther = confirm(`This barcode belongs to Book ID ${copy.book_id}. Open that title's copy page?`);
            if (openOther) window.location.href = `book_copies.html?book_id=${copy.book_id}`;
            return;
        }
        renderCopies([copy]);
    } catch (error) {
        alert(error.message);
    }
}

function showBarcode(copyId) {
    const copy = currentCopies.find((item) => item.copy_id === copyId);
    if (!copy) return;
    printableCopy = copy;
    document.getElementById("barcodeTitle").textContent = `Barcode · Copy ${copy.copy_number}`;
    document.getElementById("barcodeLabelContainer").innerHTML = barcodeLabelHtml(copy);
    document.getElementById("barcodeModal").style.display = "flex";
}

function barcodeLabelHtml(copy) {
    return `
        <div class="barcode-label">
            <strong>${copyText(currentBook.title)}</strong>
            ${code39Svg(copy.barcode)}
            <span>${copyText(copy.barcode)}</span>
            <small>Copy ${copyText(copy.copy_number)} · ${copyText(copy.shelf_location || "Location not assigned")}</small>
        </div>
    `;
}

function closeBarcodeModal() {
    document.getElementById("barcodeModal").style.display = "none";
}

function printCurrentBarcode() {
    if (!printableCopy) return;
    const printWindow = window.open("", "_blank", "width=600,height=420");
    if (!printWindow) {
        alert("Allow pop-ups to print the barcode label.");
        return;
    }
    printWindow.document.write(`<!DOCTYPE html><html><head><title>Barcode Label</title><style>body{font-family:Arial;display:grid;place-items:center;padding:30px}.label{text-align:center;border:1px solid #222;padding:20px;max-width:500px}svg{max-width:100%}</style></head><body><div class="label">${barcodeLabelHtml(printableCopy)}</div><script>window.onload=()=>window.print();<\/script></body></html>`);
    printWindow.document.close();
}

/* Lightweight Code 39 SVG generator for Library Pro internal barcodes. */
function code39Svg(value) {
    const patterns = {
        "0":"nnnwwnwnn","1":"wnnwnnnnw","2":"nnwwnnnnw","3":"wnwwnnnnn","4":"nnnwwnnnw",
        "5":"wnnwwnnnn","6":"nnwwwnnnn","7":"nnnwnnwnw","8":"wnnwnnwnn","9":"nnwwnnwnn",
        "A":"wnnnnwnnw","B":"nnwnnwnnw","C":"wnwnnwnnn","D":"nnnnwwnnw","E":"wnnnwwnnn",
        "F":"nnwnwwnnn","G":"nnnnnwwnw","H":"wnnnnwwnn","I":"nnwnnwwnn","J":"nnnnwwwnn",
        "K":"wnnnnnnww","L":"nnwnnnnww","M":"wnwnnnnwn","N":"nnnnwnnww","O":"wnnnwnnwn",
        "P":"nnwnwnnwn","Q":"nnnnnnwww","R":"wnnnnnwwn","S":"nnwnnnwwn","T":"nnnnwnwwn",
        "U":"wwnnnnnnw","V":"nwwnnnnnw","W":"wwwnnnnnn","X":"nwnnwnnnw","Y":"wwnnwnnnn",
        "Z":"nwwnwnnnn","-":"nwnnnnwnw",".":"wwnnnnwnn"," ":"nwwnnnwnn","*":"nwnnwnwnn"
    };
    const text = `*${String(value).toUpperCase()}*`;
    let x = 10;
    const narrow = 2;
    const wide = 5;
    let bars = "";
    for (const char of text) {
        const pattern = patterns[char] || patterns["-"];
        pattern.split("").forEach((widthCode, index) => {
            const width = widthCode === "w" ? wide : narrow;
            if (index % 2 === 0) bars += `<rect x="${x}" y="4" width="${width}" height="58" fill="#111"/>`;
            x += width;
        });
        x += narrow;
    }
    return `<svg class="barcode-svg" viewBox="0 0 ${x + 10} 66" width="${Math.min(x + 10, 440)}" height="90" role="img" aria-label="Barcode ${copyText(value)}">${bars}</svg>`;
}

function copyText(value) {
    if (value === null || value === undefined || value === "") return "-";
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

window.addEventListener("click", (event) => {
    if (event.target === document.getElementById("copyModal")) closeCopyModal();
    if (event.target === document.getElementById("barcodeModal")) closeBarcodeModal();
});

