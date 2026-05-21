from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models.enums import Plan


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    plan: Plan
    is_active: bool
    is_admin: bool
    created_at: datetime
    subscription_status: str | None = None
    subscription_cancel_at_period_end: bool = False
    subscription_current_period_end: datetime | None = None
    has_stripe_subscription: bool = False
    trial_ends_at: datetime | None = None
    is_in_trial: bool = False
    trial_days_remaining: int | None = None
    is_trial_ending_soon: bool = False
    effective_plan: Plan | None = None


class UserAdminUpdate(BaseModel):
    """管理者がユーザー属性を変更する時の入力 (プラン変更/有効化など)。"""

    plan: Plan | None = None
    is_active: bool | None = None
    is_admin: bool | None = None


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: UserRead
