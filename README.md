# msk_lv_bot - Мониторинг PostgreSQL с уведомлениями в Telegram

Бот для мониторинга баз данных PostgreSQL на серверах MSK и LV с отправкой уведомлений в Telegram.

## Возможности

- Сбор метрик с обоих серверов:
  - Текущий размер базы данных
  - Количество пользователей в базе
  - Размер папки с бэкапами (только MSK)
  - Размер логов PostgreSQL
  - Свободное место на диске

- Отправка уведомлений в Telegram каждые 15 минут
- Автоматические предупреждения при превышении пороговых значений

## Архитектура

```
MSK (195.209.214.24)          LV (31.57.158.84)              Telegram
┌─────────────────┐          ┌─────────────────┐          ┌─────────────┐
│ collect_msk_    │          │ collect_and_    │──────────▶│   Channel   │
│ metrics.py      │──scp──▶  │ notify.py       │  HTTP     │ @+Wy6LXS... │
│ (каждые 15 мин) │          │ (каждые 15 мин) │◀───────── │             │
└─────────────────┘          └─────────────────┘          └─────────────┘
```

Поскольку Telegram заблокирован в России, уведомления отправляются только с LV.

## Структура проекта

```
msk_lv_bot/
├── config.py                    # Конфигурация
├── requirements.txt             # Python зависимости
├── scripts/
│   ├── collect_msk_metrics.py   # Скрипт сбора метрик MSK
│   └── collect_and_notify.py    # Скрипт для LV (сбор + отправка)
├── services/
│   └── telegram_service.py      # Сервис отправки в Telegram
└── deploy/
    ├── msk_collect_metrics.service  # systemd service для MSK
    ├── msk_collect_metrics.timer    # systemd timer для MSK
    ├── lv_monitor.service          # systemd service для LV
    └── lv_monitor.timer            # systemd timer для LV
```

## Установка

### На MSK

```bash
# Создать директорию для бота
sudo mkdir -p /opt/msk_lv_bot/scripts

# Скопировать файлы
sudo cp scripts/collect_msk_metrics.py /opt/msk_lv_bot/scripts/
sudo chmod +x /opt/msk_lv_bot/scripts/collect_msk_metrics.py

# Установить зависимости
sudo apt-get install python3-psycopg2

# Установить systemd unit'ы
sudo cp deploy/msk_collect_metrics.service /etc/systemd/system/
sudo cp deploy/msk_collect_metrics.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable msk_collect_metrics.timer
sudo systemctl start msk_collect_metrics.timer
```

### На LV

```bash
# Создать директорию для бота
sudo mkdir -p /opt/msk_lv_bot/scripts

# Скопировать файлы
sudo cp scripts/collect_and_notify.py /opt/msk_lv_bot/scripts/
sudo cp config.py /opt/msk_lv_bot/
sudo chmod +x /opt/msk_lv_bot/scripts/collect_and_notify.py

# Создать виртуальное окружение
python3 -m venv /opt/msk_lv_bot/venv
source /opt/msk_lv_bot/venv/bin/activate
pip install -r requirements.txt

# Установить systemd unit'ы
sudo cp deploy/lv_monitor.service /etc/systemd/system/
sudo cp deploy/lv_monitor.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable lv_monitor.timer
sudo systemctl start lv_monitor.timer
```

## Проверка работы

```bash
# На MSK - проверить собранные метрики
cat /tmp/msk_lv_metrics/msk_metrics.json

# На LV - проверить отправку
sudo journalctl -u lv_monitor.service -f
```

## Переменные окружения

| Переменная | Описание | Значение по умолчанию |
|------------|----------|----------------------|
| `MSK_HOST` | IP сервера MSK | 195.209.214.24 |
| `MSK_USER` | Пользователь SSH для MSK | ubuntu |
| `MSK_KEY_PATH` | Путь к SSH ключу | ~/.ssh/id_ed25519_traefk |
| `LV_PG_HOST` | Хост PostgreSQL LV | localhost |
| `TELEGRAM_BOT_TOKEN` | Токен Telegram бота | (установлен) |
| `TELEGRAM_CHAT_ID` | ID чата/канала | -1002474493698 |
