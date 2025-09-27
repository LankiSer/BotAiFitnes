"""
Работа с SQLite базой данных
"""

import aiosqlite
import json
from datetime import datetime, timedelta
from typing import Optional, List
from .models import User, UserPlan
from bot.config import DATABASE_PATH


class DatabaseManager:
    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path

    async def init_db(self):
        """Инициализация базы данных"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT,
                    gender TEXT,
                    height INTEGER,
                    weight REAL,
                    goal TEXT,
                    restrictions TEXT,
                    is_registered BOOLEAN DEFAULT FALSE,
                    subscription_active BOOLEAN DEFAULT FALSE,
                    subscription_expires DATETIME,
                    registration_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_plan_generated DATETIME
                )
            """)
            
            await db.execute("""
                CREATE TABLE IF NOT EXISTS user_plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    plan_type TEXT,
                    plan_data TEXT,
                    workout_type TEXT,
                    food_dislikes TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE,
                    FOREIGN KEY (user_id) REFERENCES users (user_id)
                )
            """)
            
            await db.commit()

    async def get_user(self, user_id: int) -> Optional[User]:
        """Получить пользователя по ID"""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT * FROM users WHERE user_id = ?", (user_id,)
            ) as cursor:
                row = await cursor.fetchone()
                if row:
                    columns = [description[0] for description in cursor.description]
                    user_data = dict(zip(columns, row))
                    
                    # Преобразуем строки datetime обратно в объекты
                    if user_data['registration_date']:
                        user_data['registration_date'] = datetime.fromisoformat(user_data['registration_date'])
                    if user_data['subscription_expires']:
                        user_data['subscription_expires'] = datetime.fromisoformat(user_data['subscription_expires'])
                    if user_data['last_plan_generated']:
                        user_data['last_plan_generated'] = datetime.fromisoformat(user_data['last_plan_generated'])
                    
                    return User(**user_data)
                return None

    async def create_user(self, user_id: int, username: str = None, first_name: str = None) -> User:
        """Создать нового пользователя"""
        now = datetime.now()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """INSERT OR REPLACE INTO users 
                   (user_id, username, first_name, registration_date) 
                   VALUES (?, ?, ?, ?)""",
                (user_id, username, first_name, now.isoformat())
            )
            await db.commit()
        
        return await self.get_user(user_id)

    async def update_user(self, user: User):
        """Обновить данные пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """UPDATE users SET 
                   gender = ?, height = ?, weight = ?, goal = ?, restrictions = ?,
                   is_registered = ?, subscription_active = ?, subscription_expires = ?,
                   last_plan_generated = ?
                   WHERE user_id = ?""",
                (
                    user.gender, user.height, user.weight, user.goal, user.restrictions,
                    user.is_registered, user.subscription_active,
                    user.subscription_expires.isoformat() if user.subscription_expires else None,
                    user.last_plan_generated.isoformat() if user.last_plan_generated else None,
                    user.user_id
                )
            )
            await db.commit()

    async def save_user_plan(self, plan: UserPlan):
        """Сохранить план пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """INSERT INTO user_plans 
                   (user_id, plan_type, plan_data, workout_type, food_dislikes, is_active)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (plan.user_id, plan.plan_type, plan.plan_data, 
                 plan.workout_type, plan.food_dislikes, plan.is_active)
            )
            await db.commit()

    async def get_user_plans(self, user_id: int, plan_type: str = None) -> List[UserPlan]:
        """Получить планы пользователя"""
        async with aiosqlite.connect(self.db_path) as db:
            if plan_type:
                query = "SELECT * FROM user_plans WHERE user_id = ? AND plan_type = ? AND is_active = TRUE ORDER BY created_at DESC"
                params = (user_id, plan_type)
            else:
                query = "SELECT * FROM user_plans WHERE user_id = ? AND is_active = TRUE ORDER BY created_at DESC"
                params = (user_id,)
            
            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                columns = [description[0] for description in cursor.description]
                
                plans = []
                for row in rows:
                    plan_data = dict(zip(columns, row))
                    if plan_data['created_at']:
                        plan_data['created_at'] = datetime.fromisoformat(plan_data['created_at'])
                    plans.append(UserPlan(**plan_data))
                
                return plans

    async def activate_subscription(self, user_id: int, duration_days: int = 30):
        """Активировать подписку пользователя"""
        expires = datetime.now() + timedelta(days=duration_days)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """UPDATE users SET 
                   subscription_active = TRUE, subscription_expires = ?
                   WHERE user_id = ?""",
                (expires.isoformat(), user_id)
            )
            await db.commit()

    async def check_subscription(self, user_id: int) -> bool:
        """Проверить активность подписки"""
        user = await self.get_user(user_id)
        if not user or not user.subscription_active:
            return False
        
        if user.subscription_expires and user.subscription_expires < datetime.now():
            # Деактивировать просроченную подписку
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "UPDATE users SET subscription_active = FALSE WHERE user_id = ?",
                    (user_id,)
                )
                await db.commit()
            return False
        
        return True

    async def can_use_free_trial(self, user_id: int) -> bool:
        """Проверить можно ли использовать бесплатный период"""
        user = await self.get_user(user_id)
        if not user or not user.registration_date:
            return False
        
        trial_expires = user.registration_date + timedelta(days=7)
        return datetime.now() < trial_expires


# Глобальный экземпляр менеджера БД
db_manager = DatabaseManager()
