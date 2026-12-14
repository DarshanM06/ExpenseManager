let currentPlan = null;
let currentTargetMonth = getCurrentMonth();
let chatHistory = [];
let hasGroqKey = false;

document.addEventListener("DOMContentLoaded", async () => {
    document.getElementById("qTargetMonth").value = getCurrentMonth();

    const savingsSlider = document.getElementById("qSavingsPct");
    const savingsLabel = document.getElementById("savingsPctLabel");
    savingsSlider.addEventListener("input", () => {
        savingsLabel.textContent = `${savingsSlider.value}%`;
    });

    // Wizard step navigation
    document.querySelectorAll(".next-step-btn").forEach(btn => {
        btn.addEventListener("click", () => goToStep(btn.dataset.next));
    });
    document.querySelectorAll(".prev-step-btn").forEach(btn => {
        btn.addEventListener("click", () => goToStep(btn.dataset.prev));
    });

    // Wizard submit
    document.getElementById("smartWizardForm").addEventListener("submit", generateBudgetPlan);

    // Apply budget button
    document.getElementById("applyAiBudgetBtn").addEventListener("click", applyAiBudget);

    // Smart Spend chat
    document.getElementById("coachChatForm").addEventListener("submit", async (e) => {
        e.preventDefault();
        const input = document.getElementById("coachInput");
        const msg = input.value.trim();
        if (!msg) return;
        input.value = "";
        await sendCoachMessage(msg);
    });

    document.querySelectorAll(".chip-btn").forEach(chip => {
        chip.addEventListener("click", () => sendCoachMessage(chip.dataset.prompt));
    });

    await loadSmartState();
});

function goToStep(stepNum) {
    document.querySelectorAll(".wizard-step").forEach(s => {
        s.hidden = s.dataset.step !== String(stepNum);
    });
    document.querySelectorAll(".step-dot").forEach(dot => {
        dot.classList.toggle("active", Number(dot.dataset.step) <= Number(stepNum));
    });
}

async function loadSmartState() {
    try {
        const state = await apiRequest("/api/smart/state");
        hasGroqKey = state.has_groq_key;
        updateGroqStatusUI(state.has_groq_key);

        if (state.monthly_income > 0) {
            document.getElementById("qIncome").value = state.monthly_income;
        }
        if (state.savings_goal_pct) {
            document.getElementById("qSavingsPct").value = state.savings_goal_pct;
            document.getElementById("savingsPctLabel").textContent = `${state.savings_goal_pct}%`;
        }

        if (state.questionnaire) {
            const q = state.questionnaire;
            if (q.target_month) document.getElementById("qTargetMonth").value = q.target_month;
            if (q.monthly_income) document.getElementById("qIncome").value = q.monthly_income;
            if (q.savings_goal_pct !== undefined) {
                document.getElementById("qSavingsPct").value = q.savings_goal_pct;
                document.getElementById("savingsPctLabel").textContent = `${q.savings_goal_pct}%`;
            }
            if (q.primary_goal) document.getElementById("qGoal").value = q.primary_goal;
            if (q.fixed_bills !== undefined) document.getElementById("qFixedBills").value = q.fixed_bills;
            if (q.housing_type) document.getElementById("qHousing").value = q.housing_type;
            if (q.commute_style) document.getElementById("qCommute").value = q.commute_style;
            if (q.dining_frequency) document.getElementById("qDining").value = q.dining_frequency;
            if (q.shopping_habit) document.getElementById("qShopping").value = q.shopping_habit;
            if (q.subscriptions_count !== undefined) document.getElementById("qSubscriptions").value = q.subscriptions_count;
            if (q.upcoming_notes) document.getElementById("qNotes").value = q.upcoming_notes;
        }

        if (state.last_plan) {
            currentPlan = state.last_plan;
            currentTargetMonth = state.questionnaire?.target_month || getCurrentMonth();
            renderBlueprint(state.last_plan);
        }
    } catch (err) {
        showToast(err.message, "error");
    }
}

function updateGroqStatusUI(connected) {
    const pill = document.getElementById("groqStatusPill");
    const txt = document.getElementById("groqStatusText");

    if (connected) {
        pill.classList.add("connected");
        txt.textContent = "Smart Spend Ready";
    } else {
        pill.classList.remove("connected");
        txt.textContent = "Preview Mode (Set GROQ_API_KEY in .env)";
    }
}

