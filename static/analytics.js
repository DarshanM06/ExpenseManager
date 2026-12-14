let categoryChart = null;
let dailyChart = null;

document.addEventListener("DOMContentLoaded", () => {
    const monthInput = document.getElementById("analyticsMonth");
    monthInput.value = getCurrentMonth();
    loadAnalytics();
    monthInput.addEventListener("change", loadAnalytics);
});

async function loadAnalytics() {
    const month = document.getElementById("analyticsMonth").value || getCurrentMonth();
    try {
        const [summary, budget] = await Promise.all([
            apiRequest(`/summary?month=${encodeURIComponent(month)}`),
            apiRequest(`/budget?month=${encodeURIComponent(month)}`)
        ]);
        renderCategoryChart(summary.category_breakdown || {});
        renderDailyChart(summary.daily_breakdown || {});
        renderComparisonBars(summary.category_breakdown || {}, budget.category_limits || {});
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderCategoryChart(data) {
    const ctx = document.getElementById("categoryChart");
    if (categoryChart) categoryChart.destroy();
    categoryChart = new Chart(ctx, {
        type: "doughnut",
        data: {
            labels: Object.keys(data),
            datasets: [{
                data: Object.values(data),
                backgroundColor: [
                    "#6258e8", "#16a085", "#f39c12", "#e74c3c",
                    "#3498db", "#9b59b6", "#2ecc71", "#95a5a6"
                ],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: "bottom" },
                tooltip: {
                    callbacks: {
                        label: (c) => `${c.label}: ${formatCurrency(c.raw)}`
                    }
                }
            }
        }
    });
}

function renderDailyChart(daily) {
    const ctx = document.getElementById("dailyChart");
    if (dailyChart) dailyChart.destroy();
    dailyChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels: Object.keys(daily),
            datasets: [{
                label: "Daily Spend",
                data: Object.values(daily),
                backgroundColor: "#6258e8",
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (c) => formatCurrency(c.raw)
                    }
                }
            },
            scales: {
                y: { beginAtZero: true }
            }
        }
    });
}

function renderComparisonBars(spentMap, limitsMap) {
    const container = document.getElementById("categoryBreakdownList");
    container.replaceChildren();

    CATEGORIES.forEach(cat => {
        const spent = spentMap[cat] || 0;
        const limit = limitsMap[cat] || 0;
        const pct = limit > 0 ? Math.min((spent / limit) * 100, 100) : (spent > 0 ? 100 : 0);
        const over = limit > 0 && spent > limit;

        const row = document.createElement("div");
        row.className = "cat-bar-item";
        row.innerHTML = `
            <div class="cat-bar-top">
                <strong>${cat}</strong>
                <span>${formatCurrency(spent)}${limit > 0 ? ` / ${formatCurrency(limit)}` : " (no limit set)"}</span>
            </div>
            <div class="progress-bar">
                <div class="progress-fill-inner" style="width:${pct}%;background:${over ? '#e74c3c' : '#6258e8'}"></div>
            </div>
        `;
        container.appendChild(row);
    });
}
