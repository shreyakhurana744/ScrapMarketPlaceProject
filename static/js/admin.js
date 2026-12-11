/**
 * Admin page logic for ScrapRate:
 * - Unlocks the page by verifying the password via POST /api/admin/verify.
 * - Supports adding a new week's rates or editing the latest published week's rates.
 * - Submits updates to POST /api/admin/rates with X-Admin-Password header.
 */

const SESSION_KEY = "scraprate_admin_password";

let latestRates = [];
let latestWeekDate = null;
let currentMode = "add"; // "add" | "edit"

function getSavedPassword() {
  return sessionStorage.getItem(SESSION_KEY) || "";
}

function setSavedPassword(password) {
  sessionStorage.setItem(SESSION_KEY, password);
}

function clearSavedPassword() {
  sessionStorage.removeItem(SESSION_KEY);
}

function getNextWeekMonday(isoDate) {
  if (!isoDate) {
    const today = new Date();
    const diff = (today.getDay() + 6) % 7;
    today.setDate(today.getDate() - diff);
    return today.toISOString().slice(0, 10);
  }
  const dateObj = new Date(isoDate + "T00:00:00");
  dateObj.setDate(dateObj.getDate() + 7);
  return dateObj.toISOString().slice(0, 10);
}

function showAdminAlert(message, type) {
  const alertEl = document.getElementById("admin-alert");
  alertEl.textContent = message;
  alertEl.className = `alert ${type === "error" ? "alert-error" : "alert-success"}`;
}

function hideAdminAlert() {
  const alertEl = document.getElementById("admin-alert");
  alertEl.className = "alert hidden";
}

function renderAdminFormRows() {
  const tbody = document.getElementById("admin-rates-tbody");
  if (!latestRates.length) {
    tbody.innerHTML = `<tr><td colspan="3">No categories found.</td></tr>`;
    return;
  }

  tbody.innerHTML = latestRates
    .map(
      (item) => `
      <tr>
        <td>
          <span class="category-name">${item.category_name}</span>
          <span class="unit-pill">/${item.unit}</span>
        </td>
        <td>₹${item.current_rate.toFixed(2)}</td>
        <td>
          <input
            type="number"
            class="form-control admin-rate-input"
            data-category-id="${item.category_id}"
            value="${item.current_rate}"
            min="0.01"
            step="0.5"
            required
          />
        </td>
      </tr>
    `
    )
    .join("");
}

function setMode(mode) {
  currentMode = mode;
  const addBtn = document.getElementById("mode-add-btn");
  const editBtn = document.getElementById("mode-edit-btn");
  const dateInput = document.getElementById("week-start-date");
  const saveBtn = document.getElementById("save-rates-btn");

  if (mode === "edit") {
    addBtn.classList.remove("active-mode");
    editBtn.classList.add("active-mode");
    dateInput.value = latestWeekDate || getNextWeekMonday(null);
    saveBtn.textContent = "Update Latest Week's Rates";
  } else {
    editBtn.classList.remove("active-mode");
    addBtn.classList.add("active-mode");
    dateInput.value = getNextWeekMonday(latestWeekDate);
    saveBtn.textContent = "Publish New Week's Rates";
  }

  renderAdminFormRows();
}

async function loadLatestRatesForAdmin() {
  const infoEl = document.getElementById("latest-week-info");
  const response = await fetch("/api/rates/current");
  if (!response.ok) {
    throw new Error("Failed to fetch current rates.");
  }
  const data = await response.json();
  latestRates = data.rates || [];
  latestWeekDate = data.last_updated;

  infoEl.textContent = latestWeekDate
    ? `Latest published week starts on ${latestWeekDate}`
    : "No rates published yet.";

  setMode(currentMode);
}

async function unlockDashboard(password) {
  const response = await fetch("/api/admin/verify", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ password }),
  });

  if (!response.ok) {
    return false;
  }

  setSavedPassword(password);
  document.getElementById("login-section").classList.add("hidden");
  document.getElementById("dashboard-section").classList.remove("hidden");
  await loadLatestRatesForAdmin();
  return true;
}

async function handleLoginSubmit(event) {
  event.preventDefault();
  const passwordInput = document.getElementById("admin-password");
  const loginAlert = document.getElementById("login-alert");
  loginAlert.classList.add("hidden");

  try {
    const ok = await unlockDashboard(passwordInput.value);
    if (!ok) {
      loginAlert.textContent = "Incorrect password. Please try again.";
      loginAlert.classList.remove("hidden");
    }
  } catch (error) {
    loginAlert.textContent = `Login failed: ${error.message}`;
    loginAlert.classList.remove("hidden");
  }
}

async function handleSaveRates(event) {
  event.preventDefault();
  hideAdminAlert();

  const weekStartDate = document.getElementById("week-start-date").value;
  const inputs = document.querySelectorAll(".admin-rate-input");
  const rates = Array.from(inputs).map((input) => ({
    category_id: Number(input.dataset.categoryId),
    rate_per_kg: parseFloat(input.value),
  }));

  try {
    const response = await fetch("/api/admin/rates", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Admin-Password": getSavedPassword(),
      },
      body: JSON.stringify({
        week_start_date: weekStartDate,
        rates,
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      if (response.status === 401) {
        clearSavedPassword();
        location.reload();
        return;
      }
      throw new Error(data.detail || "Failed to save rates.");
    }

    await loadLatestRatesForAdmin();
    showAdminAlert(data.message, "success");
  } catch (error) {
    showAdminAlert(error.message, "error");
  }
}

async function initAdminPage() {
  document.getElementById("login-form").addEventListener("submit", handleLoginSubmit);
  document.getElementById("rates-form").addEventListener("submit", handleSaveRates);

  document.getElementById("mode-add-btn").addEventListener("click", () => {
    hideAdminAlert();
    setMode("add");
  });

  document.getElementById("mode-edit-btn").addEventListener("click", () => {
    hideAdminAlert();
    setMode("edit");
  });

  document.getElementById("logout-btn").addEventListener("click", () => {
    clearSavedPassword();
    document.getElementById("dashboard-section").classList.add("hidden");
    document.getElementById("login-section").classList.remove("hidden");
    document.getElementById("admin-password").value = "";
  });

  // Restore session if password is still valid in sessionStorage.
  const existingPassword = getSavedPassword();
  if (existingPassword) {
    try {
      const ok = await unlockDashboard(existingPassword);
      if (!ok) {
        clearSavedPassword();
      }
    } catch {
      clearSavedPassword();
    }
  }
}

document.addEventListener("DOMContentLoaded", initAdminPage);