async function generateBudgetPlan(e) {
    e.preventDefault();
    const btn = document.getElementById("generatePlanBtn");
    btn.disabled = true;
    btn.textContent = hasGroqKey ? "✦ Smart Spend Analyzing..." : "Generating Preview...";

    const targetMonth = document.getElementById("qTargetMonth").value || getCurrentMonth();
    const payload = {
        target_month: targetMonth,
        monthly_income: Number(document.getElementById("qIncome").value),
        savings_goal_pct: Number(document.getElementById("qSavingsPct").value),
        primary_goal: document.getElementById("qGoal").value,
        fixed_bills: Number(document.getElementById("qFixedBills").value || 0),
        housing_type: document.getElementById("qHousing").value,
        commute_style: document.getElementById("qCommute").value,
        dining_frequency: document.getElementById("qDining").value,
        shopping_habit: document.getElementById("qShopping").value,
        subscriptions_count: Number(document.getElementById("qSubscriptions").value || 0),
        upcoming_notes: document.getElementById("qNotes").value.trim(),
        use_ai: hasGroqKey
    };

    try {
        const res = await apiRequest("/api/smart/analyze", {
            method: "POST",
            body: JSON.stringify(payload)
        });
        currentPlan = res.plan;
        currentTargetMonth = res.target_month;
        renderBlueprint(res.plan);
        showToast(res.plan.mode === "groq_ai" ? "Smart Spend Budget Blueprint ready!" : "Smart preview generated!");
    } catch (err) {
        showToast(err.message, "error");
    } finally {
        btn.disabled = false;
        btn.textContent = "✦ Generate Budget Plan";
    }
}

function renderBlueprint(plan) {
    const panel = document.getElementById("blueprintPanel");
    panel.hidden = false;

    document.getElementById("planModeBadge").textContent =
        plan.mode === "groq_ai" ? "✦ Smart Spend Blueprint" : "⚙ Smart Rule Preview (Set GROQ_API_KEY in .env)";

    document.getElementById("personaTitle").textContent = plan.persona?.title || "Smart Planner";
    document.getElementById("personaTagline").textContent = plan.persona?.tagline || "";
    document.getElementById("healthScoreCircle").textContent = plan.health_score ?? 75;
    document.getElementById("executiveSummary").textContent = plan.executive_summary || "";
    document.getElementById("bpTotalBudget").textContent = formatCurrency(plan.total_budget);
    document.getElementById("bpSavings").textContent = formatCurrency(plan.recommended_savings);

    const tbody = document.getElementById("bpCategoryTable");
    tbody.replaceChildren();
    Object.entries(plan.category_budgets || {}).forEach(([cat, info]) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td><span class="cat-badge"></span></td>
            <td><strong></strong></td>
            <td></td>
        `;
        tr.children[0].firstChild.textContent = cat;
        tr.children[1].firstChild.textContent = formatCurrency(info.amount);
        tr.children[2].textContent = info.rationale;
        tbody.appendChild(tr);
    });

    const leaksUl = document.getElementById("bpLeaksList");
    leaksUl.replaceChildren();
    (plan.money_leaks || []).forEach(item => {
        const li = document.createElement("li");
        li.textContent = item;
        leaksUl.appendChild(li);
    });

    const actionsUl = document.getElementById("bpActionsList");
    actionsUl.replaceChildren();
    (plan.action_plan || []).forEach(item => {
        const li = document.createElement("li");
        li.textContent = item;
        actionsUl.appendChild(li);
    });

    panel.scrollIntoView({ behavior: "smooth" });
}

async function applyAiBudget() {
    if (!currentPlan) return;
    const categoryLimits = {};
    Object.entries(currentPlan.category_budgets || {}).forEach(([cat, info]) => {
        categoryLimits[cat] = Number(info.amount || 0);
    });
    try {
        const res = await apiRequest("/api/smart/apply-budget", {
            method: "POST",
            body: JSON.stringify({
                month: currentTargetMonth,
                total_budget: Number(currentPlan.total_budget),
                category_limits: categoryLimits
            })
        });
        showToast(res.message);
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function sendCoachMessage(text) {
    if (!hasGroqKey) {
        showToast("Please configure GROQ_API_KEY in .env to chat with Smart Spend.", "error");
        return;
    }

    appendChatBubble("user", text);
    const sendBtn = document.getElementById("coachSendBtn");
    sendBtn.disabled = true;
    const thinkingEl = appendChatBubble("assistant", "Thinking...");

    try {
        const res = await apiRequest("/api/smart/chat", {
            method: "POST",
            body: JSON.stringify({
                message: text,
                history: chatHistory,
                month: currentTargetMonth
            })
        });
        thinkingEl.textContent = res.reply;
        chatHistory.push({ role: "user", content: text });
        chatHistory.push({ role: "assistant", content: res.reply });
    } catch (err) {
        thinkingEl.textContent = `⚠ ${err.message}`;
    } finally {
        sendBtn.disabled = false;
    }
}

function appendChatBubble(role, text) {
    const box = document.getElementById("coachChatBox");
    const wrapper = document.createElement("div");
    wrapper.className = `chat-msg ${role}`;
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble";
    bubble.textContent = text;
    wrapper.appendChild(bubble);
    box.appendChild(wrapper);
    box.scrollTop = box.scrollHeight;
    return bubble;
}
