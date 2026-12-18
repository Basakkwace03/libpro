/* Library Pro - synchronized notifications with WebSocket and polling fallback */
(function () {
    let socket = null;
    let pollTimer = null;
    let latestNotifications = [];

    function escapeText(value) {
        return String(value ?? "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }

    function relativeTime(value) {
        const date = new Date(value);
        const seconds = Math.max(0, Math.floor((Date.now() - date.getTime()) / 1000));
        if (seconds < 60) return `${seconds}s ago`;
        const minutes = Math.floor(seconds / 60);
        if (minutes < 60) return `${minutes}m ago`;
        const hours = Math.floor(minutes / 60);
        if (hours < 24) return `${hours}h ago`;
        return date.toLocaleDateString();
    }

    function ensureNotificationUi() {
        const topbar = document.querySelector(".topbar");
        if (!topbar) return;
        let actions = topbar.querySelector(".topbar-actions");
        if (!actions) {
            actions = document.createElement("div");
            actions.className = "topbar-actions";
            topbar.appendChild(actions);
        }
        if (actions.querySelector(".notification-bell-button")) return;

        const wrapper = document.createElement("div");
        wrapper.className = "notification-widget";
        wrapper.innerHTML = `
            <button class="notification-bell-button" type="button" aria-label="Open notifications" aria-expanded="false">
                <i class="fas fa-bell"></i>
                <span class="notification-count" data-notification-badge hidden>0</span>
            </button>
            <section class="notification-dropdown" hidden aria-label="Recent notifications">
                <div class="notification-dropdown-header">
                    <strong>Notifications</strong>
                    <button type="button" data-mark-all-read>Mark all as read</button>
                </div>
                <div class="notification-dropdown-list"><p class="muted">Loading...</p></div>
                <a class="notification-view-all" href="notifications.html">View all notifications</a>
            </section>
        `;
        actions.prepend(wrapper);
        window.LibraryIcons?.scan(wrapper);

        const bell = wrapper.querySelector(".notification-bell-button");
        const dropdown = wrapper.querySelector(".notification-dropdown");
        bell.addEventListener("click", () => {
            const opening = dropdown.hidden;
            dropdown.hidden = !opening;
            bell.setAttribute("aria-expanded", String(opening));
            if (opening) refreshNotifications();
        });
        wrapper.querySelector("[data-mark-all-read]").addEventListener("click", markAllRead);
        document.addEventListener("click", (event) => {
            if (!wrapper.contains(event.target)) {
                dropdown.hidden = true;
                bell.setAttribute("aria-expanded", "false");
            }
        });
    }

    function updateBadges(count) {
        const safeCount = Math.max(0, Number(count) || 0);
        document.querySelectorAll("[data-notification-badge]").forEach((badge) => {
            badge.textContent = safeCount > 99 ? "99+" : String(safeCount);
            badge.hidden = safeCount === 0;
        });
    }

    function renderDropdown() {
        const container = document.querySelector(".notification-dropdown-list");
        if (!container) return;
        if (!latestNotifications.length) {
            container.innerHTML = '<p class="notification-empty">No notifications yet.</p>';
            return;
        }
        container.innerHTML = latestNotifications.slice(0, 5).map((notification) => `
            <button class="notification-preview ${notification.is_read ? "" : "unread"}" type="button" data-notification-id="${notification.notification_id}">
                <span class="notification-preview-icon"><i class="fas fa-bell"></i></span>
                <span class="notification-preview-content">
                    <strong>${escapeText(notification.title)}</strong>
                    <span>${escapeText(notification.message)}</span>
                    <small>${relativeTime(notification.created_at)}</small>
                </span>
            </button>
        `).join("");
        container.querySelectorAll("[data-notification-id]").forEach((button) => {
            button.addEventListener("click", async () => {
                const notificationId = Number(button.dataset.notificationId);
                await apiPut(`/notifications/${notificationId}/read`, {});
                await refreshNotifications();
            });
        });
    }

    async function refreshNotifications() {
        try {
            const [notifications, countResult] = await Promise.all([
                apiGet("/notifications/my?limit=10"),
                apiGet("/notifications/unread-count"),
            ]);
            latestNotifications = Array.isArray(notifications) ? notifications : [];
            updateBadges(countResult.unread_count);
            renderDropdown();
            window.LibraryIcons?.scan(document);
            document.dispatchEvent(new CustomEvent("librarypro:notifications-refreshed", {
                detail: {notifications: latestNotifications, unreadCount: countResult.unread_count},
            }));
        } catch (error) {
            console.warn("Notification refresh failed.", error);
        }
    }

    async function markAllRead() {
        try {
            await apiPut("/notifications/read-all", {});
            await refreshNotifications();
        } catch (error) {
            console.warn("Notifications could not be marked as read.", error);
        }
    }

    function showToast(notification) {
        const toast = document.createElement("div");
        toast.className = "notification-toast";
        toast.innerHTML = `<strong>${escapeText(notification.title)}</strong><span>${escapeText(notification.message)}</span>`;
        document.body.appendChild(toast);
        requestAnimationFrame(() => toast.classList.add("visible"));
        setTimeout(() => {
            toast.classList.remove("visible");
            setTimeout(() => toast.remove(), 250);
        }, 5000);
    }

    function connectSocket() {
        const token = getToken();
        if (!token || typeof WebSocket === "undefined") {
            startPolling();
            return;
        }
        const websocketBase = API_BASE_URL.replace(/^http/, "ws");
        socket = new WebSocket(`${websocketBase}/notifications/ws?token=${encodeURIComponent(token)}`);
        socket.addEventListener("open", () => stopPolling());
        socket.addEventListener("message", (event) => {
            try {
                const payload = JSON.parse(event.data);
                if (payload.event !== "notification.created") return;
                latestNotifications.unshift(payload.notification);
                latestNotifications = latestNotifications.slice(0, 10);
                updateBadges(payload.unread_count);
                renderDropdown();
                window.LibraryIcons?.scan(document);
                showToast(payload.notification);
                document.dispatchEvent(new CustomEvent("librarypro:notification", {
                    detail: payload,
                }));
            } catch (error) {
                console.warn("Invalid notification event.", error);
            }
        });
        socket.addEventListener("close", () => {
            startPolling();
            setTimeout(connectSocket, 5000);
        });
        socket.addEventListener("error", () => socket.close());
    }

    function startPolling() {
        if (pollTimer) return;
        pollTimer = window.setInterval(refreshNotifications, 5000);
    }

    function stopPolling() {
        if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
        }
    }

    function initialize() {
        ensureNotificationUi();
        refreshNotifications();
        connectSocket();
    }

    window.LibraryNotifications = {
        refresh: refreshNotifications,
        markAllRead,
        getRecent: () => [...latestNotifications],
    };

    initialize();
})();


