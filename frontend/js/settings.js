/* Library Pro - System Settings */
 
const SYSTEM_SETTING_KEYS = [
    "daily_overdue_fine_rate",
    "loan_duration_days",
    "maximum_books_per_member",
    "maximum_outstanding_fine",
    "reservation_collection_days",
    "account_inactivity_days"
];
 
document.addEventListener("DOMContentLoaded", function () {
    requireAuthentication();
    if (!requireAdministrator()) return;
    document.getElementById("settingsForm").addEventListener("submit", saveSettings);
    loadSettings();
});
 
function requireAdministrator() {
    const role = String(getCurrentAuthRole() || "").toUpperCase();
    if (role !== "ADMIN" && role !== "ADMINISTRATOR") {
        alert("Only the administrator can manage system settings.");
        window.location.href = "dashboard.html";
        return false;
    }
    return true;
}
 
function displaySettingsMessage(message, type) {
    const box = document.getElementById("settingsMessage");
    box.textContent = message;
    box.className = `settings-message ${type}`;
}
 
async function loadSettings() {
    try {
        const settings = await apiGet("/settings/");
        settings.forEach(function (setting) {
            const input = document.getElementById(setting.setting_key);
            if (input) input.value = setting.setting_value;
        });
    } catch (error) {
        displaySettingsMessage(error.message, "error");
    }
}
 
async function saveSettings(event) {
    event.preventDefault();
    const button = event.target.querySelector("button[type='submit']");
    button.disabled = true;
 
    try {
        for (const settingKey of SYSTEM_SETTING_KEYS) {
            const input = document.getElementById(settingKey);
            await apiPut(`/settings/${encodeURIComponent(settingKey)}`, {
                setting_value: String(input.value)
            });
        }
        displaySettingsMessage("System settings saved successfully.", "success");
        await loadSettings();
    } catch (error) {
        displaySettingsMessage(error.message, "error");
    } finally {
        button.disabled = false;
    }
}
