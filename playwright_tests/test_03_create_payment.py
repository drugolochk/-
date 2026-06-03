"""
Тест 3 — Создание платежа на 1 рубль (Playwright APIRequestContext).

Эндпоинт: POST /sinap/api/v2/terms/99/payments

Playwright-специфика:
  - api_context.post(url, data={...})  — отправка JSON-тела
  - response.status                    — HTTP-код
  - response.json()                    — тело ответа
  - unauth_context                     — контекст без токена (из conftest)
"""

import pytest
from playwright.sync_api import APIRequestContext

from playwright_tests.helpers import payment_payload


ENDPOINT = "/sinap/api/v2/terms/99/payments"


class TestCreatePaymentPlaywright:

    def test_status_200(self, api_context: APIRequestContext):
        """Создание платежа на 1 рубль возвращает HTTP 200."""
        response = api_context.post(ENDPOINT, data=payment_payload(amount=1.00))
        assert response.status == 200, (
            f"Ожидался 200, получен {response.status}. "
            f"Тело: {response.text()[:500]}"
        )

    def test_response_top_level_schema(self, api_context: APIRequestContext):
        """Ответ содержит обязательные поля верхнего уровня."""
        response = api_context.post(ENDPOINT, data=payment_payload())
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        body = response.json()
        required = {"id", "terms", "fields", "sum", "source", "transaction"}
        missing = required - set(body.keys())
        assert not missing, f"Отсутствуют поля: {missing}"

    def test_transaction_id_is_present(self, api_context: APIRequestContext):
        """transaction.id присутствует и не равен null."""
        response = api_context.post(ENDPOINT, data=payment_payload())
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        txn = response.json().get("transaction", {})
        assert "id" in txn, "transaction.id отсутствует в ответе"
        assert txn["id"] is not None, "transaction.id равен null"

    def test_transaction_state_accepted(self, api_context: APIRequestContext):
        """transaction.state.code == 'Accepted'."""
        response = api_context.post(ENDPOINT, data=payment_payload())
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        state_code = response.json().get("transaction", {}).get("state", {}).get("code")
        assert state_code == "Accepted", (
            f"Ожидался state.code='Accepted', получено: '{state_code}'"
        )

    def test_sum_amount_equals_one_rub(self, api_context: APIRequestContext):
        """Сумма в ответе = 1.00, валюта = 643."""
        response = api_context.post(ENDPOINT, data=payment_payload(amount=1.00))
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        resp_sum = response.json().get("sum", {})
        assert float(resp_sum.get("amount", -1)) == 1.00, (
            f"Ожидалась сумма 1.00, получено: {resp_sum.get('amount')}"
        )
        assert str(resp_sum.get("currency")) == "643", (
            f"Ожидалась валюта 643, получено: {resp_sum.get('currency')}"
        )

    def test_response_id_matches_request_id(self, api_context: APIRequestContext):
        """id в ответе совпадает с id из запроса (идемпотентность)."""
        payload = payment_payload()
        request_id = payload["id"]
        response = api_context.post(ENDPOINT, data=payload)
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        response_id = str(response.json().get("id", ""))
        assert response_id == str(request_id), (
            f"id в ответе '{response_id}' не совпадает с id запроса '{request_id}'"
        )

    def test_unauthorized_returns_401_or_403(self, unauth_context: APIRequestContext):
        """Запрос без токена → 401 или 403."""
        response = unauth_context.post(ENDPOINT, data=payment_payload())
        assert response.status in (401, 403), (
            f"Ожидался 401/403 без токена, получен: {response.status}"
        )

    def test_zero_amount_is_rejected(self, api_context: APIRequestContext):
        """Платёж с суммой 0 должен быть отклонён."""
        response = api_context.post(ENDPOINT, data=payment_payload(amount=0))
        if response.status == 200:
            body = response.json()
            has_error = any(k in body for k in ("errorCode", "error", "message"))
            assert has_error, "Платёж с суммой 0 принят без ошибки — валидация отсутствует"
        else:
            assert response.status in (400, 403, 409, 422), (
                f"Неожиданный статус при нулевой сумме: {response.status}"
            )

    def test_negative_amount_is_rejected(self, api_context: APIRequestContext):
        """Платёж с отрицательной суммой должен быть отклонён."""
        response = api_context.post(ENDPOINT, data=payment_payload(amount=-1.00))
        if response.status == 200:
            body = response.json()
            has_error = any(k in body for k in ("errorCode", "error", "message"))
            assert has_error, "Платёж с суммой -1 принят без ошибки"
        else:
            assert response.status in (400, 403, 409, 422), (
                f"Неожиданный статус при отрицательной сумме: {response.status}"
            )
