#!/usr/bin/env python3
"""
Скрипт сбора метрик PostgreSQL для сервера MSK.
Сохраняет метрики в файл для последующего сбора LV сервером.

Запускается по cron или systemd timer.
"""
import json
import os
import subprocess
from datetime import datetime

METRICS_FILE = "/tmp/msk_lv_metrics/msk_metrics.json"
PG_LOG_DIR = "/var/log/postgresql"
BACKUP_DIR = "/var/backups/postgresql"  # Настроить в соответствии с реальным путем

def run_cmd(cmd: str, shell: bool = False) -> str:
    """Выполняет команду и возвращает результат"""
    try:
        result = subprocess.run(
            cmd if shell else cmd.split(),
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.stdout.strip() if result.returncode == 0 else ""
    except Exception as e:
        print(f"Error running command '{cmd}': {e}")
        return ""

def get_db_size() -> dict:
    """Получает размер базы данных"""
    try:
        result = run_cmd(["sudo", "-u", "postgres", "psql", "-d", "ukusongs", "-t", "-c",
                         "SELECT pg_size_pretty(pg_database_size('ukusongs'));"])
        db_size = result.strip()

        # Получаем размер в байтах для алертов
        result_bytes = run_cmd(["sudo", "-u", "postgres", "psql", "-d", "ukusongs", "-t", "-c",
                               "SELECT pg_database_size('ukusongs');"])
        db_size_bytes = int(result_bytes.strip() or "0")

        return {"db_size": db_size, "db_size_bytes": db_size_bytes}
    except Exception as e:
        return {"db_size": f"Error: {e}", "db_size_bytes": 0}

def get_users_count() -> dict:
    """Получает количество пользователей в базе (не системных)"""
    try:
        result = run_cmd(["sudo", "-u", "postgres", "psql", "-d", "ukusongs", "-t", "-c",
                         "SELECT COUNT(*) FROM pg_user WHERE usename != 'postgres';"])
        return {"users_count": result.strip()}
    except Exception as e:
        return {"users_count": f"Error: {e}"}

def get_backups_size() -> str:
    """Получает размер папки с бэкапами"""
    try:
        # На MSK бэкапы должны быть в определенной директории
        # Проверим несколько возможных путей
        possible_paths = [
            "/var/backups/postgresql",
            "/backups",
            "/home/ubuntu/backups",
            "/var/www/backups"
        ]

        for path in possible_paths:
            if os.path.exists(path):
                result = run_cmd(f"du -sh {path}", shell=True)
                if result:
                    return result.split()[0] if result.split() else "unknown"

        return "No backup dir found"
    except Exception as e:
        return f"Error: {e}"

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
                return parts[3]  # Доступно
        return "unknown"
    except Exception as e:
        return f"Error: {e}"

def collect_metrics() -> dict:
    """Собирает все метрики"""
    metrics = {}

    # Размер БД
    metrics.update(get_db_size())

    # Количество пользователей
    metrics.update(get_users_count())

    # Размер бэкапов
    metrics["backups_size"] = get_backups_size()

    # Размер логов
    metrics["pg_logs_size"] = get_pg_logs_size()

    # Свободное место
    metrics["disk_free"] = get_disk_free()

    # Время сбора
    metrics["collected_at"] = datetime.now().isoformat()
    metrics["server"] = "MSK"

    return metrics

def main():
    # Создаем директорию для метрик если её нет
    os.makedirs(os.path.dirname(METRICS_FILE), exist_ok=True)

    # Собираем метрики
    metrics = collect_metrics()

    # Сохраняем в JSON
    with open(METRICS_FILE, 'w') as f:
        json.dump(metrics, f, indent=2)

    print(f"Metrics collected at {metrics['collected_at']}")
    print(json.dumps(metrics, indent=2))

if __name__ == "__main__":
    main()
