"""
Модели данных для базы данных
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    user_id: int
    username: Optional[str]
    first_name: Optional[str]
    gender: Optional[str] = None
    height: Optional[int] = None  # в см
    weight: Optional[float] = None  # в кг
    goal: Optional[str] = None  # "lose_weight", "gain_muscle", "maintain"
    restrictions: Optional[str] = None  # физические ограничения/болезни
    is_registered: bool = False
    subscription_active: bool = False
    subscription_expires: Optional[datetime] = None
    registration_date: datetime = None
    last_plan_generated: Optional[datetime] = None


@dataclass
class UserPlan:
    id: Optional[int]
    user_id: int
    plan_type: str  # "nutrition", "workout"
    plan_data: str  # JSON строка с планом
    workout_type: Optional[str] = None  # "home", "gym", "combined"
    food_dislikes: Optional[str] = None
    created_at: datetime = None
    is_active: bool = True
