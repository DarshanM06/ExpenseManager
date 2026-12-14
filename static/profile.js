document.addEventListener("DOMContentLoaded", () => {
    loadProfile();

    document.getElementById("profileForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const payload = {
            full_name: document.getElementById("pFullName").value.trim(),
            email: document.getElementById("pEmail").value.trim(),
            monthly_income: Number(document.getElementById("pIncome").value || 0),
            savings_goal_pct: Number(document.getElementById("pSavingsGoal").value || 20)
        };

        try {
            const res = await apiRequest("/api/profile", {
                method: "PUT",
                body: JSON.stringify(payload)
            });
            showToast(res.message);
            await loadProfile();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("passwordForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        try {
            const res = await apiRequest("/api/profile/password", {
                method: "POST",
                body: JSON.stringify({
                    current_password: document.getElementById("currentPassword").value,
                    new_password: document.getElementById("newPassword").value
                })
            });
            showToast(res.message);
            e.target.reset();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
});

async function loadProfile() {
    try {
        const data = await apiRequest("/api/profile");
        document.getElementById("profileDisplayName").textContent = data.full_name;
        document.getElementById("profileDisplayEmail").textContent = data.email;
        document.getElementById("profileAvatar").textContent = (data.full_name || "U")[0].toUpperCase();

        document.getElementById("statTransactions").textContent = data.stats.total_transactions;
        document.getElementById("statTotalSpent").textContent = formatCurrency(data.stats.total_spent_all_time);

        document.getElementById("pFullName").value = data.full_name;
        document.getElementById("pEmail").value = data.email;
        document.getElementById("pIncome").value = data.monthly_income || 0;
        document.getElementById("pSavingsGoal").value = data.savings_goal_pct ?? 20;
    } catch (err) {
        showToast(err.message, "error");
    }
}
