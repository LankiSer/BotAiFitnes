"""
Обработчики управления профилем пользователя
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from database.database import db_manager
from bot.states import ProfileEditStates
from utils.keyboards import get_profile_edit_keyboard, get_main_menu_keyboard, get_gender_keyboard, get_goal_keyboard
from utils.messages import Messages
from utils.validators import validate_height, validate_weight, is_valid_restrictions, sanitize_text

router = Router()


@router.callback_query(F.data == "profile")
async def show_profile(callback: CallbackQuery):
    """Показать профиль пользователя"""
    user = await db_manager.get_user(callback.from_user.id)
    
    if not user or not user.is_registered:
        await callback.message.edit_text(
            "❌ Сначала нужно пройти регистрацию. Напишите /start"
        )
        await callback.answer()
        return
    
    # Форматируем информацию о профиле
    profile_text = Messages.PROFILE_INFO.format(
        gender=Messages.format_gender(user.gender),
        height=user.height or "Не указан",
        weight=user.weight or "Не указан",
        goal=Messages.format_goal(user.goal) if user.goal else "Не указана",
        restrictions=user.restrictions or "Отсутствуют",
        registration_date=user.registration_date.strftime('%d.%m.%Y') if user.registration_date else "Неизвестно",
        subscription_status=Messages.format_subscription_status(
            user.subscription_active, 
            user.subscription_expires
        )
    )
    
    await callback.message.edit_text(
        profile_text,
        reply_markup=get_profile_edit_keyboard(),
        parse_mode='Markdown'
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_"))
async def start_edit_profile(callback: CallbackQuery, state: FSMContext):
    """Начать редактирование поля профиля"""
    field = callback.data.split("_")[1]
    
    await state.update_data(editing_field=field)
    
    if field == "gender":
        await callback.message.edit_text(
            "👤 Выберите ваш пол:",
            reply_markup=get_gender_keyboard()
        )
        # Устанавливаем специальное состояние для обработки выбора пола
        await state.set_state(ProfileEditStates.waiting_for_field_choice)
        
    elif field == "goal":
        await callback.message.edit_text(
            "🎯 Выберите вашу цель:",
            reply_markup=get_goal_keyboard()
        )
        await state.set_state(ProfileEditStates.waiting_for_field_choice)
        
    elif field == "height":
        await callback.message.edit_text(Messages.ENTER_NEW_HEIGHT)
        await state.set_state(ProfileEditStates.waiting_for_new_value)
        
    elif field == "weight":
        await callback.message.edit_text(Messages.ENTER_NEW_WEIGHT)
        await state.set_state(ProfileEditStates.waiting_for_new_value)
        
    elif field == "restrictions":
        await callback.message.edit_text(Messages.ENTER_NEW_RESTRICTIONS)
        await state.set_state(ProfileEditStates.waiting_for_new_value)
    
    await callback.answer()


@router.callback_query(F.data.startswith("gender_"), ProfileEditStates.waiting_for_field_choice)
async def edit_gender(callback: CallbackQuery, state: FSMContext):
    """Обработка изменения пола"""
    gender = callback.data.split("_")[1]
    
    user = await db_manager.get_user(callback.from_user.id)
    if user:
        user.gender = gender
        await db_manager.update_user(user)
    
    await callback.message.edit_text(
        Messages.PROFILE_UPDATED,
        reply_markup=get_main_menu_keyboard()
    )
    await state.clear()
    await callback.answer()


@router.callback_query(F.data.startswith("goal_"), ProfileEditStates.waiting_for_field_choice)
async def edit_goal(callback: CallbackQuery, state: FSMContext):
    """Обработка изменения цели"""
    goal = callback.data.split("_", 1)[1]
    
    user = await db_manager.get_user(callback.from_user.id)
    if user:
        user.goal = goal
        await db_manager.update_user(user)
    
    await callback.message.edit_text(
        Messages.PROFILE_UPDATED,
        reply_markup=get_main_menu_keyboard()
    )
    await state.clear()
    await callback.answer()


@router.message(ProfileEditStates.waiting_for_new_value)
async def process_new_value(message: Message, state: FSMContext):
    """Обработка нового значения для поля профиля"""
    data = await state.get_data()
    field = data.get('editing_field')
    
    user = await db_manager.get_user(message.from_user.id)
    if not user:
        await message.answer("❌ Ошибка: пользователь не найден")
        await state.clear()
        return
    
    success = False
    
    if field == "height":
        is_valid, height = validate_height(message.text)
        if is_valid:
            user.height = height
            success = True
        else:
            await message.answer(Messages.INVALID_HEIGHT)
            return
            
    elif field == "weight":
        is_valid, weight = validate_weight(message.text)
        if is_valid:
            user.weight = weight
            success = True
        else:
            await message.answer(Messages.INVALID_WEIGHT)
            return
            
    elif field == "restrictions":
        restrictions = sanitize_text(message.text)
        if is_valid_restrictions(restrictions):
            # Нормализуем ответ "нет"
            if restrictions.lower() in ['нет', 'нету', 'отсутствуют', 'no']:
                restrictions = None
            user.restrictions = restrictions
            success = True
        else:
            await message.answer("❌ Пожалуйста, опишите ограничения более детально или напишите 'нет'")
            return
    
    if success:
        await db_manager.update_user(user)
        await message.answer(
            Messages.PROFILE_UPDATED,
            reply_markup=get_main_menu_keyboard()
        )
        await state.clear()


@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    
    await callback.message.edit_text(
        "🏠 Главное меню:",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()
