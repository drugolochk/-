"""
Тест 2 — Проверка баланса QIWI Кошелька (Playwright APIRequestContext).

Эндпоинт: GET /funding-sources/v2/persons/{wallet}/accounts
"""

import pytest
from playwright.sync_api import APIRequestContext

from config import WALLET


ENDPOINT = f"/funding-sources/v2/persons/{WALLET}/accounts"


class TestBalancePlaywright:

    def test_status_200(self, api_context: APIRequestContext):
        """Эндпоинт баланса возвращает HTTP 200."""
        response = api_context.get(ENDPOINT)
        assert response.status == 200, (
            f"Ожидался 200, получен {response.status}. Тело: {response.text()[:300]}"
        )

    def test_accounts_field_present(self, api_context: APIRequestContext):
        """В ответе есть поле 'accounts'."""
        response = api_context.get(ENDPOINT)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")
        assert "accounts" in response.json()

    def test_accounts_is_non_empty_list(self, api_context: APIRequestContext):
        """'accounts' — непустой список."""
        response = api_context.get(ENDPOINT)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")
        accounts = response.json()["accounts"]
        assert isinstance(accounts, list) and len(accounts) > 0, (
            "accounts должен быть непустым списком"
        )

    def test_account_required_fields(self, api_context: APIRequestContext):
        """Каждый счёт содержит обязательные поля из документации."""
        response = api_context.get(ENDPOINT)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        required = {"alias", "fsAlias", "bankAlias", "title", "type",
                    "balance", "currency", "defaultAccount"}
        for i, account in enumerate(response.json()["accounts"]):
            missing = required - set(account.keys())
            assert not missing, f"Счёт #{i} не содержит поля: {missing}"

    def test_balance_greater_than_zero(self, api_context: APIRequestContext):
        """
        Баланс хотя бы одного счёта строго > 0.
        Ключевое бизнес-правило из технического задания.
        """
        response = api_context.get(ENDPOINT)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        accounts = response.json()["accounts"]
        positive = [
            a for a in accounts
            if isinstance(a.get("balance"), dict) and a["balance"].get("amount", 0) > 0
        ]
        assert len(positive) > 0, (
            "Баланс всех счетов = 0 — нарушено условие ТЗ: баланс должен быть > 0"
        )

    def test_rub_account_exists(self, api_context: APIRequestContext):
        """Среди счетов есть рублёвый (currency=643)."""
        response = api_context.get(ENDPOINT)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        rub = [a for a in response.json()["accounts"] if a.get("currency") == 643]
        assert len(rub) > 0, "Рублёвый счёт (currency=643) не найден"

    def test_default_account_exists(self, api_context: APIRequestContext):
        """Есть счёт с defaultAccount=true."""
        response = api_context.get(ENDPOINT)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        defaults = [a for a in response.json()["accounts"] if a.get("defaultAccount") is True]
        assert len(defaults) >= 1, "Ни один счёт не помечен defaultAccount=true"

    def test_balance_amount_is_numeric(self, api_context: APIRequestContext):
        """Поле balance.amount у каждого счёта является числом."""
        response = api_context.get(ENDPOINT)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        for i, account in enumerate(response.json()["accounts"]):
            balance = account.get("balance", {})
            if isinstance(balance, dict) and "amount" in balance:
                assert isinstance(balance["amount"], (int, float)), (
                    f"Счёт #{i}: balance.amount должен быть числом, "
                    f"получено: {type(balance['amount'])}"
                )
