/* Library Pro Management System - shared API utilities */
 
/*
 * Deployment rule:
 * Set <meta name="librarypro-api" content="https://api.example.com"> in each
 * frontend HTML page for a hosted deployment. When the frontend is served from
 * the same origin as the API, the current origin is used automatically.
 * Development falls back to localhost:8000.
 */
function resolveApiBaseUrl() {
    const runtimeConfigured = window.LIBRARYPRO_API_BASE_URL;
    const metaConfigured = document.querySelector('meta[name="librarypro-api"]')?.content?.trim();
    const configured = (runtimeConfigured || metaConfigured || "").trim();
    if (configured) return configured.replace(/\/$/, "");
 
    if (window.location.protocol === "http:" || window.location.protocol === "https:") {
        const host = window.location.hostname;
        if (host !== "localhost" && host !== "127.0.0.1") {
            return `${window.location.protocol}//${window.location.host}`;
        }
    }
 
    return "http://127.0.0.1:8000";
}
 
const API_BASE_URL = resolveApiBaseUrl();
 
function saveToken(token) {
    localStorage.setItem("access_token", token);
}
 
function getToken() {
    return localStorage.getItem("access_token");
}
 
function removeToken() {
    localStorage.removeItem("access_token");
}
 
function isLoggedIn() {
    return Boolean(getToken());
}
 
function authHeaders() {
    const token = getToken();
    return token
        ? {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`,
        }
        : {"Content-Type": "application/json"};
}
 
async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers: {
            ...authHeaders(),
            ...(options.headers || {}),
        },
    });
    return handleResponse(response);
}
 
function apiGet(endpoint) {
    return apiRequest(endpoint, {method: "GET"});
}
 
function apiPost(endpoint, data) {
    return apiRequest(endpoint, {
        method: "POST",
        body: JSON.stringify(data),
    });
}
 
function apiPut(endpoint, data) {
    return apiRequest(endpoint, {
        method: "PUT",
        body: JSON.stringify(data),
    });
}
 
function apiDelete(endpoint) {
    return apiRequest(endpoint, {method: "DELETE"});
}
 
async function handleResponse(response) {
    if (response.status === 401) {
        removeToken();
        if (!window.location.pathname.endsWith("login.html")) {
            window.location.href = "login.html";
        }
        throw new Error("Your session has expired. Please sign in again.");
    }
 
    const contentType = response.headers.get("content-type") || "";
    const data = contentType.includes("application/json")
        ? await response.json()
        : await response.text();
 
    if (!response.ok) {
        const detail = data && typeof data === "object" ? data.detail : data;
        throw new Error(detail || "Request failed.");
    }
    return data;
}
 
function logout() {
    removeToken();
    localStorage.removeItem("librarypro_sidebar_collapsed");
    window.location.href = "login.html";
}
 
function loadSharedScript(source) {
    return new Promise((resolve, reject) => {
        const existing = document.querySelector(`script[data-librarypro-source="${source}"]`);
        if (existing) {
            if (existing.dataset.loaded === "true") resolve();
            else {
                existing.addEventListener("load", resolve, {once: true});
                existing.addEventListener("error", reject, {once: true});
            }
            return;
        }
        const script = document.createElement("script");
        script.src = source;
        script.dataset.libraryproSource = source;
        script.onload = () => {
            script.dataset.loaded = "true";
            resolve();
        };
        script.onerror = () => reject(new Error(`Unable to load ${source}`));
        document.head.appendChild(script);
    });
}
 
function isAuthenticatedApplicationPage() {
    const page = window.location.pathname.split("/").pop().toLowerCase();
    return isLoggedIn() && !["login.html", "register.html", "index.html", ""].includes(page);
}
 
async function initializeSharedInterface() {
    if (!isAuthenticatedApplicationPage()) return;
    try {
        await loadSharedScript("js/navigation.js");
        await loadSharedScript("js/realtime_notifications.js");
    } catch (error) {
        console.error("Shared interface modules could not be loaded.", error);
    }
}
 
if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initializeSharedInterface, {once: true});
} else {
    initializeSharedInterface();
}
