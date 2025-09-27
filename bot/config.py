"""
Конфигурация бота
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot
BOT_TOKEN = os.getenv('BOT_TOKEN')

# GigaChat
GIGACHAT_API_KEY = os.getenv('GIGACHAT_API_KEY')
GIGACHAT_CLIENT_ID = os.getenv('GIGACHAT_CLIENT_ID')
GIGACHAT_CLIENT_SECRET = os.getenv('GIGACHAT_CLIENT_SECRET')

# Database
DATABASE_PATH = os.getenv('DATABASE_PATH', 'fitness_bot.db')

# Subscription
SUBSCRIPTION_PRICE_STARS = 100
FREE_TRIAL_DAYS = 7

# Validation
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN environment variable is required")
