document.addEventListener("DOMContentLoaded", () => {
    const monthInput = document.getElementById("budgetMonth");
    monthInput.value = getCurrentMonth();

    loadBudgetPage();
    monthInput.addEventListener("change", loadBudgetPage);

    document.getElementById("budgetForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const month = monthInput.value;
        const amount = Number(document.getElementById("budgetAmount").value);
        if (!month || !Number.isFinite(amount) || amount <= 0) {
            showToast("Please enter a valid monthly budget.", "error");
            return;
        }
        try {
            await apiRequest("/budget", {
                method: "POST",
                body: JSON.stringify({ month, amount })
            });
            showToast("Monthly budget saved!");
            await loadBudgetPage();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("saveCategoryLimitsBtn").addEventListener("click", async () => {
        const month = monthInput.value;
        const limits = {};
        let sumLimits = 0;
        document.querySelectorAll(".cat-limit-input").forEach(inp => {
            const val = Number(inp.value || 0);
            if (val > 0) {
                limits[inp.dataset.category] = val;
                sumLimits += val;
            }
        });
        const totalBudget = Number(document.getElementById("budgetAmount").value) || sumLimits;
        if (totalBudget <= 0) {
            showToast("Set a total monthly budget or at least one category limit.", "error");
            return;
        }
        try {
            await apiRequest("/budget", {
                method: "POST",
                body: JSON.stringify({
                    month,
                    amount: totalBudget,
                    category_limits: limits
                })
            });
            showToast("Category limits saved!");
            await loadBudgetPage();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
});

async function loadBudgetPage() {
    const month = document.getElementById("budgetMonth").value || getCurrentMonth();
    try {
        const [budget, summary] = await Promise.all([
            apiRequest(`/budget?month=${encodeURIComponent(month)}`),
            apiRequest(`/summary?month=${encodeURIComponent(month)}`)
        ]);

        const total = summary.total_expenses || 0;
        const budgetAmt = budget.amount || 0;
        const remaining = budgetAmt - total;

        document.getElementById("budgetAmount").value = budgetAmt || "";
        const pct = budgetAmt > 0 ? (total / budgetAmt) * 100 : 0;
        document.getElementById("budgetPercentage").textContent = `${Math.round(pct)}%`;

        const fill = document.getElementById("progressFill");
        fill.style.width = `${Math.min(pct, 100)}%`;
        fill.style.background = pct > 100 ? "#e74c3c" : "#6258e8";

        const msg = document.getElementById("budgetMessage");
        if (budgetAmt === 0) {
            msg.textContent = "Set a budget to start tracking.";
        } else if (remaining < 0) {
            msg.textContent = `You have exceeded your budget by ${formatCurrency(Math.abs(remaining))}.`;
        } else {
            msg.textContent = `You have ${formatCurrency(remaining)} remaining this month.`;
        }

        renderCategoryLimits(summary.category_breakdown || {}, budget.category_limits || {});
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderCategoryLimits(spentMap, limitsMap) {
    const grid = document.getElementById("categoryLimitsGrid");
    grid.replaceChildren();

    CATEGORIES.forEach(cat => {
        const spent = spentMap[cat] || 0;
        const limit = limitsMap[cat] || 0;
        const pct = limit > 0 ? Math.min((spent / limit) * 100, 100) : 0;
        const over = limit > 0 && spent > limit;

        const card = document.createElement("div");
        card.className = "cat-limit-card";
        card.innerHTML = `
            <div class="cat-limit-header">
                <strong>${cat}</strong>
                <small>Spent: ${formatCurrency(spent)}</small>
            </div>
            <input type="number" class="cat-limit-input" data-category="${cat}" min="0" step="50" placeholder="Limit (₹)" value="${limit || ''}">
            <div class="progress-bar small-bar">
                <div class="progress-fill-inner" style="width:${pct}%;background:${over ? '#e74c3c' : '#16a085'}"></div>
            </div>
        `;
        grid.appendChild(card);
    });
}
