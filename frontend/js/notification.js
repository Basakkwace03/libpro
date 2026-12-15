/* Library Pro - synchronized personal notification inbox */

let notificationRows = [];

document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    configureNotificationPage();
    loadNotifications();
});

document.addEventListener("librarypro:notification", loadNotifications);
document.addEventListener("librarypro:notifications-refreshed", (event) => {
    if (window.location.pathname.endsWith("notifications.html")) {
        notificationRows = event.detail.notifications || [];
        renderNotifications();
    }
});

function notificationRole() {
    const role = String(getCurrentAuthRole() || "").toUpperCase();
    return role === "ADMINISTRATOR" ? "ADMIN" : role;
}

function configureNotificationPage() {
    const button = document.getElementById("createNotificationBtn");
    button.hidden = !["LIBRARIAN", "ADMIN"].includes(notificationRole());
}

async function loadNotifications() {
    try {
        notificationRows = await apiGet("/notifications/my?limit=500");
        renderNotifications();
        if (window.LibraryNotifications) window.LibraryNotifications.refresh();
    } catch (error) {
        alert(error.message);
    }
}

function renderNotifications() {
    const container = document.getElementById("notificationList");
    if (!container) return;
    const keyword = document.getElementById("notificationSearch").value.trim().toLowerCase();
    const filter = document.getElementById("notificationFilter").value;

    const rows = notificationRows.filter((notification) => {
        const matchesText = !keyword || [notification.title, notification.message, notification.notification_type]
            .some((value) => String(value || "").toLowerCase().includes(keyword));
        const matchesStatus = filter === "all"
            || (filter === "unread" && !notification.is_read)
            || (filter === "read" && notification.is_read);
        return matchesText && matchesStatus;
    });

    if (!rows.length) {
        container.innerHTML = '<div class="empty-state">No matching notifications.</div>';
        return;
    }

    container.innerHTML = rows.map((notification) => `
        <article class="notification-card ${notification.is_read ? "" : "unread"}">
            <span class="notification-preview-icon"><i class="fas ${notificationIcon(notification.notification_type)}"></i></span>
            <div class="notification-card-content">
                <h3>${notificationText(notification.title)}</h3>
                <p>${notificationText(notification.message)}</p>
                <small>${notificationText(notification.notification_type)} · ${new Date(notification.created_at).toLocaleString()}</small>
            </div>
            <div class="action-group">
                ${notification.is_read ? "" : `<button type="button" onclick="markNotificationRead(${notification.notification_id})">Mark Read</button>`}
                <button type="button" class="btn-danger" onclick="removeNotification(${notification.notification_id})">Remove</button>
            </div>
        </article>
    `).join("");
}

function notificationIcon(type) {
    const value = String(type || "").toLowerCase();
    if (value.includes("borrow")) return "fa-hand-holding";
    if (value.includes("return")) return "fa-rotate-left";
    if (value.includes("reservation")) return "fa-bookmark";
    if (value.includes("fine")) return "fa-money-bill-wave";
    if (value.includes("book")) return "fa-book";
    if (value.includes("account")) return "fa-user";
    return "fa-bell";
}

async function markNotificationRead(notificationId) {
    try {
        await apiPut(`/notifications/${notificationId}/read`, {});
        await loadNotifications();
    } catch (error) {
        alert(error.message);
    }
}

async function markAllNotificationsRead() {
    try {
        await apiPut("/notifications/read-all", {});
        await loadNotifications();
    } catch (error) {
        alert(error.message);
    }
}

async function removeNotification(notificationId) {
    if (!confirm("Remove this notification from your inbox?")) return;
    try {
        await apiDelete(`/notifications/${notificationId}`);
        await loadNotifications();
    } catch (error) {
        alert(error.message);
    }
}

function openNotificationModal() {
    if (!["LIBRARIAN", "ADMIN"].includes(notificationRole())) return;
    document.getElementById("notification_user_id").value = "";
    document.getElementById("notification_title").value = "";
    document.getElementById("notification_type").value = "General";
    document.getElementById("notification_message").value = "";
    document.getElementById("notificationModal").style.display = "flex";
}

function closeNotificationModal() {
    document.getElementById("notificationModal").style.display = "none";
}

async function createNotification() {
    const userId = Number(document.getElementById("notification_user_id").value);
    const title = document.getElementById("notification_title").value.trim();
    const message = document.getElementById("notification_message").value.trim();
    const type = document.getElementById("notification_type").value;
    if (!Number.isInteger(userId) || userId <= 0 || !title || !message) {
        alert("Recipient User ID, title, type, and message are required.");
        return;
    }
    try {
        await apiPost("/notifications/", {
            user_id: userId,
            title,
            message,
            notification_type: type,
        });
        closeNotificationModal();
        alert("Notification sent successfully.");
    } catch (error) {
        alert(error.message);
    }
}

function notificationText(value) {
    return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

window.addEventListener("click", (event) => {
    if (event.target === document.getElementById("notificationModal")) closeNotificationModal();
});

