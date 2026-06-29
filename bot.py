#!/usr/bin/env python3
"""
msk_lv_report_bot - Telegram бот для отправки отчётов по запросу

Запускается на LV, слушает команды в канале и отправляет отчёты.
"""

import os
import subprocess
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Конфигурация
BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8369771647:AAHyS9haEDBtpzjOlAyUWcpar4gbk-trfyg")
SCRIPT_PATH = os.getenv("REPORT_SCRIPT", "/opt/msk_lv_report/scripts/collect_and_notify.sh")

# Разрешённые chat_id (каналы/группы), которым бот отвечает
ALLOWED_CHATS = [
    "-1003811813952",  # Управление MSK и LV
]


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Приветственное сообщение"""
    await update.message.reply_text(
        "👋 <b>Бот отчётов MSK/LV</b>\n\n"
        "Доступные команды:\n"
        "/report - Отправить текущий отчёт\n"
        "/status - Проверить статус репликации",
        parse_mode="HTML"
    )


async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отправляет отчёт"""
    chat_id = str(update.effective_chat.id)

    if chat_id not in ALLOWED_CHATS:
        await update.message.reply_text("⛔ Бот не авторизован для этого чата")
        return

    await update.message.reply_text("⏳ Собираю данные...")

    try:
        result = subprocess.run(
            [SCRIPT_PATH],
            capture_output=True,
            text=True,
            timeout=120
        )

        if result.returncode == 0:
            await update.message.reply_text("✅ Отчёт отправлен!")
        else:
            await update.message.reply_text(f"❌ Ошибка: {result.stderr[:500]}")
    except subprocess.TimeoutExpired:
        await update.message.reply_text("❌ Таймаут выполнения скрипта")
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {str(e)[:500]}")


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Проверяет статус репликации"""
    chat_id = str(update.effective_chat.id)

    if chat_id not in ALLOWED_CHATS:
        await update.message.reply_text("⛔ Бот не авторизован для этого чата")
        return

    try:
        # Быстрая проверка статуса
        result = subprocess.run(
            ["sudo", "-u", "postgres", "psql", "-d", "ukusongs", "-t", "-c",
             "SELECT COUNT(*) FROM pg_stat_replication;"],
            capture_output=True,
            text=True,
            timeout=10
        )

        replication_count = result.stdout.strip() or "0"

        await update.message.reply_text(
            f"📊 <b>Статус репликации</b>\n\n"
            f"Активных подключений: <code>{replication_count}</code>",
            parse_mode="HTML"
        )
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {str(e)[:500]}")


def main():
    """Запуск бота"""
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("report", report))
    app.add_handler(CommandHandler("status", status))

    print("Бот запущен. Ожидание команд...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
