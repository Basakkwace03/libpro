/* Library Pro - User Management */
 
let usersList = [];
let currentManagementRole = "";
let currentManagementUserId = null;
 
document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    if (!configureUserManagementAccess()) return;
    bindUserManagementEvents();
    loadUsers();
});
 
function configureUserManagementAccess() {
    currentManagementRole = String(getCurrentAuthRole() || "").toUpperCase();
    const payload = parseJwt(getToken());
    currentManagementUserId = payload ? Number(payload.sub) : null;
 
    const allowed = ["ADMIN", "ADMINISTRATOR", "LIBRARIAN"].includes(currentManagementRole);
    if (!allowed) {
        alert("Only administrators and librarians can access User Management.");
        window.location.href = "dashboard.html";
        return false;
    }
 
    document.getElementById("userRoleLabel").textContent = isAdministrator()
        ? "Administrator"
        : "Librarian";
    document.getElementById("settingsMenu").style.display = isAdministrator()
        ? "block"
        : "none";
    document.getElementById("addUserButton").innerHTML = isAdministrator()
        ? '<i class="fas fa-user-plus"></i> Add User'
        : '<i class="fas fa-user-plus"></i> Add Member';
    return true;
}
 
function bindUserManagementEvents() {
    document.getElementById("addUserButton").addEventListener("click", openUserModal);
    document.getElementById("searchUsersButton").addEventListener("click", searchUsers);
    document.getElementById("clearSearchButton").addEventListener("click", clearUserSearch);
    document.getElementById("refreshUsersButton").addEventListener("click", loadUsers);
    document.getElementById("runInactivityButton").addEventListener("click", runInactivityCheck);
    document.getElementById("searchKeyword").addEventListener("input", searchUsers);
    document.getElementById("saveUserButton").addEventListener("click", saveUser);
    document.getElementById("cancelUserButton").addEventListener("click", closeUserModal);
    document.getElementById("closeUserModalButton").addEventListener("click", closeUserModal);
 
    window.addEventListener("click", function (event) {
        if (event.target === document.getElementById("userModal")) closeUserModal();
    });
}
 
function isAdministrator() {
    return currentManagementRole === "ADMIN" || currentManagementRole === "ADMINISTRATOR";
}
 
async function loadUsers() {
    setUserPageMessage("", "");
    setUserPageBusy(true);
 
    try {
        const users = await apiGet("/users/");
        if (!Array.isArray(users)) throw new Error("The user response is invalid.");
        usersList = users;
        populateUserTable(usersList);
    } catch (error) {
        usersList = [];
        populateUserTable([]);
        setUserPageMessage(error.message || "Users could not be loaded.", "error");
    } finally {
        setUserPageBusy(false);
    }
}
 
function populateUserTable(users) {
    const tbody = document.querySelector("#userTable tbody");
    tbody.innerHTML = "";
 
    if (!Array.isArray(users) || users.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" class="empty-cell">No users found.</td></tr>';
        return;
    }
 
    users.forEach(function (user) {
        const row = document.createElement("tr");
        const active = Boolean(user.is_active);
        const statusExtra = user.automatically_deactivated
            ? '<span class="auto-badge">Automatically deactivated</span>'
            : "";
 
        row.innerHTML = `
            <td>${escapeHtml(user.user_id)}</td>
            <td>${escapeHtml(user.full_name)}</td>
            <td>${escapeHtml(user.email)}</td>
            <td>${escapeHtml(user.role)}</td>
            <td>
                <span class="status-badge ${active ? "status-active" : "status-inactive"}">
                    ${active ? "Active" : "Inactive"}
                </span><br>${statusExtra}
            </td>
            <td>${escapeHtml(formatDateTime(user.last_login_at))}</td>
            <td>${escapeHtml(formatDateTime(user.last_activity_at))}</td>
            <td>${escapeHtml(user.deactivation_reason || "-")}</td>
            <td class="user-actions"></td>
        `;
 
        addUserActions(row.querySelector(".user-actions"), user);
        tbody.appendChild(row);
    });
}
 
function addUserActions(cell, user) {
    const targetRole = String(user.role || "").toUpperCase();
    const isSelf = Number(user.user_id) === currentManagementUserId;
    const isAdminTarget = targetRole === "ADMIN" || targetRole === "ADMINISTRATOR";
    const librarianCanManage = currentManagementRole === "LIBRARIAN" && targetRole === "MEMBER";
    const canEdit = !isAdminTarget && (isAdministrator() || librarianCanManage);
    const canChangeStatus = !isAdminTarget && !isSelf && (isAdministrator() || librarianCanManage);
 
    if (canEdit) addActionButton(cell, "Edit", () => editUser(user.user_id));
    if (canChangeStatus) {
        addActionButton(cell, user.is_active ? "Deactivate" : "Activate", () => changeUserStatus(user));
    }
    addActionButton(cell, "History", () => viewStatusHistory(user));
}
 
function addActionButton(cell, label, handler) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", handler);
    cell.appendChild(button);
}
 
function searchUsers() {
    const keyword = document.getElementById("searchKeyword").value.trim().toLowerCase();
    if (!keyword) return populateUserTable(usersList);
 
    populateUserTable(usersList.filter(function (user) {
        const status = user.is_active ? "active" : "inactive";
        return [user.user_id, user.full_name, user.email, user.role, status, user.deactivation_reason]
            .some(value => String(value ?? "").toLowerCase().includes(keyword));
    }));
}
 
