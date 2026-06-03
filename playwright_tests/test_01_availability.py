"""
Тест 1 — Проверка доступности сервиса (Playwright APIRequestContext).

Эндпоинт: GET /person-profile/v1/profile/current
Стратегия: read-only запрос без побочных эффектов.

Playwright-специфика:
  - response.ok    → True если 200–299
  - response.status → HTTP-код
  - response.headers → заголовки ответа
  - response.json() → десериализованное тело
  - expect(response).to_be_ok() — встроенный assertion Playwright
"""

import pytest
from playwright.sync_api import APIRequestContext, expect


ENDPOINT = "/person-profile/v1/profile/current"
PARAMS = "?authInfoEnabled=true&contractInfoEnabled=true&userInfoEnabled=true"

# Статусы, которые означают «сервис жив»
ALIVE_STATUSES = {200, 401, 403}


class TestServiceAvailabilityPlaywright:

    def test_service_responds_no_5xx(self, api_context: APIRequestContext):
        """Сервис не возвращает 5xx и не падает по сети."""
        response = api_context.get(ENDPOINT + PARAMS)
        assert response.status not in range(500, 600), (
            f"Сервис вернул серверную ошибку: HTTP {response.status}"
        )

    def test_status_is_in_expected_set(self, api_context: APIRequestContext):
        """HTTP-статус входит в допустимое множество {200, 401, 403}."""
        response = api_context.get(ENDPOINT + PARAMS)
        assert response.status in ALIVE_STATUSES, (
            f"Неожиданный статус: {response.status}. Ожидалось: {ALIVE_STATUSES}"
        )

    def test_content_type_is_json(self, api_context: APIRequestContext):
        """Content-Type ответа содержит application/json (требование документации)."""
        response = api_context.get(ENDPOINT + PARAMS)
        content_type = response.headers.get("content-type", "")
        assert "application/json" in content_type, (
            f"Неверный Content-Type: '{content_type}'"
        )

    def test_body_is_valid_json(self, api_context: APIRequestContext):
        """Тело ответа десериализуется в dict без исключений."""
        response = api_context.get(ENDPOINT + PARAMS)
        try:
            body = response.json()
        except Exception as exc:
            pytest.fail(f"Тело ответа не является валидным JSON: {exc}")
        assert isinstance(body, dict), f"Ожидался dict, получено: {type(body)}"

    def test_schema_on_200(self, api_context: APIRequestContext):
        """При статусе 200 JSON содержит ожидаемые ключи верхнего уровня."""
        response = api_context.get(ENDPOINT + PARAMS)
        if response.status != 200:
            pytest.skip(f"Статус {response.status} — схема не проверяется")

        body = response.json()
        expected = {"authInfo", "contractInfo", "userInfo"}
        present = expected & set(body.keys())
        assert present, (
            f"Ни один из ключей {expected} не найден. Полученные: {set(body.keys())}"
        )

    def test_auth_info_has_person_id(self, api_context: APIRequestContext):
        """authInfo.personId присутствует и является числом."""
        response = api_context.get(ENDPOINT + PARAMS)
        if response.status != 200:
            pytest.skip(f"Статус {response.status} — пропуск")

        body = response.json()
        auth_info = body.get("authInfo", {})
        assert "personId" in auth_info, "authInfo.personId отсутствует"
        assert isinstance(auth_info["personId"], (int, float)), (
            f"authInfo.personId должен быть числом, получено: {type(auth_info['personId'])}"
        )

    def test_contract_not_blocked_on_success(self, api_context: APIRequestContext):
        """contractInfo.blocked == False (кошелёк не заблокирован)."""
        response = api_context.get(ENDPOINT + PARAMS)
        if response.status != 200:
            pytest.skip(f"Статус {response.status} — пропуск")

        body = response.json()
        contract = body.get("contractInfo", {})
        if "blocked" in contract:
            assert contract["blocked"] is False, (
                "Кошелёк заблокирован — contractInfo.blocked = True"
            )
