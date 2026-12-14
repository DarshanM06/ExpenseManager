const API = "";

// DOM elements
const expenseForm = document.getElementById("expenseForm");
const expenseTable = document.getElementById("expenseTable");
const budgetForm = document.getElementById("budgetForm");

let expenses = [];
let expenseChart = null;


// GET LOCAL DATE
function getToday() {
    const now = new Date();

    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, "0");
    const day = String(now.getDate()).padStart(2, "0");

    return `${year}-${month}-${day}`;
}


// GET CURRENT MONTH
function getCurrentMonth() {
    return getToday().slice(0, 7);
}


// FORMAT CURRENCY
function formatCurrency(amount) {
    return Number(amount || 0).toLocaleString("en-IN", {
        style: "currency",
        currency: "INR",
        maximumFractionDigits: 2
    });
}


// API REQUEST HELPER
async function apiRequest(url, options = {}) {
    const response = await fetch(API + url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || "Something went wrong");
    }

    return response.json();
}


// INITIALIZE PAGE
document.addEventListener("DOMContentLoaded", () => {

    const today = getToday();
    const month = getCurrentMonth();

    document.getElementById("date").value = today;
    document.getElementById("budgetMonth").value = month;
    document.getElementById("filterMonth").value = month;

    document.getElementById("currentDate").textContent =
        new Date().toLocaleDateString("en-IN", {
            day: "numeric",
            month: "long",
            year: "numeric"
        });

    loadDashboard();
    loadExpenses();
    loadBudget();

});


// LOAD DASHBOARD SUMMARY
async function loadDashboard() {

    const month = document.getElementById("filterMonth").value;

    try {
        const data = await apiRequest(
            `/summary?month=${encodeURIComponent(month)}`
        );

        document.getElementById("totalExpenses").textContent =
            formatCurrency(data.total_expenses);

        document.getElementById("transactionCount").textContent =
            data.transaction_count;

        updateChart(data.category_breakdown);

    } catch (error) {
        alert(error.message);
    }

    loadBudget();
}


// LOAD ALL EXPENSES
async function loadExpenses() {

    try {
        expenses = await apiRequest("/expenses");
        displayExpenses();

    } catch (error) {
        alert(error.message);
    }
}


// DISPLAY EXPENSES
function displayExpenses() {

    const search = document.getElementById("searchInput")
        .value.toLowerCase();

    const selectedMonth = document.getElementById("filterMonth").value;

    expenseTable.replaceChildren();

    const filteredExpenses = expenses.filter(expense => {

        const matchesSearch =
            expense.title.toLowerCase().includes(search) ||
            expense.category.toLowerCase().includes(search);

        const matchesMonth =
            expense.date.startsWith(selectedMonth);

        return matchesSearch && matchesMonth;
    });

    if (filteredExpenses.length === 0) {

        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 5;
        cell.className = "empty-message";
        cell.textContent = "No expenses found.";

        row.appendChild(cell);
        expenseTable.appendChild(row);

        return;
    }

    filteredExpenses.forEach(expense => {

        const row = document.createElement("tr");

        const title = document.createElement("td");
        title.textContent = expense.title;

        const category = document.createElement("td");
        category.textContent = expense.category;

        const date = document.createElement("td");
        date.textContent = expense.date;

        const amount = document.createElement("td");
        amount.textContent = formatCurrency(expense.amount);

        const actions = document.createElement("td");

        const editButton = document.createElement("button");
        editButton.textContent = "Edit";
        editButton.className = "edit-btn";

        editButton.addEventListener("click", () => {
            editExpense(expense.id);
        });

        const deleteButton = document.createElement("button");
        deleteButton.textContent = "Delete";
        deleteButton.className = "delete-btn";

        deleteButton.addEventListener("click", () => {
            deleteExpense(expense.id);
        });

        actions.append(editButton, deleteButton);

        row.append(title, category, date, amount, actions);

        expenseTable.appendChild(row);

    });

}


// ADD OR UPDATE EXPENSE
expenseForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    const expenseId = document.getElementById("expenseId").value;

    const expenseData = {

        title: document.getElementById("title").value.trim(),

        amount: Number(document.getElementById("amount").value),

        category: document.getElementById("category").value,

        description:
            document.getElementById("description").value.trim() || null,

        date: document.getElementById("date").value

    };

    if (
        !expenseData.title ||
        !expenseData.category ||
        !expenseData.date ||
        !Number.isFinite(expenseData.amount) ||
        expenseData.amount <= 0
    ) {
        alert("Please enter valid expense details.");
        return;
    }

    try {

        if (expenseId) {

            await apiRequest(`/expenses/${expenseId}`, {
                method: "PUT",
                body: JSON.stringify(expenseData)
            });

            alert("Expense updated successfully!");

        } else {

            await apiRequest("/expenses", {
                method: "POST",
                body: JSON.stringify(expenseData)
            });

            alert("Expense added successfully!");

        }

        resetForm();

        await loadExpenses();
        await loadDashboard();

    } catch (error) {

        alert(error.message);

    }

});


