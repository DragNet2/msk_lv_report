"""
Сервис для отправки уведомлений в Telegram
"""
import telegram
from telegram.constants import ParseMode
import json
from datetime import datetime
from typing import Optional

class TelegramService:
    def __init__(self, bot_token: str, chat_id: str):
        self.bot = telegram.Bot(token=bot_token)
        self.chat_id = chat_id

    async def send_text(self, text: str, disable_notification: bool = False) -> telegram.Message:
        """Отправляет текстовое сообщение в Telegram"""
        return await self.bot.send_message(
            chat_id=self.chat_id,
            text=text,
            parse_mode=ParseMode.HTML,
            disable_notification=disable_notification
        )

    def format_metrics_report(self, msk_metrics: dict, lv_metrics: dict) -> str:
        """Форматирует метрики в красивый отчёт"""
        lines = [
            "📊 <b>Мониторинг PostgreSQL</b>",
            f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "🇷🇺 <b>MSK</b> (Основной сервер)",
            f"├─ 💾 Размер БД: <code>{msk_metrics.get('db_size', 'N/A')}</code>",
            f"├─ 👥 Пользователей: <code>{msk_metrics.get('users_count', 'N/A')}</code>",
            f"├─ 📁 Бэкапы: <code>{msk_metrics.get('backups_size', 'N/A')}</code>",
            f"├─ 📋 Логи БД: <code>{msk_metrics.get('pg_logs_size', 'N/A')}</code>",
            f"└─ 💿 Свободно: <code>{msk_metrics.get('disk_free', 'N/A')}</code>",
            "",
            "🇪🇪 <b>LV</b> (Реплика)",
            f"├─ 💾 Размер БД: <code>{lv_metrics.get('db_size', 'N/A')}</code>",
            f"├─ 👥 Пользователей: <code>{lv_metrics.get('users_count', 'N/A')}</code>",
            f"├─ 📁 Бэкапы: <code>{lv_metrics.get('backups_size', 'N/A')}</code>",
            f"├─ 📋 Логи БД: <code>{lv_metrics.get('pg_logs_size', 'N/A')}</code>",
            f"└─ 💿 Свободно: <code>{lv_metrics.get('disk_free', 'N/A')}</code>",
        ]

        # Добавляем предупреждения если есть
        warnings = []
        if msk_metrics.get('db_size_bytes', 0) > 10 * 1024 * 1024 * 1024:  # > 10 GB
            warnings.append("⚠️ БД MSK > 10 GB")
        if lv_metrics.get('db_size_bytes', 0) > 10 * 1024 * 1024 * 1024:  # > 10 GB
            warnings.append("⚠️ БД LV > 10 GB")

        if warnings:
            lines.append("")
            lines.extend(warnings)

        return "\n".join(lines)

    def format_error_report(self, error_message: str, msk_metrics: Optional[dict] = None, lv_metrics: Optional[dict] = None) -> str:
        """Форматирует отчёт об ошибке"""
        lines = [
            "🚨 <b>Ошибка мониторинга!</b>",
            f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"❌ {error_message}",
        ]

        if msk_metrics:
            lines.append("")
            lines.append("📊 <b>MSK (частично):</b>")
            for key, value in msk_metrics.items():
                lines.append(f"├─ {key}: <code>{value}</code>")

        return "\n".join(lines)
