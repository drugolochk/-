"""Вспомогательные функции для API-тестов QIWI."""

import uuid

from config import PAYMENT_AMOUNT, PAYMENT_CURRENCY, TARGET_WALLET


def make_txn_id() -> str:
    """Уникальный числовой ID транзакции (до 20 цифр)."""
    return str(uuid.uuid4().int)[:20]


def payment_payload(amount: float = PAYMENT_AMOUNT, target: str = TARGET_WALLET) -> dict:
    """Тело запроса на создание P2P-платежа по документации QIWI."""
    return {
        "id": make_txn_id(),
        "sum": {
            "amount": amount,
            "currency": str(PAYMENT_CURRENCY),
        },
        "paymentMethod": {
            "type": "Account",
            "accountId": str(PAYMENT_CURRENCY),
        },
        "comment": "playwright test payment",
        "fields": {
            "account": target,
        },
    }
