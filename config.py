"""
Конфигурация тестового окружения QIWI API.
Все значения можно переопределить через переменные окружения.
"""

import os

# ─── Базовые настройки ────────────────────────────────────────────────────────
BASE_URL = os.getenv("QIWI_BASE_URL", "https://edge.qiwi.com")

# Номер кошелька без знака «+» (например, 79161234567)
WALLET = os.getenv("QIWI_WALLET", "79161234567")

# Bearer-токен из личного кабинета QIWI
TOKEN = os.getenv("QIWI_TOKEN", "YOUR_TOKEN_HERE")

# ─── Заголовки, общие для всех запросов ──────────────────────────────────────
HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Authorization": f"Bearer {TOKEN}",
}

# ─── Параметры тестового платежа ─────────────────────────────────────────────
PAYMENT_AMOUNT = 1.00          # рублей
PAYMENT_CURRENCY = 643         # RUB (ISO-4217)
PAYMENT_PROVIDER_ID = 99       # Перевод на QIWI-кошелёк
TARGET_WALLET = os.getenv("QIWI_TARGET_WALLET", "79161111111")  # получатель

# ─── Таймауты ─────────────────────────────────────────────────────────────────
REQUEST_TIMEOUT = 10           # секунд
