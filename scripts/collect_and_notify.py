#!/usr/bin/env python3
"""
Скрипт сбора метрик PostgreSQL для сервера LV.
Забирает метрики с MSK, добавляет свои метрики LV, отправляет отчёт в Telegram.

Запускается по cron или systemd timer.
"""
import json
import os
import subprocess
import psycopg2
from datetime import datetime
from typing import Optional

# Конфигурация (можно переопределить через переменные окружения)
MSK_HOST = os.getenv("MSK_HOST", "195.209.214.24")
MSK_USER = os.getenv("MSK_USER", "ubuntu")
MSK_KEY_PATH = os.getenv("MSK_KEY_PATH", "/Users/bredeshok/Yandex.Disk.localized/TRAE/ukusongs/privatekey-1043538.pem")
MSK_METRICS_PATH = "/tmp/msk_lv_metrics/msk_metrics.json"

LV_PG_HOST = os.getenv("LV_PG_HOST", "localhost")
LV_PG_PORT = int(os.getenv("LV_PG_PORT", "5432"))
LV_PG_USER = os.getenv("LV_PG_USER", "ukusongs")
LV_PG_PASSWORD = os.getenv("LV_PG_PASSWORD", "ukusongs123")
LV_PG_DATABASE = os.getenv("LV_PG_DATABASE", "ukusongs")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8732630325:AAH30buRaYpBykn7b4khTmnNid6ag-yRAtI")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "-1002474493698")

PG_LOG_DIR = "/var/log/postgresql"
BACKUP_DIR = "/var/backups/postgresql"  # На LV бэкапов нет (репликация)

def run_cmd(cmd: list, shell: bool = False, timeout: int = 30) -> str:
    """Выполняет команду и возвращает результат"""
    try:
        result = subprocess.run(
            cmd if shell else cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result.stdout.strip() if result.returncode == 0 else ""
    except Exception as e:
        print(f"Error running command '{cmd}': {e}")
        return ""

def get_msk_metrics() -> dict:
    """Забирает метрики с MSK сервера по SSH"""
    try:
        # Сначала пробуем выполнить скрипт сбора метрик на MSK
        collect_cmd = (
            f"ssh -i {MSK_KEY_PATH} -o StrictHostKeyChecking=no "
            f"{MSK_USER}@{MSK_HOST} 'python3 /opt/msk_lv_bot/scripts/collect_msk_metrics.py'"
        )
        result = run_cmd(collect_cmd, shell=True, timeout=60)

        if result:
            # Пробуем распарсить JSON из вывода
            try:
                # Вывод может содержать как JSON так и логи, ищем JSON
                for line in result.split('\n'):
                    line = line.strip()
                    if line.startswith('{'):
                        return json.loads(line)
            except json.JSONDecodeError:
                pass

        # Если не получилось - забираем уже собранные метрики
        scp_cmd = [
            "scp", "-i", MSK_KEY_PATH,
            "-o", "StrictHostKeyChecking=no",
            f"{MSK_USER}@{MSK_HOST}:{MSK_METRICS_PATH}",
            "/tmp/msk_metrics.json"
        ]
        run_cmd(scp_cmd, timeout=30)

        if os.path.exists("/tmp/msk_metrics.json"):
            with open("/tmp/msk_metrics.json") as f:
                return json.load(f)

        return {"error": "Could not fetch MSK metrics"}
    except Exception as e:
        return {"error": str(e)}

def get_lv_db_size() -> dict:
    """Получает размер базы данных на LV"""
    try:
        conn = psycopg2.connect(
            host=LV_PG_HOST,
            port=LV_PG_PORT,
            user=LV_PG_USER,
            password=LV_PG_PASSWORD,
            database=LV_PG_DATABASE
        )
        cur = conn.cursor()
        cur.execute("SELECT pg_size_pretty(pg_database_size('ukusongs'));")
        db_size = cur.fetchone()[0]

        cur.execute("SELECT pg_database_size('ukusongs');")
        db_size_bytes = cur.fetchone()[0]

        cur.close()
        conn.close()

        return {"db_size": db_size, "db_size_bytes": db_size_bytes}
    except Exception as e:
        return {"db_size": f"Error: {e}", "db_size_bytes": 0}

def get_lv_users_count() -> dict:
    """Получает количество пользователей в базе (не системных)"""
    try:
        conn = psycopg2.connect(
            host=LV_PG_HOST,
            port=LV_PG_PORT,
            user=LV_PG_USER,
            password=LV_PG_PASSWORD,
            database=LV_PG_DATABASE
        )
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM pg_user WHERE usename != 'postgres';")
        users_count = cur.fetchone()[0]
        cur.close()
        conn.close()
        return {"users_count": str(users_count)}
    except Exception as e:
        return {"users_count": f"Error: {e}"}

def get_backups_size() -> str:
    """Получает размер папки с бэкапами (на LV их нет)"""
    return "N/A (репликация)"

def get_pg_logs_size() -> str:
    """Получает размер логов PostgreSQL"""
    try:
        if os.path.exists(PG_LOG_DIR):
            result = run_cmd(f"du -sh {PG_LOG_DIR}", shell=True)
            if result:
                return result.split()[0] if result.split() else "unknown"
        return "No logs dir"
    except Exception as e:
        return f"Error: {e}"

def get_disk_free() -> str:
    """Получает свободное место на диске"""
    try:
        result = run_cmd("df -h / | tail -1", shell=True)
        if result:
            parts = result.split()
            if len(parts) >= 4:
                return parts[3]
        return "unknown"
    except Exception as e:
        return f"Error: {e}"

def collect_lv_metrics() -> dict:
    """Собирает метрики LV"""
    metrics = {}

    # Размер БД
    metrics.update(get_lv_db_size())

    # Количество пользователей
    metrics.update(get_lv_users_count())

    # Бэкапы (на LV нет)
    metrics["backups_size"] = get_backups_size()

    # Размер логов
    metrics["pg_logs_size"] = get_pg_logs_size()

    # Свободное место
    metrics["disk_free"] = get_disk_free()

    # Время сбора
    metrics["collected_at"] = datetime.now().isoformat()
    metrics["server"] = "LV"

    return metrics

def send_telegram_message(text: str) -> bool:
    """Отправляет сообщение в Telegram"""
    try:
        import telegram
        bot = telegram.Bot(token=TELEGRAM_BOT_TOKEN)
        import asyncio

        async def send():
            await bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=text,
                parse_mode="HTML"
            )

        asyncio.run(send())
        return True
    except Exception as e:
        print(f"Error sending Telegram message: {e}")
        return False

