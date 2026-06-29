"""
Конфигурация для msk_lv_bot
"""
import os

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8732630325:AAH30buRaYpBykn7b4khTmnNid6ag-yRAtI")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "-1002474493698")  # https://t.me/+Wy6LXSqzv_MyZDMy

# MSK Server (для SSH подключения)
MSK_HOST = os.getenv("MSK_HOST", "195.209.214.24")
MSK_USER = os.getenv("MSK_USER", "ubuntu")
MSK_KEY_PATH = os.getenv("MSK_KEY_PATH", "/Users/bredeshok/Yandex.Disk.localized/TRAE/ukusongs/privatekey-1043538.pem")

# Путь для обмена метриками между серверами
METRICS_SHARE_DIR = "/tmp/msk_lv_metrics"

# LV PostgreSQL
LV_PG_HOST = os.getenv("LV_PG_HOST", "localhost")
LV_PG_PORT = int(os.getenv("LV_PG_PORT", "5432"))
LV_PG_USER = os.getenv("LV_PG_USER", "ukusongs")
LV_PG_PASSWORD = os.getenv("LV_PG_PASSWORD", "ukusongs123")
LV_PG_DATABASE = os.getenv("LV_PG_DATABASE", "ukusongs")

# MSK PostgreSQL (доступ через SSH туннель или напрямую если есть доступ)
MSK_PG_HOST = os.getenv("MSK_PG_HOST", "localhost")
MSK_PG_PORT = int(os.getenv("MSK_PG_PORT", "5432"))
MSK_PG_USER = os.getenv("MSK_PG_USER", "ukusongs")
MSK_PG_PASSWORD = os.getenv("MSK_PG_PASSWORD", "ukusongs123")
MSK_PG_DATABASE = os.getenv("MSK_PG_DATABASE", "ukusongs")
