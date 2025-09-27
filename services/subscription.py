"""
Управление подписками и тарификацией
"""

from datetime import datetime, timedelta
from typing import Optional, Tuple
from database.models import User
from database.database import db_manager
from bot.config import SUBSCRIPTION_PRICE_STARS, FREE_TRIAL_DAYS


class SubscriptionManager:
    def __init__(self):
        self.subscription_price = SUBSCRIPTION_PRICE_STARS
        self.free_trial_days = FREE_TRIAL_DAYS

    async def check_user_access(self, user_id: int) -> Tuple[bool, str]:
        """
        Проверить доступ пользователя к премиум функциям
        Возвращает (has_access, reason)
        """
        user = await db_manager.get_user(user_id)
        if not user:
            return False, "user_not_found"

        # Проверяем активную подписку
        if await db_manager.check_subscription(user_id):
            return True, "subscription_active"

        # Проверяем бесплатный период
        if await db_manager.can_use_free_trial(user_id):
            return True, "free_trial"

        return False, "no_access"

    async def get_subscription_status(self, user_id: int) -> dict:
        """Получить статус подписки пользователя"""
        user = await db_manager.get_user(user_id)
        if not user:
            return {"status": "unknown", "message": "Пользователь не найден"}

        # Активная подписка
        if user.subscription_active and user.subscription_expires:
            if user.subscription_expires > datetime.now():
                days_left = (user.subscription_expires - datetime.now()).days
                return {
                    "status": "active",
                    "expires": user.subscription_expires,
                    "days_left": days_left,
                    "message": f"Премиум подписка активна до {user.subscription_expires.strftime('%d.%m.%Y')}"
                }
            else:
                # Подписка истекла
                await self._deactivate_subscription(user_id)
                return {"status": "expired", "message": "Подписка истекла"}

        # Бесплатный период
        if await db_manager.can_use_free_trial(user_id):
            trial_expires = user.registration_date + timedelta(days=self.free_trial_days)
            days_left = (trial_expires - datetime.now()).days
            return {
                "status": "free_trial",
                "expires": trial_expires,
                "days_left": days_left,
                "message": f"Бесплатный период до {trial_expires.strftime('%d.%m.%Y')} (осталось {days_left} дн.)"
            }

        # Нет доступа
        return {
            "status": "no_access",
            "message": "Для доступа к функциям необходима премиум подписка"
        }

    async def activate_subscription(self, user_id: int, duration_days: int = 30) -> bool:
        """Активировать подписку"""
        try:
            await db_manager.activate_subscription(user_id, duration_days)
            return True
        except Exception as e:
            print(f"Ошибка активации подписки: {e}")
            return False

    async def _deactivate_subscription(self, user_id: int):
        """Деактивировать подписку (внутренний метод)"""
        user = await db_manager.get_user(user_id)
        if user:
            user.subscription_active = False
            await db_manager.update_user(user)

    def get_subscription_info_text(self, user_status: dict) -> str:
        """Получить текст с информацией о подписке"""
        base_info = """💎 **Тарифные планы:**

🆓 **Бесплатный период (7 дней):**
• Доступ к персональным планам питания и тренировок
• Генерация планов один раз

⭐ **Премиум подписка (100 звезд/месяц):**
• Неограниченный доступ ко всем функциям
• Обновление планов в любое время
• Отслеживание прогресса
• Приоритетная поддержка

"""
        
        status = user_status.get("status", "unknown")
        
        if status == "active":
            current_status = f"✅ **Ваш статус:** Премиум подписка активна\n📅 Действует до: {user_status['expires'].strftime('%d.%m.%Y')}"
        elif status == "free_trial":
            current_status = f"🆓 **Ваш статус:** Бесплатный период\n📅 Истекает: {user_status['expires'].strftime('%d.%m.%Y')}\n⏰ Осталось дней: {user_status['days_left']}"
        elif status == "expired":
            current_status = "⏰ **Ваш статус:** Подписка истекла"
        else:
            current_status = "❌ **Ваш статус:** Нет активной подписки"

        return base_info + current_status

    async def can_generate_plan(self, user_id: int) -> Tuple[bool, str]:
        """Проверить можно ли генерировать план"""
        has_access, reason = await self.check_user_access(user_id)
        
        if not has_access:
            if reason == "no_access":
                return False, "Бесплатный период истек. Оформите премиум подписку для продолжения."
            else:
                return False, "Ошибка проверки доступа."

        return True, "OK"

    async def can_regenerate_plan(self, user_id: int) -> Tuple[bool, str]:
        """Проверить можно ли пересоздавать план"""
        has_access, reason = await self.check_user_access(user_id)
        
        if not has_access:
            return False, "Для обновления планов необходима премиум подписка."

        # Для бесплатного периода ограничиваем частоту генерации
        if reason == "free_trial":
            user = await db_manager.get_user(user_id)
            if user and user.last_plan_generated:
                time_since_last = datetime.now() - user.last_plan_generated
                if time_since_last.total_seconds() < 3600:  # Час с последней генерации
                    minutes_left = 60 - int(time_since_last.total_seconds() / 60)
                    return False, f"В бесплатном периоде можно обновлять планы раз в час. Попробуйте через {minutes_left} минут."

        return True, "OK"

    def get_payment_keyboard_data(self) -> dict:
        """Получить данные для клавиатуры оплаты"""
        return {
            "price": self.subscription_price,
            "currency": "XTR",  # Telegram Stars
            "title": "Премиум подписка на месяц",
            "description": "Неограниченный доступ ко всем функциям фитнес-бота"
        }


# Глобальный экземпляр менеджера подписок
subscription_manager = SubscriptionManager()
