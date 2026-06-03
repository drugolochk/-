# QIWI Wallet API — тестовое задание QA Engineer

Решение тестового задания МКК «Луна» / Небус: автотесты API QIWI Кошелька на **Playwright** (`APIRequestContext`).

**Репозиторий:** _укажите ссылку на Git после публикации_

**Документация API:** [QIWI Wallet Personal API](https://developer.qiwi.com/ru/qiwi-wallet-personal/#intro)

> В задании указано, что сервис может не отвечать корректно. Падения или `pytest.skip` при недоступном API — ожидаемое поведение. Важны заложенные сценарии и структура проверок.

---

## Структура проекта

```
├── config.py                 # URL, токен, кошелёк (через переменные окружения)
├── pyproject.toml            # Зависимости и настройки pytest
├── uv.lock
├── .env.example
└── playwright_tests/
    ├── conftest.py           # Фикстуры api_context, unauth_context, created_payment
    ├── helpers.py            # payment_payload(), make_txn_id()
    ├── test_01_availability.py
    ├── test_02_balance.py
    ├── test_03_create_payment.py
    └── test_04_execute_payment.py
```

---

## Покрытые сценарии

### 1. Доступность сервиса

**Подход:** `GET /person-profile/v1/profile/current` — лёгкий read-only запрос без изменения состояния кошелька.

| Проверка |
|----------|
| Нет ответа 5xx |
| Статус в {200, 401, 403} — сервис «жив» |
| `Content-Type` содержит `application/json` |
| Тело — валидный JSON-объект |
| При 200 — ключи `authInfo`, `contractInfo`, `userInfo` |
| При 200 — `authInfo.personId`, `contractInfo.blocked == false` |

### 2. Баланс

**Эндпоинт:** `GET /funding-sources/v2/persons/{wallet}/accounts`

| Проверка |
|----------|
| HTTP 200 |
| Поле `accounts` — непустой массив |
| Схема счёта по документации |
| **Баланс хотя бы одного счёта > 0** (условие ТЗ) |
| Есть счёт с `currency=643` (RUB) |
| Есть `defaultAccount=true` |

### 3. Создание платежа на 1 ₽

**Эндпоинт:** `POST /sinap/api/v2/terms/99/payments` (provider 99 — P2P на QIWI-кошелёк)

| Проверка |
|----------|
| HTTP 200, схема ответа |
| `transaction.id`, `transaction.state.code == "Accepted"` |
| Сумма 1.00, валюта 643 |
| Негатив: без токена → 401/403 |
| Негатив: сумма 0 или −1 → отклонение |

### 4. Исполнение платежа

**Сценарий:** создать платёж → получить `transaction.id` → проверить через history API.

**Эндпоинты:**
- `GET /payment-history/v1/transactions/{txnId}`
- `GET /payment-history/v2/persons/{wallet}/payments`

**Почему нет отдельного «execute»:** в QIWI P2P перевод принимается при `POST` (статус `Accepted`), дальнейшая обработка отражается в истории (`WAITING` / `SUCCESS` / `ERROR`). Отдельного PUT «исполнить» в документации для этого сценария нет — проверка исполнения через статус и историю соответствует модели API.

| Проверка |
|----------|
| Платёж создаётся, возвращается `transaction.id` |
| Данные транзакции по ID, схема полей |
| Статус в {WAITING, SUCCESS, ERROR} |
| Транзакция в истории исходящих операций |
| Негатив: несуществующий ID → 404 |

---

## Требования

- Python 3.10+
- [uv](https://docs.astral.sh/uv/)

---

## Настройка

Скопируйте `.env.example` в `.env` или задайте переменные окружения:

| Переменная | Описание |
|------------|----------|
| `QIWI_BASE_URL` | Базовый URL API (по умолчанию `https://edge.qiwi.com`) |
| `QIWI_WALLET` | Номер кошелька без `+` |
| `QIWI_TOKEN` | Bearer-токен из личного кабинета QIWI |
| `QIWI_TARGET_WALLET` | Кошелёк получателя для P2P-теста |

Не коммитьте реальные токены в Git.

---

## Запуск

Из корня репозитория:

```bash
uv sync
uv run playwright install
uv run pytest
```

Только один модуль:

```bash
uv run pytest playwright_tests/test_02_balance.py -v
```

HTML-отчёт:

```bash
uv run pytest --html=report.html --self-contained-html
```

---

## Подход к тестированию

1. **Доступность** — не только HTTP 200: проверяются формат и ключи ответа по документации; 401/403 трактуются как «сервис доступен, проблема с авторизацией».
2. **Баланс** — бизнес-правило «> 0» на уровне `balance.amount` любого счёта.
3. **Платёж** — позитив на 1 ₽ и негативы на валидацию и авторизацию.
4. **Исполнение** — цепочка create → status/history; фикстура `created_payment` создаёт платёж один раз на модуль.

При недоступном API тесты с жёстким ожиданием 200 падают; тесты со `pytest.skip` при ненулевом статусе — пропускаются. Это согласовано с формулировкой ТЗ о ненастоящем сервисе.
