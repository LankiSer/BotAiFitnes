"""
Обработчики команды /start и регистрации
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext

from database.database import db_manager
from bot.states import RegistrationStates
from utils.keyboards import get_main_menu_keyboard, get_gender_keyboard, get_goal_keyboard
from utils.messages import Messages
from utils.validators import validate_height, validate_weight, is_valid_restrictions, sanitize_text

router = Router()


@router.message(CommandStart())
async def start_command(message: Message, state: FSMContext):
    """Обработка команды /start"""
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name

    # Проверяем есть ли пользователь в БД
    user = await db_manager.get_user(user_id)
    
    if user is None:
        # Создаем нового пользователя
        user = await db_manager.create_user(user_id, username, first_name)
    
    if user.is_registered:
        # Пользователь уже зарегистрирован, показываем главное меню
        await message.answer(
            f"👋 Добро пожаловать обратно, {first_name}!\n\nВыберите действие:",
            reply_markup=get_main_menu_keyboard()
        )
    else:
        # Начинаем регистрацию
        await message.answer(Messages.WELCOME)
        await message.answer(
            Messages.START_REGISTRATION,
            reply_markup=get_gender_keyboard()
        )


@router.callback_query(F.data.startswith("gender_"))
async def process_gender(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора пола"""
    gender = callback.data.split("_")[1]
    
    # Сохраняем пол в состоянии
    await state.update_data(gender=gender)
    
    await callback.message.edit_text(Messages.ASK_HEIGHT)
    await state.set_state(RegistrationStates.waiting_for_height)
    
    await callback.answer()


@router.message(RegistrationStates.waiting_for_height)
async def process_height(message: Message, state: FSMContext):
    """Обработка ввода роста"""
    is_valid, height = validate_height(message.text)
    
    if not is_valid:
        await message.answer(Messages.INVALID_HEIGHT)
        return
    
    # Сохраняем рост
    await state.update_data(height=height)
    
    await message.answer(Messages.ASK_WEIGHT)
    await state.set_state(RegistrationStates.waiting_for_weight)


@router.message(RegistrationStates.waiting_for_weight)
async def process_weight(message: Message, state: FSMContext):
    """Обработка ввода веса"""
    is_valid, weight = validate_weight(message.text)
    
    if not is_valid:
        await message.answer(Messages.INVALID_WEIGHT)
        return
    
    # Сохраняем вес
    await state.update_data(weight=weight)
    
    await message.answer(
        Messages.ASK_GOAL,
        reply_markup=get_goal_keyboard()
    )
    await state.set_state(RegistrationStates.waiting_for_goal)


@router.callback_query(F.data.startswith("goal_"))
async def process_goal(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора цели"""
    goal = callback.data.split("_", 1)[1]  # lose_weight, gain_muscle, maintain
    
    # Сохраняем цель
    await state.update_data(goal=goal)
    
    await callback.message.edit_text(Messages.ASK_RESTRICTIONS)
    await state.set_state(RegistrationStates.waiting_for_restrictions)
    
    await callback.answer()


@router.message(RegistrationStates.waiting_for_restrictions)
async def process_restrictions(message: Message, state: FSMContext):
    """Обработка ввода ограничений"""
    restrictions_text = sanitize_text(message.text)
    
    if not is_valid_restrictions(restrictions_text):
        await message.answer("❌ Пожалуйста, опишите ваши ограничения более детально или напишите 'нет'.")
        return
    
    # Нормализуем ответ "нет"
    if restrictions_text.lower() in ['нет', 'нету', 'отсутствуют', 'no']:
        restrictions_text = None
    
    # Получаем все данные из состояния
    data = await state.get_data()
    
    # Обновляем пользователя в БД
    user = await db_manager.get_user(message.from_user.id)
    if user:
        user.gender = data['gender']
        user.height = data['height']
        user.weight = data['weight']
        user.goal = data['goal']
        user.restrictions = restrictions_text
        user.is_registered = True
        
        await db_manager.update_user(user)
    
    # Очищаем состояние
    await state.clear()
    
    # Отправляем сообщение об успешной регистрации
    await message.answer(
        Messages.REGISTRATION_COMPLETE,
        reply_markup=get_main_menu_keyboard()
    )
