"""
Интеграция с GigaChat API
"""

import json
import requests
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from bot.config import GIGACHAT_CLIENT_ID, GIGACHAT_CLIENT_SECRET


class GigaChatClient:
    def __init__(self):
        self.base_url = "https://gigachat.devices.sberbank.ru/api/v1"
        self.client_id = GIGACHAT_CLIENT_ID
        self.client_secret = GIGACHAT_CLIENT_SECRET
        self.access_token = None
        self.token_expires = None

    async def get_access_token(self) -> str:
        """Получить или обновить токен доступа"""
        if self.access_token and self.token_expires and datetime.now() < self.token_expires:
            return self.access_token

        # Получаем новый токен
        token_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
            'RqUID': str(uuid.uuid4())
        }
        
        data = {
            'scope': 'GIGACHAT_API_PERS'
        }
        
        try:
            response = requests.post(
                token_url,
                headers=headers,
                data=data,
                auth=(self.client_id, self.client_secret),
                verify=False  # Временно отключаем проверку SSL
            )
            
            if response.status_code == 200:
                token_data = response.json()
                self.access_token = token_data['access_token']
                # Токен действует 30 минут
                self.token_expires = datetime.now() + timedelta(minutes=29)
                return self.access_token
            else:
                print(f"Ошибка получения токена: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"Ошибка при запросе токена: {e}")
            return None

    async def generate_text(self, prompt: str, temperature: float = 0.7) -> Optional[str]:
        """Генерация текста через GigaChat"""
        token = await self.get_access_token()
        if not token:
            return None

        url = f"{self.base_url}/chat/completions"
        
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Authorization': f'Bearer {token}'
        }
        
        payload = {
            "model": "GigaChat:latest",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": temperature,
            "max_tokens": 2000
        }
        
        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                verify=False
            )
            
            if response.status_code == 200:
                data = response.json()
                return data['choices'][0]['message']['content']
            else:
                print(f"Ошибка генерации текста: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            print(f"Ошибка при запросе к GigaChat: {e}")
            return None

    async def generate_nutrition_plan(self, user_profile: Dict[str, Any], food_dislikes: str = "") -> Optional[str]:
        """Генерация плана питания"""
        goal_map = {
            "lose_weight": "похудения",
            "gain_muscle": "набора мышечной массы",
            "maintain": "поддержания текущего веса"
        }
        
        goal_text = goal_map.get(user_profile.get('goal', ''), 'общего здоровья')
        
        restrictions_text = ""
        if user_profile.get('restrictions') and user_profile['restrictions'].lower() not in ['нет', 'нету', 'отсутствуют']:
            restrictions_text = f"Учти медицинские ограничения: {user_profile['restrictions']}"
        
        dislikes_text = ""
        if food_dislikes and food_dislikes.lower() not in ['нет', 'нету', 'отсутствуют']:
            dislikes_text = f"Исключи из плана: {food_dislikes}"
        
        prompt = f"""
Составь детальный план питания для {user_profile.get('gender', 'человека')} на неделю.
Параметры:
- Рост: {user_profile.get('height', 'не указан')} см
- Вес: {user_profile.get('weight', 'не указан')} кг
- Цель: {goal_text}
{restrictions_text}
{dislikes_text}

Требования к плану:
1. Разбей план по дням недели (понедельник-воскресенье)
2. Для каждого дня укажи:
   - Завтрак, обед, ужин и 2 перекуса
   - Примерное время приема пищи
   - Размеры порций
3. Укажи примерную калорийность каждого приема пищи
4. Добавь общие рекомендации по питанию
5. Дай советы по питьевому режиму

Оформи план структурированно и читабельно.
"""
        
        return await self.generate_text(prompt)

    async def generate_workout_plan(self, user_profile: Dict[str, Any], workout_type: str) -> Optional[str]:
        """Генерация плана тренировок"""
        goal_map = {
            "lose_weight": "сжигания жира и похудения",
            "gain_muscle": "набора мышечной массы",
            "maintain": "поддержания формы"
        }
        
        workout_type_map = {
            "home": "домашних тренировок без оборудования",
            "gym": "тренировок в тренажерном зале",
            "combined": "комбинированных тренировок (дома и в зале)"
        }
        
        goal_text = goal_map.get(user_profile.get('goal', ''), 'общего фитнеса')
        workout_text = workout_type_map.get(workout_type, 'общих тренировок')
        
        restrictions_text = ""
        if user_profile.get('restrictions') and user_profile['restrictions'].lower() not in ['нет', 'нету', 'отсутствуют']:
            restrictions_text = f"ВАЖНО! Учти ограничения: {user_profile['restrictions']}. Исключи упражнения, которые могут навредить."
        
        prompt = f"""
Составь детальный план тренировок для {user_profile.get('gender', 'человека')} на неделю.
Параметры:
- Рост: {user_profile.get('height', 'не указан')} см
- Вес: {user_profile.get('weight', 'не указан')} кг
- Цель: {goal_text}
- Тип тренировок: {workout_text}
{restrictions_text}

Требования к плану:
1. Разбей план по дням недели с указанием дней отдыха
2. Для каждого тренировочного дня укажи:
   - Название тренировки (например, "День ног", "Кардио")
   - Разминку (5-10 минут)
   - Основные упражнения с количеством подходов и повторений
   - Заминку и растяжку
   - Примерную продолжительность тренировки
3. Для каждого упражнения дай краткое описание техники выполнения
4. Укажи уровень нагрузки (легкая/средняя/интенсивная)
5. Добавь общие рекомендации по тренировкам

Оформи план структурированно и читабельно. Все упражнения должны быть безопасными!
"""
        
        return await self.generate_text(prompt)


# Глобальный экземпляр клиента
gigachat_client = GigaChatClient()
