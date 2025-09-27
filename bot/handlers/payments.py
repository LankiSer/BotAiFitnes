"""
Обработчики платежей и управления подпиской
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery, PreCheckoutQuery, Message, LabeledPrice
from aiogram.enums import ContentType

from services.subscription import subscription_manager
from utils.keyboards import get_subscription_keyboard, get_main_menu_keyboard, get_back_keyboard
from bot.config import SUBSCRIPTION_PRICE_STARS

router = Router()


@router.callback_query(F.data == "subscription")
async def show_subscription_info(callback: CallbackQuery):
    """Показать информацию о подписке"""
    user_status = await subscription_manager.get_subscription_status(callback.from_user.id)
    info_text = subscription_manager.get_subscription_info_text(user_status)
    
    await callback.message.edit_text(
        info_text,
        reply_markup=get_subscription_keyboard(),
        parse_mode='Markdown'
    )
    await callback.answer()


@router.callback_query(F.data == "subscription_info")
async def detailed_subscription_info(callback: CallbackQuery):
    """Подробная информация о тарифах"""
    detailed_info = """
💎 **Подробная информация о тарифах:**

🆓 **Бесплатный период:**
• Длительность: 7 дней с момента регистрации
• Доступ к генерации планов питания и тренировок
• Ограничение: только одна генерация планов
• Нет возможности отслеживания прогресса

⭐ **Премиум подписка:**
• Стоимость: 100 звезд в месяц
• Неограниченная генерация и обновление планов
• Персонализированные рекомендации
• Отслеживание прогресса и достижений
• Приоритетная поддержка
• Эксклюзивные функции

💳 **Способы оплаты:**
• Telegram Stars - удобно и безопасно
• Автоматическое продление подписки
• Отмена в любое время

🔒 **Безопасность:**
• Все платежи обрабатываются через Telegram
• Ваши данные полностью защищены
• Возврат средств согласно политике Telegram
"""
    
    await callback.message.edit_text(
        detailed_info,
        reply_markup=get_back_keyboard(),
        parse_mode='Markdown'
    )
    await callback.answer()


@router.callback_query(F.data == "buy_subscription")
async def initiate_payment(callback: CallbackQuery):
    """Инициация платежа за подписку"""
    try:
        # Создаем инвойс для оплаты звездами Telegram
        await callback.bot.send_invoice(
            chat_id=callback.from_user.id,
            title="Премиум подписка GigaBot",
            description="Премиум подписка на 1 месяц - неограниченный доступ ко всем функциям фитнес-бота",
            payload="premium_subscription_1_month",
            provider_token="",  # Пустой для Telegram Stars
            currency="XTR",  # Telegram Stars
            prices=[LabeledPrice(label="Премиум подписка", amount=SUBSCRIPTION_PRICE_STARS)],
            max_tip_amount=0,
            suggested_tip_amounts=[],
            need_name=False,
            need_phone_number=False,
            need_email=False,
            need_shipping_address=False,
            send_phone_number_to_provider=False,
            send_email_to_provider=False,
            is_flexible=False
        )
        
        await callback.answer("💳 Инвойс для оплаты отправлен")
        
    except Exception as e:
        print(f"Ошибка создания инвойса: {e}")
        await callback.answer(
            "❌ Ошибка при создании платежа. Попробуйте позже.", 
            show_alert=True
        )


@router.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    """Обработка предварительной проверки платежа"""
    # Здесь можно добавить дополнительные проверки
    # Например, проверить доступность товара, корректность суммы и т.д.
    
    await pre_checkout_query.answer(ok=True)


@router.message(F.content_type == ContentType.SUCCESSFUL_PAYMENT)
async def process_successful_payment(message: Message):
    """Обработка успешного платежа"""
    payment = message.successful_payment
    
    # Проверяем что это оплата подписки
    if payment.invoice_payload == "premium_subscription_1_month":
        try:
            # Активируем подписку на 30 дней
            success = await subscription_manager.activate_subscription(
                message.from_user.id, 
                duration_days=30
            )
            
            if success:
                await message.answer(
                    "🎉 **Поздравляем!**\n\n"
                    "✅ Премиум подписка успешно активирована на 30 дней!\n\n"
                    "Теперь вам доступны все возможности бота:\n"
                    "• Неограниченная генерация планов\n"
                    "• Обновление планов в любое время\n"
                    "• Отслеживание прогресса\n"
                    "• Приоритетная поддержка\n\n"
                    "Спасибо за покупку! 💎",
                    reply_markup=get_main_menu_keyboard(),
                    parse_mode='Markdown'
                )
            else:
                await message.answer(
                    "❌ Произошла ошибка при активации подписки.\n"
                    "Обратитесь в поддержку, указав ID транзакции: "
                    f"`{payment.telegram_payment_charge_id}`",
                    parse_mode='Markdown'
                )
        
        except Exception as e:
            print(f"Ошибка обработки платежа: {e}")
            await message.answer(
                "❌ Произошла ошибка при обработке платежа.\n"
                "Обратитесь в поддержку.",
                reply_markup=get_main_menu_keyboard()
            )
    else:
        # Неизвестный тип платежа
        await message.answer(
            "❌ Неизвестный тип платежа. Обратитесь в поддержку."
        )


# Дополнительные обработчики для администрирования (опционально)
@router.callback_query(F.data == "check_subscription_status")
async def check_subscription_detailed(callback: CallbackQuery):
    """Детальная проверка статуса подписки"""
    user_status = await subscription_manager.get_subscription_status(callback.from_user.id)
    
    status_details = f"""
📊 **Детальная информация о вашей подписке:**

🔍 Статус: {user_status.get('message', 'Неизвестно')}
📅 Дата проверки: {callback.message.date.strftime('%d.%m.%Y %H:%M')}
👤 User ID: `{callback.from_user.id}`

{subscription_manager.get_subscription_info_text(user_status)}
"""
    
    await callback.message.edit_text(
        status_details,
        reply_markup=get_subscription_keyboard(),
        parse_mode='Markdown'
    )
    await callback.answer()
