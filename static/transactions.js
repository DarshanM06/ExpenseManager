let expenses = [];

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("date").value = getToday();
    document.getElementById("filterMonth").value = getCurrentMonth();

    loadExpenses();

    document.getElementById("searchInput").addEventListener("input", renderExpenses);
    document.getElementById("filterMonth").addEventListener("change", renderExpenses);
    document.getElementById("filterCategory").addEventListener("change", renderExpenses);
    document.getElementById("cancelEdit").addEventListener("click", resetForm);
    document.getElementById("exportCsvBtn").addEventListener("click", exportCsv);

    document.getElementById("expenseForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const id = document.getElementById("expenseId").value;
        const payload = {
            title: document.getElementById("title").value.trim(),
            amount: Number(document.getElementById("amount").value),
            category: document.getElementById("category").value,
            description: document.getElementById("description").value.trim() || null,
            date: document.getElementById("date").value
        };

        try {
            if (id) {
                await apiRequest(`/expenses/${id}`, {
                    method: "PUT",
                    body: JSON.stringify(payload)
                });
                showToast("Expense updated!");
            } else {
                await apiRequest("/expenses", {
                    method: "POST",
                    body: JSON.stringify(payload)
                });
                showToast("Expense added!");
            }
            resetForm();
            await loadExpenses();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
});

async function loadExpenses() {
    try {
        expenses = await apiRequest("/expenses");
        renderExpenses();
    } catch (err) {
        showToast(err.message, "error");
    }
}

function getFilteredExpenses() {
    const search = document.getElementById("searchInput").value.toLowerCase();
    const month = document.getElementById("filterMonth").value;
    const cat = document.getElementById("filterCategory").value;

    return expenses.filter(e => {
        const matchSearch =
            e.title.toLowerCase().includes(search) ||
            e.category.toLowerCase().includes(search) ||
            (e.description || "").toLowerCase().includes(search);
        const matchMonth = !month || e.date.startsWith(month);
        const matchCat = !cat || e.category === cat;
        return matchSearch && matchMonth && matchCat;
    });
}

function renderExpenses() {
    const tbody = document.getElementById("expenseTable");
    tbody.replaceChildren();
    const list = getFilteredExpenses();

    if (!list.length) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 6;
        td.className = "empty-message";
        td.textContent = "No expenses match your filters.";
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
    }

    list.forEach(expense => {
        const tr = document.createElement("tr");

        const tdTitle = document.createElement("td");
        tdTitle.textContent = expense.title;

        const tdCat = document.createElement("td");
        const badge = document.createElement("span");
        badge.className = "cat-badge";
        badge.textContent = expense.category;
        tdCat.appendChild(badge);

        const tdDate = document.createElement("td");
        tdDate.textContent = expense.date;

        const tdDesc = document.createElement("td");
        tdDesc.textContent = expense.description || "—";

        const tdAmt = document.createElement("td");
        tdAmt.textContent = formatCurrency(expense.amount);

        const tdActions = document.createElement("td");
        const editBtn = document.createElement("button");
        editBtn.textContent = "Edit";
        editBtn.className = "edit-btn";
        editBtn.addEventListener("click", () => startEdit(expense));

        const delBtn = document.createElement("button");
        delBtn.textContent = "Delete";
        delBtn.className = "delete-btn";
        delBtn.addEventListener("click", () => removeExpense(expense.id));

        tdActions.append(editBtn, delBtn);
        tr.append(tdTitle, tdCat, tdDate, tdDesc, tdAmt, tdActions);
        tbody.appendChild(tr);
    });
}

function startEdit(expense) {
    document.getElementById("expenseId").value = expense.id;
    document.getElementById("title").value = expense.title;
    document.getElementById("amount").value = expense.amount;
    document.getElementById("category").value = expense.category;
    document.getElementById("description").value = expense.description || "";
    document.getElementById("date").value = expense.date;
    document.getElementById("formHeading").textContent = "Edit Expense";
    document.getElementById("submitButton").textContent = "Update Expense";
    document.getElementById("cancelEdit").hidden = false;
    document.getElementById("expenseForm").scrollIntoView({ behavior: "smooth" });
}

function resetForm() {
    document.getElementById("expenseForm").reset();
    document.getElementById("expenseId").value = "";
    document.getElementById("date").value = getToday();
    document.getElementById("formHeading").textContent = "Add New Expense";
    document.getElementById("submitButton").textContent = "+ Add Expense";
    document.getElementById("cancelEdit").hidden = true;
}

async function removeExpense(id) {
    if (!confirm("Delete this expense?")) return;
    try {
        await apiRequest(`/expenses/${id}`, { method: "DELETE" });
        showToast("Expense deleted.");
        await loadExpenses();
    } catch (err) {
        showToast(err.message, "error");
    }
}

function exportCsv() {
    const list = getFilteredExpenses();
    if (!list.length) {
        showToast("No transactions to export.", "error");
        return;
    }
    const rows = [["Title", "Category", "Date", "Amount", "Description"]];
    list.forEach(e => {
        rows.push([
            `"${(e.title || "").replace(/"/g, '""')}"`,
            e.category,
            e.date,
            e.amount,
            `"${(e.description || "").replace(/"/g, '""')}"`
        ]);
    });
    const csv = rows.map(r => r.join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `spendwise-expenses-${getToday()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
}
