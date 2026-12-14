import json
import re
import urllib.error
import urllib.request
from typing import Any, Dict, List

import config

GROQ_API_URL = config.GROQ_API_URL

CATEGORIES = [
    "Food",
    "Travel",
    "Shopping",
    "Education",
    "Entertainment",
    "Bills",
    "Health",
    "Other",
]


def _call_groq_api(
    api_key: str,
    model: str,
    messages: List[Dict[str, str]],
    temperature: float = 0.4,
    max_tokens: int = 1600,
    json_mode: bool = False,
) -> str:
    payload: Dict[str, Any] = {
        "model": model or "llama-3.3-70b-versatile",
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        GROQ_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key.strip()}",
            "Content-Type": "application/json",
            "User-Agent": "SpendWise-ExpenseManager/2.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as exc:
        err_text = exc.read().decode("utf-8", errors="replace")
        try:
            err_json = json.loads(err_text)
            msg = err_json.get("error", {}).get("message", err_text)
        except Exception:
            msg = err_text
        raise RuntimeError(f"Groq API error ({exc.code}): {msg}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Groq API: {exc.reason}") from exc


def test_groq_connection(api_key: str, model: str) -> str:
    reply = _call_groq_api(
        api_key=api_key,
        model=model,
        messages=[
            {"role": "system", "content": "Reply with one short sentence confirming connection."},
            {"role": "user", "content": "Say hello as SpendWise AI CFO."}
        ],
        temperature=0.2,
        max_tokens=60,
        json_mode=False,
    )
    return reply.strip()


def generate_rule_based_fallback(
    questionnaire: Dict[str, Any],
    history_summary: Dict[str, Any]
) -> Dict[str, Any]:
    income = float(questionnaire.get("monthly_income", 0) or 0)
    savings_pct = float(questionnaire.get("savings_goal_pct", 20) or 20)
    fixed_bills = float(questionnaire.get("fixed_bills", 0) or 0)

    savings_target = round(income * (savings_pct / 100.0), 2)
    spendable = max(income - savings_target, 0)

    # Allocate Bills first, then distribute remaining across categories
    bills_budget = round(min(max(fixed_bills, spendable * 0.22), spendable * 0.65), 2)
    rem = max(spendable - bills_budget, 0)

    dining = questionnaire.get("dining_frequency", "Moderate")
    commute = questionnaire.get("commute_style", "Public / Mixed")
    shopping = questionnaire.get("shopping_habit", "Balanced")

    weights = {
        "Food": 0.34 if dining == "Frequent" else (0.28 if dining == "Moderate" else 0.22),
        "Travel": 0.20 if commute == "Cab / Own Vehicle" else 0.12,
        "Shopping": 0.20 if shopping == "Frequent" else (0.14 if shopping == "Balanced" else 0.08),
        "Education": 0.10,
        "Entertainment": 0.10,
        "Health": 0.10,
        "Other": 0.08,
    }
    total_w = sum(weights.values())

    category_budgets = {
        "Bills": {
            "amount": bills_budget,
            "rationale": "Covers your declared fixed commitments, utilities, and recurring bills."
        }
    }
    for cat, w in weights.items():
        amt = round(rem * (w / total_w), 2)
        category_budgets[cat] = {
            "amount": amt,
            "rationale": f"Tailored {round((w / total_w) * 100)}% of flexible spend based on your {cat.lower()} profile."
        }

    health_score = 78 if savings_pct >= 20 else 62
    if fixed_bills > income * 0.55:
        health_score -= 12

    return {
        "mode": "smart_rule_engine",
        "health_score": max(35, min(95, health_score)),
        "persona": {
            "title": "Structured Planner" if savings_pct >= 20 else "Lifestyle Balancer",
            "tagline": f"Targeting {savings_pct:.0f}% savings on ₹{income:,.0f}/month with {questionnaire.get('primary_goal', 'balanced growth')} focus."
        },
        "total_budget": round(spendable, 2),
        "recommended_savings": savings_target,
        "category_budgets": category_budgets,
        "money_leaks": [
            f"You reported {questionnaire.get('subscriptions_count', 0)} active subscriptions — audit unused ones to recover ₹500–₹1,500/month.",
            f"Dining frequency is '{dining}' — batching meal prep 3 days/week can trim Food spend by 15%.",
        ],
        "action_plan": [
            f"Automate ₹{savings_target:,.0f} into savings on salary day before discretionary spending.",
            "Cap weekly impulse shopping by using a 48-hour wishlist rule.",
            "Track every transaction under ₹500 — micro-spends often cause 20% budget drift."
        ],
        "executive_summary": (
            f"Rule-based preview generated (add your Groq API key for deep AI fine-tuning). "
            f"With ₹{income:,.0f} income and a {savings_pct:.0f}% savings goal, your optimal monthly spend limit is ₹{spendable:,.0f}."
        ),
    }


