document.addEventListener("DOMContentLoaded", () => {
    const monthInput = document.getElementById("dashboardMonth");
    const qDate = document.getElementById("qDate");
    monthInput.value = getCurrentMonth();
    qDate.value = getToday();

    loadDashboardData();

    monthInput.addEventListener("change", loadDashboardData);

    document.getElementById("quickExpenseForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const payload = {
            title: document.getElementById("qTitle").value.trim(),
            amount: Number(document.getElementById("qAmount").value),
            category: document.getElementById("qCategory").value,
            description: document.getElementById("qDescription").value.trim() || null,
            date: document.getElementById("qDate").value
        };
        try {
            await apiRequest("/expenses", {
                method: "POST",
                body: JSON.stringify(payload)
            });
            showToast("Expense added!");
            e.target.reset();
            qDate.value = getToday();
            await loadDashboardData();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
});

async function loadDashboardData() {
    const month = document.getElementById("dashboardMonth").value || getCurrentMonth();
    try {
        const [summary, budget, allExpenses] = await Promise.all([
            apiRequest(`/summary?month=${encodeURIComponent(month)}`),
            apiRequest(`/budget?month=${encodeURIComponent(month)}`),
            apiRequest("/expenses")
        ]);

        const total = summary.total_expenses || 0;
        const budgetAmt = budget.amount || 0;
        const remaining = budgetAmt - total;

        document.getElementById("totalExpenses").textContent = formatCurrency(total);
        document.getElementById("transactionCount").textContent = summary.transaction_count;
        document.getElementById("monthlyBudget").textContent = formatCurrency(budgetAmt);
        const remEl = document.getElementById("remainingBudget");
        remEl.textContent = formatCurrency(remaining);
        remEl.style.color = remaining < 0 ? "#e74c3c" : "#6258e8";

        renderRecent(allExpenses.filter(e => e.date.startsWith(month)).slice(0, 5));
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderRecent(list) {
    const tbody = document.getElementById("recentTable");
    tbody.replaceChildren();
    if (!list.length) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 4;
        td.className = "empty-message";
        td.textContent = "No transactions for this month yet.";
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
    }

    list.forEach(item => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td></td>
            <td><span class="cat-badge"></span></td>
            <td></td>
            <td></td>
        `;
        tr.children[0].textContent = item.title;
        tr.children[1].firstChild.textContent = item.category;
        tr.children[2].textContent = item.date;
        tr.children[3].textContent = formatCurrency(item.amount);
        tbody.appendChild(tr);
    });
}
