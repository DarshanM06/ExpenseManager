# 💰 SpendWise — Smart Expense Manager

SpendWise is a full-stack, multi-page personal finance and expense management web application built with **FastAPI**, **SQLite**, **SQLAlchemy**, **Jinja2**, **Chart.js**, and **Groq AI**.

It combines everyday expense tracking and visual analytics with **Smart Spend** — a pre-budget discovery wizard and AI financial assistant powered by Groq that analyzes your spending habits, detects money leaks, and generates tailored category-by-category budgets.

---

## ✨ Features

- **Authentication (`/login`)**:
  - Account registration and sign-in with PBKDF2-SHA256 password hashing and HTTP-only database-backed session cookies.
  - User-scoped expenses, budgets, and smart profiles.
- **Dashboard (`/dashboard`, `/`)**:
  - Monthly summary cards (Total Expenses, Transaction Count, Monthly Budget, Remaining Balance).
  - Quick-add expense form and recent transactions preview.
- **Transactions (`/transactions`)**:
  - Full CRUD (Add, Edit, Delete) for expenses.
  - Real-time search, month filter, category filter, and one-click **CSV Export**.
- **Analytics (`/analytics`)**:
  - Interactive **Chart.js** Doughnut chart (category split) and Bar chart (daily spending trend).
  - Category-level spending vs. budget limit progress bars.
- **Monthly Budget (`/budget-page`)**:
  - Set overall monthly spending caps with a live usage progress bar.
  - Configure individual budget limits for all 8 categories (`Food`, `Travel`, `Shopping`, `Education`, `Entertainment`, `Bills`, `Health`, `Other`).
- **Smart AI Manager & Smart Spend (`/smart-manager`)**:
  - **3-Step Pre-Budget Discovery Wizard**: Collects monthly income, savings target %, primary financial goal, fixed bills, living arrangement, commute style, dining/shopping habits, subscriptions, and upcoming events.
  - **Budget Blueprint**: Generates a Financial Health Score (0–100), Spending Persona, Money Leak Radar, Action Plan, and per-category budget allocations with **one-click Apply to Month** (includes a rule-based preview when no Groq key is set).
  - **Smart Spend Chatbox**: Interactive assistant grounded in your real expenses, active budgets, and discovery answers.
- **Profile (`/profile`)**:
  - View all-time transaction stats, update name/email/income/savings goal, and change password.

---

## 🛠 Tech Stack

- **Backend**: FastAPI, Starlette, Uvicorn, Pydantic v2
- **Database**: SQLite + SQLAlchemy ORM (with automatic lightweight migrations on startup)
- **Templating & Frontend**: Jinja2, Vanilla JavaScript, CSS3, Chart.js
- **AI Integration**: Groq Chat Completions API (via Python standard library `urllib.request`)
- **Auth**: PBKDF2-SHA256 (`hashlib.pbkdf2_hmac`) + HTTP-only session cookies

---

## 📁 Project Structure

```text
ExpenseManager/
├── main.py                  # FastAPI app, page routes, REST APIs, Smart Spend endpoints
├── config.py                # Zero-dependency .env loader and app configuration
├── auth.py                  # Password hashing and DB-backed session management
├── database.py              # SQLAlchemy engine, session dependency, SQLite migrations
├── models.py                # ORM models (User, UserSession, Expense, Budget, SmartProfile)
├── schemas.py               # Pydantic v2 request/response schemas
├── groq_service.py          # Groq API client, budget planner, rule-based fallback, Smart Spend chat
├── requirements.txt         # Python dependencies
├── .env                     # Environment configuration & credentials (gitignored)
├── .env.example             # Example environment file
├── .gitignore               # Git ignore rules
├── templates/
│   ├── base.html            # Shared sidebar, topbar, and toast layout
│   ├── auth.html            # Login & registration page
│   ├── dashboard.html       # Dashboard overview page
│   ├── transactions.html    # Full transactions management page
│   ├── analytics.html       # Charts & category comparison page
│   ├── budget.html          # Monthly & category budget page
│   ├── smart_manager.html   # Discovery wizard, blueprint & Smart Spend chat
│   └── profile.html         # User profile & password settings
└── static/
    ├── style.css            # Application styling and responsive layout
    ├── common.js            # Shared API helper, formatting, toast notifications, logout
    ├── dashboard.js         # Dashboard logic
    ├── transactions.js      # Transactions CRUD, filtering & CSV export
    ├── analytics.js         # Chart.js visualizations & category bars
    ├── budget.js            # Monthly & category budget controls
    ├── smart_manager.js     # Wizard steps, blueprint rendering & Smart Spend chat
    └── profile.js           # Profile & password form handlers
```

---

## 🚀 Setup & Installation

### 1. Create and activate a virtual environment
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
pip install -r requirements.txt
```

### 3. Configure `.env`
Copy `.env.example` to `.env` (or edit the existing `.env`) and set your values:
```env
DATABASE_URL=sqlite:///./expense_manager.db
APP_SECRET_KEY=replace-with-a-random-secret-key
SESSION_COOKIE_NAME=spendwise_session
SESSION_DURATION_DAYS=14

GROQ_API_URL=https://api.groq.com/openai/v1/chat/completions
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_DEFAULT_MODEL=llama-3.3-70b-versatile
```

> **Note:** If `GROQ_API_KEY` is left empty, the Smart AI Manager still works in **Preview Mode** using a built-in rule-based budget allocator, while setting a valid Groq API key enables full AI-tailored blueprints and the **Smart Spend** chatbox.

---

## ▶ Running the Application

Start the FastAPI development server:
```powershell
.\venv\Scripts\uvicorn.exe main:app --reload
```

Then open your browser and visit:
- **App**: `http://127.0.0.1:8000`
- **API Docs (Swagger UI)**: `http://127.0.0.1:8000/docs`

---

## 🔌 Main API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Create a new user account |
| `POST` | `/api/auth/login` | Sign in and set session cookie |
| `POST` | `/api/auth/logout` | Clear session and sign out |
| `GET` / `PUT` | `/api/profile` | Get or update user profile |
| `POST` | `/api/profile/password` | Change account password |
| `GET` / `POST` | `/expenses` | List or create expenses |
| `PUT` / `DELETE` | `/expenses/{id}` | Update or delete an expense |
| `GET` | `/summary?month=YYYY-MM` | Monthly totals, category & daily breakdowns |
| `GET` / `POST` | `/budget` | Get or save monthly & category budgets |
| `GET` | `/api/smart/state` | Fetch saved wizard state & last blueprint |
| `POST` | `/api/smart/analyze` | Generate Smart Spend budget blueprint |
| `POST` | `/api/smart/apply-budget` | Apply generated limits to a month |
| `POST` | `/api/smart/chat` | Chat with Smart Spend assistant |
