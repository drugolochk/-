"""
Тест 4 — Исполнение платежа и проверка его статуса (Playwright APIRequestContext).

Сценарий:
  1. Создаём платёж через фикстуру created_payment (из conftest).
  2. По полученному transaction.id получаем данные транзакции.
  3. Проверяем схему и бизнес-поля.
  4. Убеждаемся, что транзакция появляется в истории.
  5. Негативный тест: несуществующий ID → 404.

Playwright-специфика:
  - Фикстура created_payment имеет scope="module" → создаётся один раз для всего файла.
  - response.text() — сырое тело ответа (строка).
"""

import pytest
from playwright.sync_api import APIRequestContext

from config import WALLET
from playwright_tests.helpers import payment_payload


TXN_INFO_URL    = "/payment-history/v1/transactions/{txn_id}"
HISTORY_URL     = f"/payment-history/v2/persons/{WALLET}/payments"
CREATE_URL      = "/sinap/api/v2/terms/99/payments"

VALID_STATUSES  = {"WAITING", "SUCCESS", "ERROR"}


class TestExecutePaymentPlaywright:

    # ── Предпосылки ──────────────────────────────────────────────────────────

    def test_payment_can_be_created(self, api_context: APIRequestContext):
        """Платёж создаётся без ошибки (базовая предпосылка для теста исполнения)."""
        response = api_context.post(CREATE_URL, data=payment_payload(amount=1.00))
        assert response.status == 200, (
            f"Не удалось создать платёж: {response.status}. "
            f"Тело: {response.text()[:400]}"
        )

    def test_transaction_id_is_returned(self, created_payment):
        """После создания платежа возвращается непустой transaction.id."""
        if created_payment is None:
            pytest.skip("Платёж не создан — API недоступен")
        txn_id = created_payment.get("txn_id")
        assert txn_id is not None, "transaction.id равен null"
        assert str(txn_id).strip() != "", "transaction.id пустая строка"

    # ── Получение данных транзакции ───────────────────────────────────────────

    def test_transaction_info_returns_200(self, api_context: APIRequestContext, created_payment):
        """GET /transactions/{txn_id} возвращает HTTP 200."""
        if created_payment is None:
            pytest.skip("Платёж не создан")
        txn_id = created_payment["txn_id"]
        if txn_id is None:
            pytest.skip("transaction.id недоступен")

        response = api_context.get(TXN_INFO_URL.format(txn_id=txn_id))
        assert response.status == 200, (
            f"Ожидался 200 для транзакции {txn_id}, получен {response.status}"
        )

    def test_transaction_schema(self, api_context: APIRequestContext, created_payment):
        """Данные транзакции содержат все обязательные поля из документации."""
        if created_payment is None:
            pytest.skip("Платёж не создан")
        txn_id = created_payment["txn_id"]
        if txn_id is None:
            pytest.skip("transaction.id недоступен")

        response = api_context.get(TXN_INFO_URL.format(txn_id=txn_id))
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        body = response.json()
        required = {
            "txnId", "personId", "date", "errorCode", "error",
            "status", "type", "statusText", "trmTxnId", "account",
            "sum", "commission", "total", "provider", "comment",
        }
        missing = required - set(body.keys())
        assert not missing, f"Отсутствуют поля транзакции: {missing}"

    def test_transaction_status_is_valid(self, api_context: APIRequestContext, created_payment):
        """Статус транзакции — одно из допустимых значений: WAITING, SUCCESS, ERROR."""
        if created_payment is None:
            pytest.skip("Платёж не создан")
        txn_id = created_payment["txn_id"]
        if txn_id is None:
            pytest.skip("transaction.id недоступен")

        response = api_context.get(TXN_INFO_URL.format(txn_id=txn_id))
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        status = response.json().get("status")
        assert status in VALID_STATUSES, (
            f"Неожиданный статус транзакции: '{status}'. Допустимые: {VALID_STATUSES}"
        )

    def test_transaction_txn_id_matches(self, api_context: APIRequestContext, created_payment):
        """txnId в ответе совпадает с запрошенным."""
        if created_payment is None:
            pytest.skip("Платёж не создан")
        txn_id = created_payment["txn_id"]
        if txn_id is None:
            pytest.skip("transaction.id недоступен")

        response = api_context.get(TXN_INFO_URL.format(txn_id=txn_id))
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        returned_id = str(response.json().get("txnId", ""))
        assert returned_id == str(txn_id), (
            f"txnId в ответе '{returned_id}' ≠ запрошенному '{txn_id}'"
        )

    def test_transaction_sum_is_one_rub(self, api_context: APIRequestContext, created_payment):
        """Сумма транзакции в истории = 1 рубль."""
        if created_payment is None:
            pytest.skip("Платёж не создан")
        txn_id = created_payment["txn_id"]
        if txn_id is None:
            pytest.skip("transaction.id недоступен")

        response = api_context.get(TXN_INFO_URL.format(txn_id=txn_id))
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        body = response.json()
        txn_sum = body.get("sum", {})
        assert float(txn_sum.get("amount", -1)) == 1.00, (
            f"Ожидалась сумма 1.00, получено: {txn_sum.get('amount')}"
        )

    # ── История платежей ─────────────────────────────────────────────────────

    def test_transaction_in_history(self, api_context: APIRequestContext, created_payment):
        """Созданная транзакция отображается в истории исходящих платежей."""
        if created_payment is None:
            pytest.skip("Платёж не создан")
        txn_id = created_payment["txn_id"]
        if txn_id is None:
            pytest.skip("transaction.id недоступен")

        response = api_context.get(
            HISTORY_URL,
            params={"rows": 10, "operation": "OUT"},
        )
        if response.status != 200:
            pytest.skip(f"История недоступна: {response.status}")

        ids_in_history = [str(t.get("txnId")) for t in response.json().get("data", [])]
        assert str(txn_id) in ids_in_history, (
            f"Транзакция {txn_id} не найдена в последних 10 операциях. "
            f"ID в истории: {ids_in_history}"
        )

    def test_history_data_field_is_list(self, api_context: APIRequestContext):
        """Поле data в истории платежей — список."""
        response = api_context.get(HISTORY_URL, params={"rows": 5, "operation": "OUT"})
        if response.status != 200:
            pytest.skip(f"Статус {response.status}")

        body = response.json()
        assert "data" in body, "Поле 'data' отсутствует в истории платежей"
        assert isinstance(body["data"], list), "'data' должен быть списком"

    # ── Негативные тесты ─────────────────────────────────────────────────────

    def test_nonexistent_transaction_returns_404(self, api_context: APIRequestContext):
        """Запрос несуществующей транзакции → 404 (или 403 если API закрыт)."""
        response = api_context.get(TXN_INFO_URL.format(txn_id="999999999999999999"))
        assert response.status in (404, 403), (
            f"Ожидался 404, получен: {response.status}"
        )

    def test_history_unauthorized(self, unauth_context: APIRequestContext):
        """История платежей без токена → 401 или 403."""
        response = unauth_context.get(HISTORY_URL, params={"rows": 5})
        assert response.status in (401, 403), (
            f"Ожидался 401/403 без токена, получен: {response.status}"
        )