def format_report(msk_metrics: dict, lv_metrics: dict) -> str:
    """Форматирует отчёт"""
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

    # Проверяем пороговые значения и добавляем предупреждения
    warnings = []

    msk_db_bytes = msk_metrics.get('db_size_bytes', 0)
    lv_db_bytes = lv_metrics.get('db_size_bytes', 0)

    if msk_db_bytes > 15 * 1024 * 1024 * 1024:  # > 15 GB
        warnings.append(f"⚠️ БД MSK слишком большая: {msk_metrics.get('db_size', 'N/A')}")
    if lv_db_bytes > 15 * 1024 * 1024 * 1024:  # > 15 GB
        warnings.append(f"⚠️ БД LV слишком большая: {lv_metrics.get('db_size', 'N/A')}")

    if warnings:
        lines.append("")
        lines.extend(warnings)

    return "\n".join(lines)

def main():
    print(f"Starting metrics collection at {datetime.now().isoformat()}")

    # Собираем метрики LV
    print("Collecting LV metrics...")
    lv_metrics = collect_lv_metrics()
    print(f"LV metrics: {json.dumps(lv_metrics, indent=2)}")

    # Забираем метрики с MSK
    print("Fetching MSK metrics...")
    msk_metrics = get_msk_metrics()
    print(f"MSK metrics: {json.dumps(msk_metrics, indent=2)}")

    # Формируем и отправляем отчёт
    print("Sending Telegram notification...")
    report = format_report(msk_metrics, lv_metrics)
    success = send_telegram_message(report)

    if success:
        print("Telegram notification sent successfully!")
    else:
        print("Failed to send Telegram notification")

    print(f"Completed at {datetime.now().isoformat()}")

if __name__ == "__main__":
    main()
