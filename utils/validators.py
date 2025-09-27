"""
Валидация данных пользователей
"""

import re
from typing import Tuple, Optional


def validate_height(text: str) -> Tuple[bool, Optional[int]]:
    """Валидация роста"""
    try:
        height = int(text)
        if 100 <= height <= 250:
            return True, height
        return False, None
    except (ValueError, TypeError):
        return False, None


def validate_weight(text: str) -> Tuple[bool, Optional[float]]:
    """Валидация веса"""
    try:
        # Заменяем запятую на точку для корректного парсинга
        weight_str = text.replace(',', '.')
        weight = float(weight_str)
        if 30 <= weight <= 300:
            return True, weight
        return False, None
    except (ValueError, TypeError):
        return False, None


def validate_username(username: str) -> bool:
    """Валидация имени пользователя"""
    if not username or len(username) > 100:
        return False
    
    # Проверяем на недопустимые символы
    pattern = re.compile(r'^[a-zA-Zа-яёА-ЯЁ0-9\s_-]+$')
    return bool(pattern.match(username))


def sanitize_text(text: str, max_length: int = 500) -> str:
    """Санитизация текста"""
    if not text:
        return ""
    
    # Удаляем лишние пробелы и переносы строк
    text = re.sub(r'\s+', ' ', text.strip())
    
    # Ограничиваем длину
    if len(text) > max_length:
        text = text[:max_length].rsplit(' ', 1)[0] + '...'
    
    return text


def is_valid_restrictions(text: str) -> bool:
    """Проверка корректности описания ограничений"""
    if not text:
        return True
    
    text = text.lower().strip()
    
    # Если написано "нет", то это валидно
    if text in ['нет', 'no', 'отсутствуют', 'нету']:
        return True
    
    # Минимальная длина для осмысленного описания
    if len(text) < 3:
        return False
    
    # Максимальная длина
    if len(text) > 1000:
        return False
    
    return True
