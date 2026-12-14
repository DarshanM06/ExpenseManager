from pydantic import BaseModel, Field, ConfigDict
from datetime import date
from typing import Optional, Dict, List, Any


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    email: str = Field(min_length=5, max_length=120)
    full_name: str = Field(min_length=2, max_length=80)
    password: str = Field(min_length=6, max_length=100)


class UserLogin(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class UserProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    email: str = Field(min_length=5, max_length=120)
    monthly_income: float = Field(ge=0)
    savings_goal_pct: float = Field(ge=0, le=90)
    groq_api_key: Optional[str] = None
    groq_model: str = "llama-3.3-70b-versatile"


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=100)


class ExpenseCreate(BaseModel):
    title: str = Field(min_length=1)
    amount: float = Field(gt=0)
    category: str = Field(min_length=1)
    description: Optional[str] = None
    date: date


class ExpenseUpdate(BaseModel):
    title: str = Field(min_length=1)
    amount: float = Field(gt=0)
    category: str = Field(min_length=1)
    description: Optional[str] = None
    date: date


class ExpenseResponse(BaseModel):
    id: int
    title: str
    amount: float
    category: str
    description: Optional[str]
    date: date

    model_config = ConfigDict(from_attributes=True)


class BudgetCreate(BaseModel):
    month: str
    amount: float = Field(gt=0)
    category_limits: Optional[Dict[str, float]] = None


class BudgetResponse(BaseModel):
    id: int
    month: str
    amount: float

    model_config = ConfigDict(from_attributes=True)


class GroqConfigRequest(BaseModel):
    groq_api_key: str = Field(min_length=5)
    groq_model: str = "llama-3.3-70b-versatile"


class SmartQuestionnaire(BaseModel):
    monthly_income: float = Field(gt=0)
    savings_goal_pct: float = Field(ge=0, le=80)
    primary_goal: str
    fixed_bills: float = Field(ge=0)
    housing_type: str
    dining_frequency: str
    commute_style: str
    shopping_habit: str
    subscriptions_count: int = Field(ge=0, le=50)
    upcoming_notes: Optional[str] = ""
    target_month: Optional[str] = None
    use_ai: bool = True


class SmartChatMessage(BaseModel):
    role: str
    content: str


class SmartChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: List[SmartChatMessage] = []
    month: Optional[str] = None


class ApplySmartBudgetRequest(BaseModel):
    month: str
    total_budget: float = Field(gt=0)
    category_limits: Dict[str, float]
