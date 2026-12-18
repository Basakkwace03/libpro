/* Library Pro - MVP book catalogue */

let booksList = [];

function escapeBookText(value) {
    const element = document.createElement("span");
    element.textContent = value === null || value === undefined ? "" : String(value);
    return element.innerHTML;
}

document.addEventListener("DOMContentLoaded", function () {
    if (!requireAuthentication()) return;

    const role = getCurrentAuthRole();
    const addButton = document.getElementById("addBookBtn");
    if (addButton) addButton.hidden = role !== "LIBRARIAN" && role !== "ADMIN";

    const search = document.getElementById("searchKeyword");
    if (search) {
        search.addEventListener("keydown", function (event) {
            if (event.key === "Enter") searchBooks();
        });
    }

    window.addEventListener("click", function (event) {
        if (event.target === document.getElementById("bookModal")) closeBookModal();
        if (event.target === document.getElementById("bookDetailsModal")) closeBookDetails();
    });

    loadBooks();
});

async function loadBooks() {
    try {
        const books = await apiGet("/books/books/");
        booksList = Array.isArray(books) ? books : [];
        renderBooks(booksList);
    } catch (error) {
        booksList = [];
        renderBooks([]);
        alert(error.message || "Books could not be loaded.");
    }
}

function searchBooks() {
    const keyword = document.getElementById("searchKeyword")?.value.trim().toLowerCase() || "";
    if (!keyword) {
        renderBooks(booksList);
        return;
    }

    const matches = booksList.filter((book) =>
        [book.title, book.author, book.isbn]
            .some((value) => String(value || "").toLowerCase().includes(keyword))
    );
    renderBooks(matches);
}

function renderBooks(books) {
    const tbody = document.querySelector("#bookTable tbody");
    const empty = document.getElementById("emptyBooks");
    if (!tbody) return;

    tbody.innerHTML = "";
    empty.hidden = books.length !== 0;

    books.forEach((book) => {
        const available = Number(book.available_copies || 0);
        const total = Number(book.total_copies || 0);
        const row = document.createElement("tr");
        row.innerHTML = `
            <td><strong>${escapeBookText(book.title)}</strong></td>
            <td>${escapeBookText(book.author)}</td>
            <td>-</td>
            <td>General</td>
            <td><span class="status-badge ${available > 0 ? "status-active" : "status-inactive"}">${available}/${total} available</span></td>
            <td><div class="action-group"><button type="button" class="btn-secondary" onclick="viewBookDetails(${book.book_id})">View Details</button></div></td>
        `;
        tbody.appendChild(row);
    });
}

function openBookModal() {
    const role = getCurrentAuthRole();
    if (role !== "LIBRARIAN" && role !== "ADMIN") return;

    document.getElementById("book_id").value = "";
    document.getElementById("modalTitle").textContent = "Add Book";
    document.getElementById("title").value = "";
    document.getElementById("author").value = "";
    document.getElementById("isbn").value = "";
    document.getElementById("total_copies").value = "1";
    document.getElementById("bookModal").style.display = "flex";
    document.getElementById("title").focus();
}

function closeBookModal() {
    document.getElementById("bookModal").style.display = "none";
}

async function saveBook() {
    const payload = {
        title: document.getElementById("title").value.trim(),
        author: document.getElementById("author").value.trim(),
        isbn: document.getElementById("isbn").value.trim(),
        total_copies: Number(document.getElementById("total_copies").value),
    };

    if (!payload.title || !payload.author || !payload.isbn || !Number.isInteger(payload.total_copies) || payload.total_copies < 1) {
        alert("Title, author, ISBN, and a valid copy count are required.");
        return;
    }

    try {
        await apiPost("/books/books/", payload);
        closeBookModal();
        await loadBooks();
    } catch (error) {
        alert(error.message || "The book could not be added.");
    }
}

function viewBookDetails(bookId) {
    const book = booksList.find((item) => Number(item.book_id) === Number(bookId));
    if (!book) return;

    document.getElementById("detailsTitle").textContent = book.title;
    document.getElementById("bookDetailsContent").innerHTML = `
        <div><strong>Author</strong><span>${escapeBookText(book.author)}</span></div>
        <div><strong>ISBN</strong><span>${escapeBookText(book.isbn)}</span></div>
        <div><strong>Total Copies</strong><span>${escapeBookText(book.total_copies)}</span></div>
        <div><strong>Available Copies</strong><span>${escapeBookText(book.available_copies)}</span></div>
        <div><strong>Status</strong><span>${book.is_active ? "Active" : "Inactive"}</span></div>
    `;
    document.getElementById("bookDetailsModal").style.display = "flex";
}

function closeBookDetails() {
    document.getElementById("bookDetailsModal").style.display = "none";
}
