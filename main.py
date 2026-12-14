import json
from datetime import date, datetime
from typing import Any, Dict

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

import auth
import config
import groq_service
import models
import schemas
from database import engine, get_db, run_sqlite_migrations

# Migrate existing tables if needed, then create any new tables
run_sqlite_migrations()
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SpendWise — AI Expense Manager",
    description="Multi-page personal finance manager with Groq AI Smart Budgeting",
    version="2.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def _mask_key(key: str | None) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return "*" * len(key)
    return f"{key[:6]}...{key[-4:]}"


def _render_protected(
    request: Request,
    template_name: str,
    active_page: str,
    db: Session,
):
    user = auth.get_user_from_request(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={
            "user": user,
            "active_page": active_page,
            "has_groq_key": bool(user.groq_api_key),
        },
    )


# ==================== PAGE ROUTES ====================


@app.get("/login")
def login_page(request: Request, db: Session = Depends(get_db)):
    user = auth.get_user_from_request(request, db)
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse(request=request, name="auth.html")


@app.get("/")
@app.get("/dashboard")
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    return _render_protected(request, "dashboard.html", "dashboard", db)


@app.get("/transactions")
def transactions_page(request: Request, db: Session = Depends(get_db)):
    return _render_protected(request, "transactions.html", "transactions", db)


@app.get("/analytics")
def analytics_page(request: Request, db: Session = Depends(get_db)):
    return _render_protected(request, "analytics.html", "analytics", db)


@app.get("/budget-page")
def budget_page(request: Request, db: Session = Depends(get_db)):
    return _render_protected(request, "budget.html", "budget", db)


@app.get("/smart-manager")
def smart_manager_page(request: Request, db: Session = Depends(get_db)):
    return _render_protected(request, "smart_manager.html", "smart_manager", db)


@app.get("/profile")
def profile_page(request: Request, db: Session = Depends(get_db)):
    return _render_protected(request, "profile.html", "profile", db)


# ==================== AUTH API ====================


