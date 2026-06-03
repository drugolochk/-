"""
conftest.py — фикстуры Playwright для API-тестов QIWI.

Playwright используется через APIRequestContext — встроенный HTTP-клиент
для API-тестов без запуска браузера.
"""

import pytest
from playwright.sync_api import Playwright, APIRequestContext

from config import BASE_URL, TOKEN
from playwright_tests.helpers import payment_payload


@pytest.fixture(scope="session")
def api_context(playwright: Playwright) -> APIRequestContext:
    """Playwright APIRequestContext с авторизацией."""
    context = playwright.request.new_context(
        base_url=BASE_URL,
        extra_http_headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {TOKEN}",
        },
    )
    yield context
    context.dispose()


@pytest.fixture(scope="session")
def unauth_context(playwright: Playwright) -> APIRequestContext:
    """Контекст без авторизации — для негативных тестов."""
    context = playwright.request.new_context(
        base_url=BASE_URL,
        extra_http_headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    yield context
    context.dispose()


@pytest.fixture(scope="module")
def created_payment(api_context: APIRequestContext):
    """
    Создаёт платёж один раз для модуля test_04.
    Возвращает словарь {txn_id, body} или None если API недоступен.
    """
    response = api_context.post(
        "/sinap/api/v2/terms/99/payments",
        data=payment_payload(),
    )
    if response.status != 200:
        return None
    body = response.json()
    txn_id = body.get("transaction", {}).get("id")
    return {"txn_id": txn_id, "body": body}
