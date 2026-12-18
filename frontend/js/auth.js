/* Library Pro - authentication helpers */

function parseJwt(token) {
    try {
        if (!token) return null;
        const parts = token.split(".");
        if (parts.length < 2) return null;
        const encoded = parts[1].replace(/-/g, "+").replace(/_/g, "/");
        const padded = encoded.padEnd(encoded.length + ((4 - encoded.length % 4) % 4), "=");
        return JSON.parse(atob(padded));
    } catch (_error) {
        return null;
    }
}

function normalizeAuthRole(role) {
    const normalized = String(role || "").trim().toUpperCase();
    return normalized === "ADMINISTRATOR" ? "ADMIN" : normalized;
}

function getCurrentAuthRole() {
    const payload = parseJwt(getToken());
    return normalizeAuthRole(payload?.role);
}

function requireAuthentication() {
    if (!isLoggedIn()) {
        window.location.href = "login.html";
        return false;
    }

    const payload = parseJwt(getToken());
    if (!payload || (payload.exp && payload.exp * 1000 <= Date.now())) {
        removeToken();
        window.location.href = "login.html";
        return false;
    }
    return true;
}

function redirectIfLoggedIn() {
    if (isLoggedIn() && requireAuthentication()) {
        window.location.href = "dashboard.html";
    }
}

function showAuthMessage(message, type) {
    const element = document.getElementById("message");
    if (!element) return;
    element.textContent = message;
    element.className = `message ${type || "error"}`;
    element.style.display = "block";
}

async function login(event) {
    if (event) event.preventEventDefault?.();
    if (event?.preventDefault) event.preventDefault();

    const email = document.getElementById("email")?.value.trim();
    const password = document.getElementById("password")?.value;
    if (!email || !password) {
        showAuthMessage("Enter both your email and password.", "error");
        return;
    }

    const button = event?.submitter;
    if (button) button.disabled = true;

    try {
        const query = new URLSearchParams({email, password});
        const response = await fetch(`${API_BASE_URL}/auth/auth/login?${query}`, {
            method: "POST",
            headers: {"Accept": "application/json"},
        });
        const data = await handleResponse(response);
        saveToken(data.access_token);
        showAuthMessage("Login successful. Redirecting…", "success");
        window.location.href = "dashboard.html";
    } catch (error) {
        showAuthMessage(error.message || "Login failed.", "error");
    } finally {
        if (button) button.disabled = false;
    }
}

async function register(event) {
    if (event?.preventDefault) event.preventDefault();

    const payload = {
        full_name: document.getElementById("full_name")?.value.trim(),
        email: document.getElementById("email")?.value.trim(),
        password: document.getElementById("password")?.value,
        role: document.getElementById("role")?.value || "MEMBER",
    };

    if (!payload.full_name || !payload.email || payload.password.length < 8) {
        showAuthMessage("Enter your name, email, and a password of at least 8 characters.", "error");
        return;
    }

    const button = event?.submitter;
    if (button) button.disabled = true;

    try {
        const data = await apiPost("/auth/auth/register", payload);
        showAuthMessage(data.message || "Account created successfully.", "success");
        setTimeout(() => { window.location.href = "login.html"; }, 700);
    } catch (error) {
        showAuthMessage(error.message || "Registration failed.", "error");
    } finally {
        if (button) button.disabled = false;
    }
}

function initializeRegistrationPage() {
    const roleSelect = document.getElementById("role");
    if (!roleSelect) return;

    const role = isLoggedIn() ? getCurrentAuthRole() : "MEMBER";
    roleSelect.innerHTML = "";

    if (role === "ADMIN") {
        roleSelect.add(new Option("Member", "MEMBER"));
        roleSelect.add(new Option("Librarian", "LIBRARIAN"));
        roleSelect.add(new Option("Administrator", "ADMIN"));
    } else if (role === "LIBRARIAN") {
        roleSelect.add(new Option("Member", "MEMBER"));
    } else {
        roleSelect.add(new Option("Member", "MEMBER"));
    }
}

document.addEventListener("DOMContentLoaded", initializeRegistrationPage);