// EDIT EXPENSE
function editExpense(id) {

    const expense = expenses.find(item => item.id === id);

    if (!expense) return;

    document.getElementById("expenseId").value = expense.id;
    document.getElementById("title").value = expense.title;
    document.getElementById("amount").value = expense.amount;
    document.getElementById("category").value = expense.category;
    document.getElementById("description").value =
        expense.description || "";
    document.getElementById("date").value = expense.date;

    document.getElementById("submitButton").textContent =
        "Update Expense";

    document.getElementById("cancelEdit").hidden = false;

    document.getElementById("expenseForm").scrollIntoView({
        behavior: "smooth"
    });

}


// RESET FORM
function resetForm() {

    expenseForm.reset();

    document.getElementById("expenseId").value = "";

    document.getElementById("date").value = getToday();

    document.getElementById("submitButton").textContent =
        "+ Add Expense";

    document.getElementById("cancelEdit").hidden = true;

}


// CANCEL EDIT
document.getElementById("cancelEdit").addEventListener("click", () => {
    resetForm();
});


// DELETE EXPENSE
async function deleteExpense(id) {

    const confirmDelete = confirm(
        "Are you sure you want to delete this expense?"
    );

    if (!confirmDelete) return;

    try {

        await apiRequest(`/expenses/${id}`, {
            method: "DELETE"
        });

        alert("Expense deleted successfully!");

        await loadExpenses();
        await loadDashboard();

    } catch (error) {

        alert(error.message);

    }

}


// SEARCH EXPENSES
document.getElementById("searchInput").addEventListener(
    "input",
    displayExpenses
);


// FILTER BY MONTH
document.getElementById("filterMonth").addEventListener(
    "change",
    async () => {

        displayExpenses();
        await loadDashboard();

    }
);


// UPDATE EXPENSE CHART
function updateChart(categoryData) {

    const labels = Object.keys(categoryData);
    const values = Object.values(categoryData);

    const context = document.getElementById("expenseChart");

    if (expenseChart) {
        expenseChart.destroy();
    }

    expenseChart = new Chart(context, {

        type: "doughnut",

        data: {
            labels: labels,

            datasets: [{
                label: "Expenses",
                data: values,
                borderWidth: 1
            }]
        },

        options: {

            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    position: "bottom"
                },

                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.label + ": " +
                                formatCurrency(context.raw);
                        }
                    }
                }
            }

        }

    });

}


// SAVE MONTHLY BUDGET
budgetForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    const budgetData = {

        month: document.getElementById("budgetMonth").value,

        amount: Number(
            document.getElementById("budgetAmount").value
        )

    };

    if (
        !budgetData.month ||
        !Number.isFinite(budgetData.amount) ||
        budgetData.amount <= 0
    ) {
        alert("Please enter a valid monthly budget.");
        return;
    }

    try {

        await apiRequest("/budget", {

            method: "POST",

            body: JSON.stringify(budgetData)

        });

        alert("Monthly budget saved successfully!");

        await loadDashboard();

    } catch (error) {

        alert(error.message);

    }

});


// LOAD MONTHLY BUDGET
async function loadBudget() {

    const month = document.getElementById("filterMonth").value;

    try {

        const budget = await apiRequest(
            `/budget?month=${encodeURIComponent(month)}`
        );

        const summary = await apiRequest(
            `/summary?month=${encodeURIComponent(month)}`
        );

        const total = summary.total_expenses;
        const budgetAmount = budget.amount;

        const remaining = budgetAmount - total;

        document.getElementById("monthlyBudget").textContent =
            formatCurrency(budgetAmount);

        document.getElementById("remainingBudget").textContent =
            formatCurrency(remaining);

        document.getElementById("budgetMonth").value = month;

        document.getElementById("budgetAmount").value =
            budgetAmount || "";

        const percentage = budgetAmount > 0
            ? (total / budgetAmount) * 100
            : 0;

        const displayedPercentage = Math.round(percentage);

        document.getElementById("budgetPercentage").textContent =
            displayedPercentage + "%";

        const progressFill = document.getElementById("progressFill");

        progressFill.style.width =
            Math.min(percentage, 100) + "%";

        if (percentage > 100) {

            progressFill.style.background = "#e74c3c";

        } else {

            progressFill.style.background = "#6258e8";

        }

        const message = document.getElementById("budgetMessage");

        if (budgetAmount === 0) {

            message.textContent = "Set a budget to start tracking.";

        } else if (remaining < 0) {

            message.textContent =
                "You have exceeded your budget by " +
                formatCurrency(Math.abs(remaining));

        } else {

            message.textContent =
                "You have " + formatCurrency(remaining) +
                " remaining this month.";

        }

    } catch (error) {

        console.error(error);

    }

}