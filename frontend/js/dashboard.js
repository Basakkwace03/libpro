/* Library Pro - final role-specific classic dashboard */
(function () {
    "use strict";
 
    const DASHBOARD_CONFIG = {
        MEMBER: {
            title: "Member Dashboard",
            welcome: "Member Dashboard",
            description: "Use this area to browse books, submit borrow requests, manage reservations, view fines, and check notifications.",
            cards: [
                card("Book Catalogue", "View", "books.html"),
                card("Borrow Requests", "Request", "borrow_requests.html"),
                card("Return Requests", "Return", "return_requests.html"),
                card("Reservations", "Reserve", "reservations.html"),
                card("My Fines", "View", "fines.html"),
            ],
        },
        LIBRARIAN: {
            title: "Librarian Dashboard",
            welcome: "Welcome Librarian",
            description: "Manage books, borrowing, returns, reservations, fines, member accounts, reports, notifications, and recoverable records.",
            cards: [
                card("Books", "Manage", "books.html", [
                    "Add Book",
                    "Update Book",
                    "Manage Copies",
                    "Move to Trash",
                ]),
                card("Borrow Requests", "Review", "borrow_requests.html"),
                card("Return Requests", "Process", "return_requests.html"),
                card("Reservations", "Manage", "reservations.html"),
                card("Fine Management", "Manage", "fines.html"),
                card("Member Accounts", "Manage", "users.html"),
                card("Reports", "Generate", "reports.html"),
                card("Trash/Bin", "Review", "trash.html"),
            ],
        },
        ADMIN: {
            title: "Administrator Dashboard",
            welcome: "Welcome Administrator",
            description: "Manage users, system settings, reports, the administrative audit centre, notifications, and recoverable records.",
            cards: [
                card("User Management", "Manage", "users.html"),
                card("Reports", "Generate", "reports.html"),
                card("Audit Centre", "Review", "audit.html"),
                card("System Settings", "Configure", "settings.html"),
                card("Trash/Bin", "Review", "trash.html"),
            ],
        },
    };
 
    function card(title, action, href, links = []) {
        return { title, action, href, links };
    }
 
    function normalizeRole(role) {
        const value = String(role || "").trim().toUpperCase();
        return value === "ADMINISTRATOR" ? "ADMIN" : value;
    }
 
    async function waitForNavigation() {
        for (let attempt = 0; attempt < 50; attempt += 1) {
            if (window.LibraryNavigation) return true;
            await new Promise((resolve) => setTimeout(resolve, 50));
        }
        return false;
    }
 
    async function initializeDashboard() {
        const ready = await waitForNavigation();
        if (!ready) {
            showInitializationError();
            return;
        }
 
        const role = normalizeRole(window.LibraryNavigation.getRole());
        const config = DASHBOARD_CONFIG[role];
        if (!config) {
            showInitializationError();
            return;
        }
 
        setText("dashboardTitle", config.title);
        setText("dashboardRoleLabel", role === "ADMIN" ? "Administrator" : titleCase(role));
        setText("dashboardWelcome", config.welcome);
        setText("dashboardDescription", config.description);
        renderCards(config.cards);
 
        document.addEventListener("librarypro:notifications-refreshed", (event) => {
            updateNotificationCard(event.detail?.unreadCount);
        });
        document.addEventListener("librarypro:notification", (event) => {
            updateNotificationCard(event.detail?.unread_count);
        });
    }
 
    function renderCards(cards) {
        const container = document.getElementById("dashboardCards");
        if (!container) return;
 
        container.innerHTML = cards.map((item) => `
            <article class="final-workspace-card">
                <h3>${escapeText(item.title)}</h3>
                <a class="final-card-action" href="${item.href}">${escapeText(item.action)}</a>
                ${item.links.length
                    ? `<div class="final-card-links">${item.links.map((link) => `<span>${escapeText(link)}</span>`).join("")}</div>`
                    : ""}
            </article>
        `).join("");
    }
 
    function updateNotificationCard(count) {
        const badge = document.querySelector("[data-notification-badge]");
        if (!badge) return;
        const safeCount = Math.max(0, Number(count) || 0);
        badge.textContent = safeCount > 99 ? "99+" : String(safeCount);
        badge.hidden = safeCount === 0;
    }
 
    function showInitializationError() {
        setText("dashboardTitle", "Dashboard");
        setText("dashboardRoleLabel", "Role unavailable");
        setText("dashboardWelcome", "Unable to load dashboard");
        setText(
            "dashboardDescription",
            "Please sign in again through login.html and reopen the dashboard through the frontend web server."
        );
        const container = document.getElementById("dashboardCards");
        if (container) {
            container.innerHTML = '<p class="empty-state">The role-specific workspace could not be initialized.</p>';
        }
    }
 
 
    function titleCase(value) {
        const text = String(value || "").toLowerCase();
        return text ? text[0].toUpperCase() + text.slice(1) : "User";
    }
 
    function setText(id, value) {
        const element = document.getElementById(id);
        if (element) element.textContent = value;
    }
 
    function escapeText(value) {
        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }
 
    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initializeDashboard, { once: true });
    } else {
        initializeDashboard();
    }
})();
