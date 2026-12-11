/**
 * Public page logic for ScrapRate:
 * 1. Fetches current weekly rates and renders the rate card table.
 * 2. Renders an interactive Chart.js line chart when a category is clicked.
 * 3. Computes estimated scrap value in the calculator.
 */

let currentRates = [];
let selectedCategoryId = null;
let historyChart = null;

function formatInr(amount) {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(amount);
}

function formatDate(isoDate) {
  if (!isoDate) return "N/A";
  const dateObj = new Date(isoDate + "T00:00:00");
  return dateObj.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function renderChangeBadge(item) {
  if (item.trend === "up") {
    return `<span class="change-badge change-up">▲ +${item.change_percent.toFixed(1)}%</span>`;
  }
  if (item.trend === "down") {
    return `<span class="change-badge change-down">▼ ${item.change_percent.toFixed(1)}%</span>`;
  }
  if (item.trend === "flat") {
    return `<span class="change-badge change-flat">— 0.0%</span>`;
  }
  return `<span class="change-badge change-new">New</span>`;
}

function renderRateTable() {
  const tbody = document.getElementById("rate-table-body");
  if (!currentRates.length) {
    tbody.innerHTML = `<tr><td colspan="3">No rates published yet.</td></tr>`;
    return;
  }

  tbody.innerHTML = currentRates
    .map((item) => {
      const isActive = item.category_id === selectedCategoryId ? "active" : "";
      return `
        <tr class="rate-row ${isActive}" data-category-id="${item.category_id}" tabindex="0">
          <td>
            <span class="category-name">${item.category_name}</span>
            <span class="unit-pill">per ${item.unit}</span>
          </td>
          <td class="rate-value">${formatInr(item.current_rate)}</td>
          <td>${renderChangeBadge(item)}</td>
        </tr>
      `;
    })
    .join("");

  // Attach click and keyboard handlers so clicking any row loads its history chart.
  tbody.querySelectorAll(".rate-row").forEach((row) => {
    const handleSelect = () => {
      const categoryId = Number(row.dataset.categoryId);
      selectCategory(categoryId);
    };
    row.addEventListener("click", handleSelect);
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        handleSelect();
      }
    });
  });
}

function populateCalculatorCategories() {
  const select = document.getElementById("calc-category");
  select.innerHTML = currentRates
    .map(
      (item) =>
        `<option value="${item.category_id}">${item.category_name} (${formatInr(item.current_rate)}/${item.unit})</option>`
    )
    .join("");
  updateCalculator();
}

function updateCalculator() {
  const select = document.getElementById("calc-category");
  const weightInput = document.getElementById("calc-weight");
  const resultEl = document.getElementById("calc-result");
  const breakdownEl = document.getElementById("calc-breakdown");

  const categoryId = Number(select.value);
  const weight = parseFloat(weightInput.value);
  const selected = currentRates.find((item) => item.category_id === categoryId);

  if (!selected) {
    resultEl.textContent = formatInr(0);
    breakdownEl.textContent = "No category selected.";
    return;
  }

  if (Number.isNaN(weight) || weight < 0) {
    resultEl.textContent = formatInr(0);
    breakdownEl.textContent = "Enter a valid weight in kg (0 or higher).";
    return;
  }

  const estimate = weight * selected.current_rate;
  resultEl.textContent = formatInr(estimate);
  breakdownEl.textContent = `${weight} ${selected.unit} × ${formatInr(selected.current_rate)}/${selected.unit}`;
}

async function selectCategory(categoryId) {
  selectedCategoryId = categoryId;
  renderRateTable();

  const labelEl = document.getElementById("chart-category-label");
  const summaryEl = document.getElementById("chart-summary");

  try {
    const response = await fetch(`/api/rates/history/${categoryId}`);
    if (!response.ok) {
      throw new Error("Failed to fetch rate history.");
    }
    const data = await response.json();

    labelEl.textContent = `${data.category_name} (₹/${data.unit})`;
    renderHistoryChart(data);

    if (data.history.length > 0) {
      const prices = data.history.map((pt) => pt.rate_per_kg);
      const minRate = Math.min(...prices);
      const maxRate = Math.max(...prices);
      summaryEl.textContent = `Showing ${data.history.length} weeks • Range: ${formatInr(minRate)} – ${formatInr(maxRate)} per ${data.unit}`;
    } else {
      summaryEl.textContent = "No historical entries available for this category.";
    }
  } catch (error) {
    labelEl.textContent = "Error loading chart";
    summaryEl.textContent = error.message;
  }
}

function renderHistoryChart(data) {
  const ctx = document.getElementById("rate-history-chart").getContext("2d");
  const labels = data.history.map((point) => formatDate(point.week_start_date));
  const values = data.history.map((point) => point.rate_per_kg);

  if (historyChart) {
    historyChart.destroy();
  }

  historyChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: `${data.category_name} (₹/${data.unit})`,
          data: values,
          borderColor: "#15803d",
          backgroundColor: "rgba(34, 197, 94, 0.14)",
          borderWidth: 2.5,
          pointBackgroundColor: "#14532d",
          pointRadius: 4,
          pointHoverRadius: 6,
          fill: true,
          tension: 0.25,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          display: false,
        },
        tooltip: {
          callbacks: {
            label: (context) => `Rate: ${formatInr(context.parsed.y)} / ${data.unit}`,
          },
        },
      },
      scales: {
        y: {
          ticks: {
            callback: (val) => `₹${val}`,
          },
          grid: {
            color: "#f1f5f9",
          },
        },
        x: {
          grid: {
            display: false,
          },
        },
      },
    },
  });
}

async function initPublicPage() {
  const lastUpdatedEl = document.getElementById("last-updated-badge");
  try {
    const response = await fetch("/api/rates/current");
    if (!response.ok) {
      throw new Error("Could not load current rates.");
    }
    const payload = await response.json();
    currentRates = payload.rates || [];

    lastUpdatedEl.textContent = payload.last_updated
      ? `Last updated: ${formatDate(payload.last_updated)}`
      : "Last updated: N/A";

    populateCalculatorCategories();

    if (currentRates.length > 0) {
      // Auto-select the first category so the chart is immediately helpful.
      await selectCategory(currentRates[0].category_id);
    } else {
      renderRateTable();
    }
  } catch (error) {
    lastUpdatedEl.textContent = "Last updated: Unavailable";
    document.getElementById("rate-table-body").innerHTML =
      `<tr><td colspan="3">Error loading rates: ${error.message}</td></tr>`;
  }

  document.getElementById("calc-category").addEventListener("change", updateCalculator);
  document.getElementById("calc-weight").addEventListener("input", updateCalculator);
}

document.addEventListener("DOMContentLoaded", initPublicPage);