@app.post("/api/auth/register")
def register_user(
    payload: schemas.UserRegister,
    response: Response,
    db: Session = Depends(get_db),
):
    username = payload.username.strip().lower()
    email = payload.email.strip().lower()

    if db.query(models.User).filter(models.User.username == username).first():
        raise HTTPException(status_code=400, detail="Username is already taken.")
    if db.query(models.User).filter(models.User.email == email).first():
        raise HTTPException(status_code=400, detail="Email is already registered.")

    is_first_user = db.query(models.User).count() == 0

    user = models.User(
        username=username,
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=auth.hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Claim any legacy pre-auth records for the first registered user
    if is_first_user:
        db.query(models.Expense).filter(models.Expense.user_id.is_(None)).update(
            {"user_id": user.id}
        )
        db.query(models.Budget).filter(models.Budget.user_id.is_(None)).update(
            {"user_id": user.id}
        )
        db.commit()

    token = auth.create_user_session(db, user.id)
    response.set_cookie(
        key=auth.SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=auth.SESSION_DURATION_DAYS * 86400,
    )
    return {"message": "Account created successfully", "username": user.username}


@app.post("/api/auth/login")
def login_user(
    payload: schemas.UserLogin,
    response: Response,
    db: Session = Depends(get_db),
):
    identifier = payload.username.strip().lower()
    user = (
        db.query(models.User)
        .filter((models.User.username == identifier) | (models.User.email == identifier))
        .first()
    )
    if not user or not auth.verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username/email or password.")

    token = auth.create_user_session(db, user.id)
    response.set_cookie(
        key=auth.SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=auth.SESSION_DURATION_DAYS * 86400,
    )
    return {"message": "Logged in successfully", "username": user.username}


@app.post("/api/auth/logout")
def logout_user(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(auth.SESSION_COOKIE_NAME)
    if token:
        auth.delete_user_session(db, token)
    response.delete_cookie(key=auth.SESSION_COOKIE_NAME)
    return {"message": "Logged out successfully"}


# ==================== PROFILE API ====================


@app.get("/api/profile")
def get_profile(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    expenses = db.query(models.Expense).filter(models.Expense.user_id == current_user.id).all()
    total_spent = round(sum(e.amount for e in expenses), 2)
    return {
        "username": current_user.username,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "monthly_income": current_user.monthly_income or 0,
        "savings_goal_pct": current_user.savings_goal_pct or 20,
        "has_groq_key": bool(current_user.groq_api_key),
        "groq_key_masked": _mask_key(current_user.groq_api_key),
        "groq_model": current_user.groq_model or "llama-3.3-70b-versatile",
        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        "stats": {
            "total_transactions": len(expenses),
            "total_spent_all_time": total_spent,
        },
    }


@app.put("/api/profile")
def update_profile(
    payload: schemas.UserProfileUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    existing_email = (
        db.query(models.User)
        .filter(models.User.email == email, models.User.id != current_user.id)
        .first()
    )
    if existing_email:
        raise HTTPException(status_code=400, detail="Email is already used by another account.")

    current_user.full_name = payload.full_name.strip()
    current_user.email = email
    current_user.monthly_income = payload.monthly_income
    current_user.savings_goal_pct = payload.savings_goal_pct
    current_user.groq_model = payload.groq_model or "llama-3.3-70b-versatile"

    if payload.groq_api_key is not None and payload.groq_api_key.strip():
        current_user.groq_api_key = payload.groq_api_key.strip()

    db.commit()
    db.refresh(current_user)
    return {
        "message": "Profile updated successfully",
        "has_groq_key": bool(current_user.groq_api_key),
        "groq_key_masked": _mask_key(current_user.groq_api_key),
    }


@app.post("/api/profile/password")
def change_password(
    payload: schemas.PasswordChange,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    if not auth.verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.password_hash = auth.hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully"}


# ==================== EXPENSE & BUDGET API ====================


@app.post("/expenses", response_model=schemas.ExpenseResponse)
def add_expense(
    expense: schemas.ExpenseCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    new_expense = models.Expense(**expense.model_dump(), user_id=current_user.id)
    db.add(new_expense)
    db.commit()
    db.refresh(new_expense)
    return new_expense


@app.get("/expenses", response_model=list[schemas.ExpenseResponse])
def get_expenses(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.Expense)
        .filter(models.Expense.user_id == current_user.id)
        .order_by(models.Expense.date.desc(), models.Expense.id.desc())
        .all()
    )


@app.put("/expenses/{expense_id}", response_model=schemas.ExpenseResponse)
def update_expense(
    expense_id: int,
    expense: schemas.ExpenseUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    existing_expense = (
        db.query(models.Expense)
        .filter(models.Expense.id == expense_id, models.Expense.user_id == current_user.id)
        .first()
    )
    if not existing_expense:
        raise HTTPException(status_code=404, detail="Expense not found")

    for key, value in expense.model_dump().items():
        setattr(existing_expense, key, value)

    db.commit()
    db.refresh(existing_expense)
    return existing_expense


@app.delete("/expenses/{expense_id}")
def delete_expense(
    expense_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    expense = (
        db.query(models.Expense)
        .filter(models.Expense.id == expense_id, models.Expense.user_id == current_user.id)
        .first()
    )
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")

    db.delete(expense)
    db.commit()
    return {"message": "Expense deleted successfully"}


def _validate_month(month: str | None) -> str:
    selected_month = month or date.today().strftime("%Y-%m")
    try:
        datetime.strptime(selected_month, "%Y-%m")
    except ValueError:
        raise HTTPException(status_code=400, detail="Month must be in YYYY-MM format")
    return selected_month


@app.get("/summary")
def get_summary(
    month: str = None,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    selected_month = _validate_month(month)
    expenses = (
        db.query(models.Expense)
        .filter(
            models.Expense.user_id == current_user.id,
            func.strftime("%Y-%m", models.Expense.date) == selected_month,
        )
        .all()
    )

    total = sum(item.amount for item in expenses)
    category_data: Dict[str, float] = {}
    daily_data: Dict[str, float] = {}

    for item in expenses:
        category_data[item.category] = round(category_data.get(item.category, 0) + item.amount, 2)
        day_str = item.date.strftime("%Y-%m-%d")
        daily_data[day_str] = round(daily_data.get(day_str, 0) + item.amount, 2)

    return {
        "month": selected_month,
        "total_expenses": round(total, 2),
        "transaction_count": len(expenses),
        "category_breakdown": category_data,
        "daily_breakdown": dict(sorted(daily_data.items())),
    }


@app.post("/budget")
def set_budget(
    budget: schemas.BudgetCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    _validate_month(budget.month)

    existing_budget = (
        db.query(models.Budget)
        .filter(models.Budget.user_id == current_user.id, models.Budget.month == budget.month)
        .first()
    )

    limits_json = json.dumps(budget.category_limits) if budget.category_limits is not None else None

    if existing_budget:
        existing_budget.amount = budget.amount
        if limits_json is not None:
            existing_budget.category_limits = limits_json
    else:
        existing_budget = models.Budget(
            user_id=current_user.id,
            month=budget.month,
            amount=budget.amount,
            category_limits=limits_json,
        )
        db.add(existing_budget)

    db.commit()
    db.refresh(existing_budget)

    return {
        "message": "Budget saved successfully",
        "budget": {
            "month": existing_budget.month,
            "amount": existing_budget.amount,
            "category_limits": json.loads(existing_budget.category_limits)
            if existing_budget.category_limits
            else {},
        },
    }


@app.get("/budget")
def get_budget(
    month: str = None,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    selected_month = _validate_month(month)
    budget = (
        db.query(models.Budget)
        .filter(models.Budget.user_id == current_user.id, models.Budget.month == selected_month)
        .first()
    )

    category_limits = {}
    if budget and budget.category_limits:
        try:
            category_limits = json.loads(budget.category_limits)
        except Exception:
            category_limits = {}

    return {
        "month": selected_month,
        "amount": budget.amount if budget else 0,
        "category_limits": category_limits,
    }


# ==================== SMART MANAGER & GROQ AI API ====================


def _build_user_history_summary(db: Session, user: models.User, target_month: str) -> Dict[str, Any]:
    all_expenses = (
        db.query(models.Expense)
        .filter(models.Expense.user_id == user.id)
        .order_by(models.Expense.date.desc())
        .limit(100)
        .all()
    )
    month_expenses = [e for e in all_expenses if e.date.strftime("%Y-%m") == target_month]

    cat_totals: Dict[str, float] = {}
    for e in month_expenses:
        cat_totals[e.category] = round(cat_totals.get(e.category, 0) + e.amount, 2)

    all_time_cats: Dict[str, float] = {}
    for e in all_expenses:
        all_time_cats[e.category] = round(all_time_cats.get(e.category, 0) + e.amount, 2)

    return {
        "target_month": target_month,
        "current_month_total": round(sum(e.amount for e in month_expenses), 2),
        "current_month_categories": cat_totals,
        "recent_100_transactions_categories": all_time_cats,
        "recent_transactions_sample": [
            {"title": e.title, "amount": e.amount, "category": e.category, "date": str(e.date)}
            for e in all_expenses[:12]
        ],
    }


def _resolve_groq_key() -> str:
    return (config.GROQ_API_KEY or "").strip()


def _resolve_groq_model() -> str:
    return (config.GROQ_DEFAULT_MODEL or "llama-3.3-70b-versatile").strip()


@app.get("/api/smart/state")
def get_smart_state(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    profile = (
        db.query(models.SmartProfile)
        .filter(models.SmartProfile.user_id == current_user.id)
        .first()
    )
    questionnaire = None
    last_plan = None
    if profile:
        if profile.questionnaire_json:
            questionnaire = json.loads(profile.questionnaire_json)
        if profile.last_ai_plan_json:
            last_plan = json.loads(profile.last_ai_plan_json)

    active_key = _resolve_groq_key()
    return {
        "has_groq_key": bool(active_key),
        "groq_model": _resolve_groq_model(),
        "monthly_income": current_user.monthly_income or 0,
        "savings_goal_pct": current_user.savings_goal_pct or 20,
        "questionnaire": questionnaire,
        "last_plan": last_plan,
    }


@app.post("/api/smart/analyze")
def analyze_smart_budget(
    payload: schemas.SmartQuestionnaire,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    target_month = _validate_month(payload.target_month)
    q_dict = payload.model_dump()
    history_summary = _build_user_history_summary(db, current_user, target_month)

    # Sync income & savings goal to user profile
    current_user.monthly_income = payload.monthly_income
    current_user.savings_goal_pct = payload.savings_goal_pct

    active_key = _resolve_groq_key()
    if payload.use_ai and active_key:
        try:
            plan = groq_service.generate_smart_budget_plan(
                api_key=active_key,
                model=_resolve_groq_model(),
                questionnaire=q_dict,
                history_summary=history_summary,
            )
        except RuntimeError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
    else:
        plan = groq_service.generate_rule_based_fallback(q_dict, history_summary)

    smart_profile = (
        db.query(models.SmartProfile)
        .filter(models.SmartProfile.user_id == current_user.id)
        .first()
    )
    if not smart_profile:
        smart_profile = models.SmartProfile(user_id=current_user.id)
        db.add(smart_profile)

    smart_profile.questionnaire_json = json.dumps(q_dict)
    smart_profile.last_ai_plan_json = json.dumps(plan)
    db.commit()

    return {"plan": plan, "target_month": target_month}


@app.post("/api/smart/apply-budget")
def apply_smart_budget(
    payload: schemas.ApplySmartBudgetRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    _validate_month(payload.month)
    existing = (
        db.query(models.Budget)
        .filter(models.Budget.user_id == current_user.id, models.Budget.month == payload.month)
        .first()
    )
    limits_json = json.dumps(payload.category_limits)
    if existing:
        existing.amount = payload.total_budget
        existing.category_limits = limits_json
    else:
        existing = models.Budget(
            user_id=current_user.id,
            month=payload.month,
            amount=payload.total_budget,
            category_limits=limits_json,
        )
        db.add(existing)

    db.commit()
    return {"message": f"AI Budget Plan applied to {payload.month}!"}


@app.post("/api/smart/chat")
def smart_coach_chat(
    payload: schemas.SmartChatRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    active_key = _resolve_groq_key()
    if not active_key:
        raise HTTPException(
            status_code=400,
            detail="Please set GROQ_API_KEY in your .env file to chat with Smart Spend.",
        )

    target_month = _validate_month(payload.month)
    history_summary = _build_user_history_summary(db, current_user, target_month)
    budget = (
        db.query(models.Budget)
        .filter(models.Budget.user_id == current_user.id, models.Budget.month == target_month)
        .first()
    )
    smart_profile = (
        db.query(models.SmartProfile)
        .filter(models.SmartProfile.user_id == current_user.id)
        .first()
    )

    user_context = {
        "user": {
            "name": current_user.full_name,
            "monthly_income": current_user.monthly_income,
            "savings_goal_pct": current_user.savings_goal_pct,
        },
        "active_budget": {
            "month": target_month,
            "total_budget": budget.amount if budget else 0,
            "category_limits": json.loads(budget.category_limits)
            if budget and budget.category_limits
            else {},
        },
        "spending_history": history_summary,
        "questionnaire": json.loads(smart_profile.questionnaire_json)
        if smart_profile and smart_profile.questionnaire_json
        else None,
    }

    try:
        reply = groq_service.chat_with_coach(
            api_key=active_key,
            model=_resolve_groq_model(),
            user_message=payload.message,
            history=[m.model_dump() for m in payload.history],
            user_context=user_context,
        )
        return {"reply": reply}
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc))