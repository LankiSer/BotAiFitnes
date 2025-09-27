"""
Обработчики планов питания и тренировок
"""

from datetime import datetime
from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from database.database import db_manager
from bot.states import PlanGenerationStates
from utils.keyboards import (
    get_plans_menu_keyboard, 
    get_workout_type_keyboard, 
    get_main_menu_keyboard,
    get_back_keyboard
)
from utils.messages import Messages
from services.plan_generator import plan_generator
from services.subscription import subscription_manager

router = Router()


@router.callback_query(F.data == "plans")
async def show_plans_menu(callback: CallbackQuery):
    """Показать меню планов"""
    # Проверяем доступ пользователя
    has_access, reason = await subscription_manager.check_user_access(callback.from_user.id)
    
    if not has_access:
        status = await subscription_manager.get_subscription_status(callback.from_user.id)
        await callback.message.edit_text(
            Messages.NO_ACCESS + "\n\n" + subscription_manager.get_subscription_info_text(status),
            reply_markup=get_back_keyboard(),
            parse_mode='Markdown'
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        "📋 **Планы развития**\n\nВыберите что хотите посмотреть или создать:",
        reply_markup=get_plans_menu_keyboard(),
        parse_mode='Markdown'
    )
    await callback.answer()


@router.callback_query(F.data == "plan_nutrition")
async def show_nutrition_plan(callback: CallbackQuery):
    """Показать план питания"""
    # Получаем последний план питания пользователя
    plans = await db_manager.get_user_plans(callback.from_user.id, "nutrition")
    
    if plans:
        # Показываем последний план
        latest_plan = plans[0]
        plan_text = plan_generator.format_plan_for_display(latest_plan)
        
        # Разбиваем длинное сообщение если нужно
        if len(plan_text) > 4000:
            # Отправляем по частям
            parts = [plan_text[i:i+4000] for i in range(0, len(plan_text), 4000)]
            for i, part in enumerate(parts):
                if i == len(parts) - 1:  # Последняя часть
                    await callback.message.answer(part, reply_markup=get_plans_menu_keyboard())
                else:
                    await callback.message.answer(part)
        else:
            await callback.message.edit_text(
                plan_text,
                reply_markup=get_plans_menu_keyboard(),
                parse_mode='Markdown'
            )
    else:
        await callback.message.edit_text(
            "🍽️ У вас пока нет плана питания.\n\nДля создания плана нажмите 'Обновить планы'",
            reply_markup=get_plans_menu_keyboard()
        )
    
    await callback.answer()


@router.callback_query(F.data == "plan_workout")
async def show_workout_plan(callback: CallbackQuery):
    """Показать план тренировок"""
    # Получаем последний план тренировок пользователя
    plans = await db_manager.get_user_plans(callback.from_user.id, "workout")
    
    if plans:
        # Показываем последний план
        latest_plan = plans[0]
        plan_text = plan_generator.format_plan_for_display(latest_plan)
        
        # Разбиваем длинное сообщение если нужно
        if len(plan_text) > 4000:
            # Отправляем по частям
            parts = [plan_text[i:i+4000] for i in range(0, len(plan_text), 4000)]
            for i, part in enumerate(parts):
                if i == len(parts) - 1:  # Последняя часть
                    await callback.message.answer(part, reply_markup=get_plans_menu_keyboard())
                else:
                    await callback.message.answer(part)
        else:
            await callback.message.edit_text(
                plan_text,
                reply_markup=get_plans_menu_keyboard(),
                parse_mode='Markdown'
            )
    else:
        await callback.message.edit_text(
            "💪 У вас пока нет плана тренировок.\n\nДля создания плана нажмите 'Обновить планы'",
            reply_markup=get_plans_menu_keyboard()
        )
    
    await callback.answer()


@router.callback_query(F.data == "regenerate_plans")
async def start_plan_generation(callback: CallbackQuery, state: FSMContext):
    """Начать генерацию новых планов"""
    # Проверяем возможность пересоздания планов
    can_regenerate, reason = await subscription_manager.can_regenerate_plan(callback.from_user.id)
    
    if not can_regenerate:
        await callback.answer(reason, show_alert=True)
        return
    
    # Проверяем что пользователь зарегистрирован
    user = await db_manager.get_user(callback.from_user.id)
    if not user or not user.is_registered:
        await callback.message.edit_text(
            "❌ Для генерации планов нужно завершить регистрацию. Напишите /start",
            reply_markup=get_back_keyboard()
        )
        await callback.answer()
        return
    
    await callback.message.edit_text(
        Messages.CHOOSE_WORKOUT_TYPE,
        reply_markup=get_workout_type_keyboard(),
        parse_mode='Markdown'
    )
    await state.set_state(PlanGenerationStates.waiting_for_workout_type)
    await callback.answer()


@router.callback_query(F.data.startswith("workout_"), PlanGenerationStates.waiting_for_workout_type)
async def process_workout_type(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора типа тренировок"""
    workout_type = callback.data.split("_")[1]
    
    await state.update_data(workout_type=workout_type)
    
    await callback.message.edit_text(Messages.ASK_FOOD_DISLIKES)
    await state.set_state(PlanGenerationStates.waiting_for_food_dislikes)
    await callback.answer()


@router.message(PlanGenerationStates.waiting_for_food_dislikes)
async def process_food_dislikes(message: Message, state: FSMContext):
    """Обработка списка нелюбимых продуктов"""
    food_dislikes = message.text.strip()
    
    # Нормализуем ответ "нет"
    if food_dislikes.lower() in ['нет', 'нету', 'отсутствуют', 'no']:
        food_dislikes = ""
    
    await state.update_data(food_dislikes=food_dislikes)
    
    # Показываем подтверждение
    data = await state.get_data()
    workout_type_names = {
        'home': 'Домашние тренировки',
        'gym': 'Тренировки в зале',
        'combined': 'Комбинированные тренировки'
    }
    
    confirmation_text = f"""
✅ **Подтвердите генерацию планов:**

🏋️ Тип тренировок: {workout_type_names.get(data['workout_type'], data['workout_type'])}
🚫 Исключить из питания: {food_dislikes if food_dislikes else 'Ничего'}

⏳ Генерация займет около минуты. Продолжить?
"""
    
    from utils.keyboards import InlineKeyboardMarkup, InlineKeyboardButton
    confirm_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Да, генерировать", callback_data="confirm_generation")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_generation")]
    ])
    
    await message.answer(
        confirmation_text,
        reply_markup=confirm_keyboard,
        parse_mode='Markdown'
    )
    await state.set_state(PlanGenerationStates.waiting_for_confirmation)


@router.callback_query(F.data == "confirm_generation", PlanGenerationStates.waiting_for_confirmation)
async def generate_plans(callback: CallbackQuery, state: FSMContext):
    """Генерация планов"""
    data = await state.get_data()
    workout_type = data['workout_type']
    food_dislikes = data['food_dislikes']
    
    user = await db_manager.get_user(callback.from_user.id)
    if not user:
        await callback.message.edit_text("❌ Ошибка: пользователь не найден")
        await state.clear()
        return
    
    # Показываем сообщение о генерации
    await callback.message.edit_text(Messages.PLAN_GENERATING)
    
    try:
        # Деактивируем старые планы
        old_plans = await db_manager.get_user_plans(user.user_id)
        for plan in old_plans:
            plan.is_active = False
            # TODO: добавить метод update_plan в db_manager
        
        # Генерируем план питания
        nutrition_plan = await plan_generator.generate_nutrition_plan(user, food_dislikes)
        if nutrition_plan:
            await db_manager.save_user_plan(nutrition_plan)
        
        # Генерируем план тренировок
        workout_plan = await plan_generator.generate_workout_plan(user, workout_type)
        if workout_plan:
            await db_manager.save_user_plan(workout_plan)
        
        # Обновляем время последней генерации
        user.last_plan_generated = datetime.now()
        await db_manager.update_user(user)
        
        if nutrition_plan and workout_plan:
            await callback.message.edit_text(
                "✅ **Планы успешно сгенерированы!**\n\nВы можете посмотреть их в меню ниже:",
                reply_markup=get_plans_menu_keyboard(),
                parse_mode='Markdown'
            )
        else:
            await callback.message.edit_text(
                Messages.PLAN_GENERATION_ERROR,
                reply_markup=get_plans_menu_keyboard()
            )
    
    except Exception as e:
        print(f"Ошибка генерации планов: {e}")
        await callback.message.edit_text(
            Messages.PLAN_GENERATION_ERROR,
            reply_markup=get_plans_menu_keyboard()
        )
    
    await state.clear()
    await callback.answer()


@router.callback_query(F.data == "cancel_generation", PlanGenerationStates.waiting_for_confirmation)
async def cancel_generation(callback: CallbackQuery, state: FSMContext):
    """Отмена генерации планов"""
    await callback.message.edit_text(
        "❌ Генерация отменена.",
        reply_markup=get_plans_menu_keyboard()
    )
    await state.clear()
    await callback.answer()
