/* Library Pro - final simple role navigation */
(function () {
    "use strict";
 
    const currentPage = window.location.pathname.split("/").pop() || "dashboard.html";
 
    const ROLE_NAVIGATION = {
        MEMBER: {
            title: "Member",
            items: [
                navItem("index.html", "Home"),
                navItem("dashboard.html", "Dashboard"),
                navItem("books.html", "Books"),
                navItem("borrow_requests.html", "Borrow"),
                navItem("return_requests.html", "Return"),
                navItem("reservations.html", "Reserve"),
                navItem("fines.html", "Fines"),
                navItem("notifications.html", "Notifications", true),
            ],
        },
        LIBRARIAN: {
            title: "Librarian",
            items: [
                navItem("index.html", "Home"),
                navItem("dashboard.html", "Dashboard"),
                navItem("books.html", "Books"),
                navItem("borrow_requests.html", "Borrow Requests"),
                navItem("return_requests.html", "Return Requests"),
                navItem("reservations.html", "Reservations"),
                navItem("fines.html", "Fine Management"),
                navItem("users.html", "Member Accounts"),
                navItem("reports.html", "Reports"),
                navItem("notifications.html", "Notifications", true),
                navItem("trash.html", "Trash/Bin"),
            ],
        },
        ADMIN: {
            title: "Administrator",
            items: [
                navItem("index.html", "Home"),
                navItem("dashboard.html", "Dashboard"),
                navItem("users.html", "User Management"),
                navItem("reports.html", "Reports"),
                navItem("audit.html", "Audit Centre"),
                navItem("settings.html", "System Settings"),
                navItem("trash.html", "Trash/Bin"),
                navItem("notifications.html", "Notifications", true),
            ],
        },
    };
 
    function navItem(href, label, notificationItem = false) {
        return { href, label, notificationItem };
    }
 
    function normalizeRole(role) {
        const value = String(role || "").trim().toUpperCase();
        return value === "ADMINISTRATOR" ? "ADMIN" : value;
    }
 
    function decodeTokenPayload() {
        try {
            const token = typeof getToken === "function" ? getToken() : "";
            if (!token) return {};
            const encoded = token.split(".")[1]
                .replace(/-/g, "+")
                .replace(/_/g, "/");
            const decoded = decodeURIComponent(
                Array.from(atob(encoded))
                    .map((character) => `%${character.charCodeAt(0).toString(16).padStart(2, "0")}`)
                    .join("")
            );
            return JSON.parse(decoded);
        } catch {
            return {};
        }
    }
 
    function getRole() {
        const roleFromHelper = typeof getCurrentAuthRole === "function"
            ? getCurrentAuthRole()
            : "";
        return normalizeRole(roleFromHelper || decodeTokenPayload().role);
    }
 
    function getRoleName(role = getRole()) {
        return ROLE_NAVIGATION[normalizeRole(role)]?.title || "User";
    }
 
    function getRoleItems(role = getRole()) {
        return ROLE_NAVIGATION[normalizeRole(role)]?.items || [];
    }
 
    function activeClass(href) {
        return currentPage === href ? "active" : "";
    }
 
    function renderSidebar() {
        const sidebar = document.querySelector(".sidebar");
        if (!sidebar) return;
 
        const role = getRole();
        const config = ROLE_NAVIGATION[role];
        if (!config) {
            sidebar.innerHTML = "";
            return;
        }
 
        sidebar.innerHTML = `
            <div class="final-sidebar-brand">Library Pro</div>
            <button class="final-mobile-close" type="button" aria-label="Close navigation">×</button>
            <nav class="final-sidebar-nav" aria-label="${escapeText(config.title)} navigation">
                <ul>
                    ${config.items.map((item) => `
                        <li>
                            <a
                                class="${activeClass(item.href)}"
                                href="${item.href}"
                                ${currentPage === item.href ? 'aria-current="page"' : ""}
                            >
                                <span>${escapeText(item.label)}</span>
                                ${item.notificationItem
                                    ? '<span class="final-nav-badge" data-notification-badge hidden>0</span>'
                                    : ""}
                            </a>
                        </li>
                    `).join("")}
                </ul>
            </nav>
            <button class="final-sidebar-logout" type="button" data-final-logout>Logout</button>
        `;
 
        sidebar.querySelector("[data-final-logout]")?.addEventListener("click", () => {
            if (typeof logout === "function") logout();
            else {
                localStorage.removeItem("access_token");
                window.location.href = "login.html";
            }
        });
        sidebar.querySelector(".final-mobile-close")?.addEventListener("click", closeMobileSidebar);
    }
 
    function ensureMobileControls() {
        const topbar = document.querySelector(".topbar");
        if (!topbar || topbar.querySelector(".final-mobile-menu-button")) return;
 
        const button = document.createElement("button");
        button.type = "button";
        button.className = "final-mobile-menu-button";
        button.setAttribute("aria-label", "Open navigation");
        button.textContent = "☰";
        button.addEventListener("click", openMobileSidebar);
        topbar.prepend(button);
 
        let overlay = document.querySelector(".sidebar-overlay");
        if (!overlay) {
            overlay = document.createElement("div");
            overlay.className = "sidebar-overlay";
            overlay.addEventListener("click", closeMobileSidebar);
            document.body.appendChild(overlay);
        }
    }
 
    function openMobileSidebar() {
        document.body.classList.add("mobile-sidebar-open");
    }
 
    function closeMobileSidebar() {
        document.body.classList.remove("mobile-sidebar-open");
    }
 
    function escapeText(value) {
        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }
 
    function initialize() {
        renderSidebar();
        ensureMobileControls();
    }
 
    window.LibraryNavigation = {
        normalizeRole,
        getRole,
        getRoleName,
        getRoleItems,
        getTokenPayload: decodeTokenPayload,
        renderSidebar,
        openMobileSidebar,
        closeMobileSidebar,
    };
 
    initialize();
})();