function clearUserSearch() {
    document.getElementById("searchKeyword").value = "";
    populateUserTable(usersList);
}
 
function openUserModal() {
    document.getElementById("userModalTitle").textContent = isAdministrator() ? "Add User" : "Add Member";
    document.getElementById("user_id").value = "";
    document.getElementById("full_name").value = "";
    document.getElementById("email").value = "";
    document.getElementById("password").value = "";
    document.getElementById("passwordHelp").textContent = "A password of at least 8 characters is required.";
    document.getElementById("statusHistory").style.display = "none";
    configureRoleOptions("MEMBER", false);
    document.getElementById("userModal").style.display = "block";
}
 
async function editUser(userId) {
    try {
        const user = await apiGet(`/users/${userId}`);
        document.getElementById("userModalTitle").textContent = "Edit User";
        document.getElementById("user_id").value = user.user_id;
        document.getElementById("full_name").value = user.full_name;
        document.getElementById("email").value = user.email;
        document.getElementById("password").value = "";
        document.getElementById("passwordHelp").textContent = "Leave blank to keep the current password.";
        document.getElementById("statusHistory").style.display = "none";
        configureRoleOptions(user.role, true);
        document.getElementById("userModal").style.display = "block";
    } catch (error) {
        setUserPageMessage(error.message, "error");
    }
}
 
function configureRoleOptions(selectedRole, editing) {
    const select = document.getElementById("role");
    select.innerHTML = "";
    const roles = isAdministrator() ? ["MEMBER", "LIBRARIAN"] : ["MEMBER"];
    roles.forEach(function (role) {
        const option = document.createElement("option");
        option.value = role;
        option.textContent = role === "MEMBER" ? "Member" : "Librarian";
        option.selected = role === selectedRole;
        select.appendChild(option);
    });
    select.disabled = !isAdministrator() || (editing && currentManagementRole === "LIBRARIAN");
}
 
async function saveUser() {
    const userId = document.getElementById("user_id").value;
    const password = document.getElementById("password").value;
    const payload = {
        full_name: document.getElementById("full_name").value.trim(),
        email: document.getElementById("email").value.trim(),
        role: document.getElementById("role").value
    };
 
    if (!payload.full_name || !payload.email) {
        setUserPageMessage("Full name and email are required.", "error");
        return;
    }
 
    try {
        if (!userId) {
            if (password.length < 8) throw new Error("Password must contain at least 8 characters.");
            payload.password = password;
            await apiPost("/auth/register", payload);
            setUserPageMessage("User created successfully.", "success");
        } else {
            if (password) payload.password = password;
            await apiPut(`/users/${userId}`, payload);
            setUserPageMessage("User updated successfully.", "success");
        }
        closeUserModal();
        await loadUsers();
    } catch (error) {
        setUserPageMessage(error.message, "error");
    }
}
 
async function changeUserStatus(user) {
    const action = user.is_active ? "deactivate" : "activate";
    const reason = prompt(`Enter a reason to ${action} ${user.full_name}:`);
    if (reason === null) return;
 
    try {
        await apiPut(`/users/${user.user_id}/${action}`, { reason: reason.trim() || null });
        setUserPageMessage(`Account ${action}d successfully.`, "success");
        await loadUsers();
    } catch (error) {
        setUserPageMessage(error.message, "error");
    }
}
 
async function viewStatusHistory(user) {
    try {
        const history = await apiGet(`/users/${user.user_id}/status-history`);
        document.getElementById("userModalTitle").textContent = `Status History - ${user.full_name}`;
        document.getElementById("user_id").value = user.user_id;
        document.getElementById("full_name").value = user.full_name;
        document.getElementById("email").value = user.email;
        document.getElementById("password").value = "";
        configureRoleOptions(user.role, true);
 
        const box = document.getElementById("statusHistory");
        box.style.display = "block";
        box.innerHTML = history.length
            ? history.map(item => `<p><strong>${escapeHtml(item.action)}</strong> - ${escapeHtml(formatDateTime(item.created_at))}<br>${escapeHtml(item.reason || "No reason supplied")}</p>`).join("")
            : "<p>No status history found.</p>";
        document.getElementById("saveUserButton").style.display = "none";
        document.getElementById("userModal").style.display = "block";
    } catch (error) {
        setUserPageMessage(error.message, "error");
    }
}
 
async function runInactivityCheck() {
    if (!confirm("Run the automatic inactivity check now?")) return;
    try {
        const result = await apiPost("/users/inactivity/run", {});
        setUserPageMessage(`${result.message} ${result.deactivated_count} account(s) deactivated.`, "success");
        await loadUsers();
    } catch (error) {
        setUserPageMessage(error.message, "error");
    }
}
 
function closeUserModal() {
    document.getElementById("userModal").style.display = "none";
    document.getElementById("saveUserButton").style.display = "inline-block";
    document.getElementById("statusHistory").style.display = "none";
}
 
function setUserPageBusy(busy) {
    ["refreshUsersButton", "runInactivityButton", "addUserButton"].forEach(function (id) {
        const button = document.getElementById(id);
        if (button) button.disabled = busy;
    });
}
 
function setUserPageMessage(message, type) {
    const box = document.getElementById("userPageMessage");
    if (!message) {
        box.textContent = "";
        box.className = "page-message";
        return;
    }
    box.textContent = message;
    box.className = `page-message ${type}`;
}
 
function formatDateTime(value) {
    if (!value) return "-";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
}
 
function escapeHtml(value) {
    if (value === null || value === undefined || value === "") return "-";
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}
