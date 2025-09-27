"""
Генератор персональных планов
"""

import json
from datetime import datetime
from typing import Optional, Dict, Any
from .gigachat import gigachat_client
from database.models import User, UserPlan


class PlanGenerator:
    def __init__(self):
        self.gigachat = gigachat_client

    async def generate_nutrition_plan(self, user: User, food_dislikes: str = "") -> Optional[UserPlan]:
        """Генерация плана питания"""
        user_profile = {
            'gender': user.gender,
            'height': user.height,
            'weight': user.weight,
            'goal': user.goal,
            'restrictions': user.restrictions
        }
        
        plan_text = await self.gigachat.generate_nutrition_plan(user_profile, food_dislikes)
        
        if not plan_text:
            return None
        
        # Создаем структуру плана
        plan_data = {
            'type': 'nutrition',
            'generated_at': datetime.now().isoformat(),
            'user_profile': user_profile,
            'food_dislikes': food_dislikes,
            'plan_text': plan_text,
            'calories_target': self._calculate_calories_target(user),
            'recommendations': self._get_nutrition_recommendations(user)
        }
        
        return UserPlan(
            id=None,
            user_id=user.user_id,
            plan_type='nutrition',
            plan_data=json.dumps(plan_data, ensure_ascii=False),
            workout_type=None,
            food_dislikes=food_dislikes,
            created_at=datetime.now(),
            is_active=True
        )

    async def generate_workout_plan(self, user: User, workout_type: str) -> Optional[UserPlan]:
        """Генерация плана тренировок"""
        user_profile = {
            'gender': user.gender,
            'height': user.height,
            'weight': user.weight,
            'goal': user.goal,
            'restrictions': user.restrictions
        }
        
        plan_text = await self.gigachat.generate_workout_plan(user_profile, workout_type)
        
        if not plan_text:
            return None
        
        # Создаем структуру плана
        plan_data = {
            'type': 'workout',
            'generated_at': datetime.now().isoformat(),
            'user_profile': user_profile,
            'workout_type': workout_type,
            'plan_text': plan_text,
            'safety_notes': self._get_safety_notes(user),
            'recommendations': self._get_workout_recommendations(user, workout_type)
        }
        
        return UserPlan(
            id=None,
            user_id=user.user_id,
            plan_type='workout',
            plan_data=json.dumps(plan_data, ensure_ascii=False),
            workout_type=workout_type,
            food_dislikes=None,
            created_at=datetime.now(),
            is_active=True
        )

    def _calculate_calories_target(self, user: User) -> int:
        """Расчет целевой калорийности"""
        if not all([user.height, user.weight, user.gender]):
            return 2000  # Значение по умолчанию
        
        # Базовый метаболизм по формуле Миффлина-Сан Жеора
        if user.gender == 'male':
            bmr = 10 * user.weight + 6.25 * user.height - 5 * 25 + 5  # Примерный возраст 25
        else:
            bmr = 10 * user.weight + 6.25 * user.height - 5 * 25 - 161
        
        # Учитываем активность и цель
        activity_factor = 1.4  # Умеренная активность
        total_calories = bmr * activity_factor
        
        # Корректируем по цели
        if user.goal == 'lose_weight':
            return int(total_calories * 0.8)  # Дефицит 20%
        elif user.goal == 'gain_muscle':
            return int(total_calories * 1.15)  # Профицит 15%
        else:
            return int(total_calories)

    def _get_nutrition_recommendations(self, user: User) -> list:
        """Получить рекомендации по питанию"""
        recommendations = [
            "Пейте достаточно воды (30-35 мл на кг веса)",
            "Ешьте 4-6 раз в день небольшими порциями",
            "Включайте белок в каждый прием пищи"
        ]
        
        if user.goal == 'lose_weight':
            recommendations.extend([
                "Создавайте небольшой дефицит калорий",
                "Увеличьте потребление овощей и клетчатки",
                "Ограничьте быстрые углеводы"
            ])
        elif user.goal == 'gain_muscle':
            recommendations.extend([
                "Потребляйте 1.6-2.2г белка на кг веса",
                "Не забывайте о сложных углеводах",
                "Ешьте до и после тренировок"
            ])
        
        return recommendations

    def _get_workout_recommendations(self, user: User, workout_type: str) -> list:
        """Получить рекомендации по тренировкам"""
        recommendations = [
            "Начинайте тренировку с разминки",
            "Следите за правильной техникой выполнения",
            "Отдыхайте между тренировками",
            "Прислушивайтесь к своему организму"
        ]
        
        if workout_type == 'home':
            recommendations.append("Обеспечьте достаточно места для упражнений")
        elif workout_type == 'gym':
            recommendations.append("Изучите тренажеры перед использованием")
        
        if user.goal == 'lose_weight':
            recommendations.append("Включайте кардио упражнения")
        elif user.goal == 'gain_muscle':
            recommendations.append("Фокусируйтесь на силовых упражнениях")
        
        return recommendations

    def _get_safety_notes(self, user: User) -> list:
        """Получить заметки по безопасности"""
        notes = [
            "При появлении боли немедленно прекратите упражнение",
            "Увеличивайте нагрузку постепенно",
            "При плохом самочувствии отложите тренировку"
        ]
        
        if user.restrictions and user.restrictions.lower() not in ['нет', 'нету', 'отсутствуют']:
            notes.insert(0, f"ВАЖНО: Учитывайте ваши ограничения - {user.restrictions}")
        
        return notes

    @staticmethod
    def format_plan_for_display(plan: UserPlan) -> str:
        """Форматировать план для отображения пользователю"""
        try:
            plan_data = json.loads(plan.plan_data)
            plan_text = plan_data.get('plan_text', 'План не найден')
            
            # Добавляем заголовок
            if plan.plan_type == 'nutrition':
                header = "🍽️ **Ваш план питания**\n\n"
                
                # Добавляем целевую калорийность
                calories = plan_data.get('calories_target')
                if calories:
                    header += f"🎯 Целевая калорийность: {calories} ккал/день\n\n"
                    
            else:  # workout
                header = "💪 **Ваш план тренировок**\n\n"
                
                # Добавляем тип тренировок
                workout_type_map = {
                    'home': '🏠 Домашние тренировки',
                    'gym': '🏋️ Тренировки в зале',
                    'combined': '🔄 Комбинированные тренировки'
                }
                workout_label = workout_type_map.get(plan.workout_type, '')
                if workout_label:
                    header += f"📍 Тип: {workout_label}\n\n"
            
            # Добавляем основной текст плана
            formatted_text = header + plan_text
            
            # Добавляем рекомендации
            recommendations = plan_data.get('recommendations', [])
            if recommendations:
                formatted_text += "\n\n📋 **Рекомендации:**\n"
                for i, rec in enumerate(recommendations, 1):
                    formatted_text += f"{i}. {rec}\n"
            
            # Добавляем заметки по безопасности для тренировок
            if plan.plan_type == 'workout':
                safety_notes = plan_data.get('safety_notes', [])
                if safety_notes:
                    formatted_text += "\n\n⚠️ **Безопасность:**\n"
                    for note in safety_notes:
                        formatted_text += f"• {note}\n"
            
            # Добавляем дату создания
            created_date = plan.created_at.strftime('%d.%m.%Y %H:%M')
            formatted_text += f"\n📅 Создан: {created_date}"
            
            return formatted_text
            
        except Exception as e:
            print(f"Ошибка форматирования плана: {e}")
            return "❌ Ошибка отображения плана"


# Глобальный экземпляр генератора
plan_generator = PlanGenerator()
