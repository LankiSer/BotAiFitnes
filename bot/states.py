"""
FSM состояния для диалогов
"""

from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    waiting_for_gender = State()
    waiting_for_height = State()
    waiting_for_weight = State()
    waiting_for_goal = State()
    waiting_for_restrictions = State()


class ProfileEditStates(StatesGroup):
    waiting_for_field_choice = State()
    waiting_for_new_value = State()


class PlanGenerationStates(StatesGroup):
    waiting_for_workout_type = State()
    waiting_for_food_dislikes = State()
    waiting_for_confirmation = State()