def generate_smart_budget_plan(
    api_key: str,
    model: str,
    questionnaire: Dict[str, Any],
    history_summary: Dict[str, Any],
) -> Dict[str, Any]:
    system_prompt = (
        "You are SpendWise AI CFO — an elite personal finance strategist fine-tuned for behavioral budgeting in INR (₹). "
        "Analyze the user's pre-budget questionnaire AND their actual historical spending data to design a hyper-realistic, "
        "non-generic monthly budget across the exact 8 categories: Food, Travel, Shopping, Education, Entertainment, Bills, Health, Other.\n\n"
        "Respond ONLY with valid JSON matching this exact schema:\n"
        "{\n"
        '  "health_score": <integer 0-100>,\n'
        '  "persona": {"title": "<2-3 word archetype>", "tagline": "<1 sharp sentence>"},\n'
        '  "total_budget": <number: sum of all 8 category budgets>,\n'
        '  "recommended_savings": <number>,\n'
        '  "category_budgets": {\n'
        '    "Food": {"amount": <number>, "rationale": "<specific 1-sentence reason>"},\n'
        '    "Travel": {"amount": <number>, "rationale": "<specific 1-sentence reason>"},\n'
        '    "Shopping": {"amount": <number>, "rationale": "<specific 1-sentence reason>"},\n'
        '    "Education": {"amount": <number>, "rationale": "<specific 1-sentence reason>"},\n'
        '    "Entertainment": {"amount": <number>, "rationale": "<specific 1-sentence reason>"},\n'
        '    "Bills": {"amount": <number>, "rationale": "<specific 1-sentence reason>"},\n'
        '    "Health": {"amount": <number>, "rationale": "<specific 1-sentence reason>"},\n'
        '    "Other": {"amount": <number>, "rationale": "<specific 1-sentence reason>"}\n'
        "  },\n"
        '  "money_leaks": ["<specific leak 1>", "<specific leak 2>", "<specific leak 3>"],\n'
        '  "action_plan": ["<concrete step 1>", "<concrete step 2>", "<concrete step 3>"],\n'
        '  "executive_summary": "<2-3 crisp CFO-style sentences tailored to their numbers and upcoming notes>"\n'
        "}"
    )

    user_prompt = json.dumps({
        "questionnaire": questionnaire,
        "historical_spending_summary": history_summary,
    }, indent=2)

    raw = _call_groq_api(
        api_key=api_key,
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.35,
        max_tokens=1600,
        json_mode=True,
    )

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise RuntimeError("AI returned an unexpected non-JSON response.")
        parsed = json.loads(match.group(0))

    # Normalize category_budgets to ensure all 8 categories exist
    cat_budgets = parsed.get("category_budgets", {})
    normalized_cats: Dict[str, Dict[str, Any]] = {}
    total = 0.0
    for cat in CATEGORIES:
        entry = cat_budgets.get(cat, {})
        amt = float(entry.get("amount", 0) or 0)
        total += amt
        normalized_cats[cat] = {
            "amount": round(amt, 2),
            "rationale": entry.get("rationale", "Allocated based on your profile."),
        }

    parsed["category_budgets"] = normalized_cats
    parsed["total_budget"] = round(float(parsed.get("total_budget") or total), 2)
    parsed["mode"] = "groq_ai"
    return parsed


def chat_with_coach(
    api_key: str,
    model: str,
    user_message: str,
    history: List[Dict[str, str]],
    user_context: Dict[str, Any],
) -> str:
    system_prompt = (
        "You are SpendWise AI Coach — a sharp, encouraging, fine-tuned personal finance advisor speaking to the user in INR (₹). "
        "You have live access to the user's real financial context below. Always reference their actual numbers, categories, and goals "
        "when answering. Keep responses concise, actionable, and formatted cleanly with bullet points when helpful.\n\n"
        f"LIVE USER CONTEXT:\n{json.dumps(user_context, indent=2)}"
    )

    messages = [{"role": "system", "content": system_prompt}]
    for item in history[-10:]:
        role = item.get("role", "user")
        if role in ("user", "assistant"):
            messages.append({"role": role, "content": item.get("content", "")})
    messages.append({"role": "user", "content": user_message})

    return _call_groq_api(
        api_key=api_key,
        model=model,
        messages=messages,
        temperature=0.5,
        max_tokens=900,
        json_mode=False,
    )
