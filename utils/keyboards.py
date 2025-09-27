"""
Inline клавиатуры для бота
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile")],
        [InlineKeyboardButton(text="📋 План развития", callback_data="plans")],
        [InlineKeyboardButton(text="💎 Подписка", callback_data="subscription")]
    ])


def get_gender_keyboard() -> InlineKeyboardMarkup:
    """Выбор пола"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨 Мужской", callback_data="gender_male")],
        [InlineKeyboardButton(text="👩 Женский", callback_data="gender_female")]
    ])


def get_goal_keyboard() -> InlineKeyboardMarkup:
    """Выбор цели"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📉 Похудение", callback_data="goal_lose_weight")],
        [InlineKeyboardButton(text="💪 Набор массы", callback_data="goal_gain_muscle")],
        [InlineKeyboardButton(text="⚖️ Поддержание веса", callback_data="goal_maintain")]
    ])


def get_profile_edit_keyboard() -> InlineKeyboardMarkup:
    """Редактирование профиля"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Пол", callback_data="edit_gender")],
        [InlineKeyboardButton(text="📏 Рост", callback_data="edit_height")],
        [InlineKeyboardButton(text="⚖️ Вес", callback_data="edit_weight")],
        [InlineKeyboardButton(text="🎯 Цель", callback_data="edit_goal")],
        [InlineKeyboardButton(text="🚫 Ограничения", callback_data="edit_restrictions")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")]
    ])


def get_workout_type_keyboard() -> InlineKeyboardMarkup:
    """Тип тренировок"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Дома", callback_data="workout_home")],
        [InlineKeyboardButton(text="🏋️ В зале", callback_data="workout_gym")],
        [InlineKeyboardButton(text="🔄 Комбинированно", callback_data="workout_combined")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")]
    ])


def get_plans_menu_keyboard() -> InlineKeyboardMarkup:
    """Меню планов"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🍽️ План питания", callback_data="plan_nutrition")],
        [InlineKeyboardButton(text="💪 План тренировок", callback_data="plan_workout")],
        [InlineKeyboardButton(text="🔄 Обновить планы", callback_data="regenerate_plans")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")]
    ])


def get_subscription_keyboard() -> InlineKeyboardMarkup:
    """Управление подпиской"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Купить подписку (100 звезд)", callback_data="buy_subscription")],
        [InlineKeyboardButton(text="ℹ️ Информация о тарифах", callback_data="subscription_info")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")]
    ])


def get_back_keyboard() -> InlineKeyboardMarkup:
    """Кнопка назад"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_menu")]
    ])
