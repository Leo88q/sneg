# Сервис «Снег-Диспетчер»

Автоматизированный сервис приёма и диспетчеризации заказов на уборку снега, расчистку дорог, срочную помощь застрявшим автомобилям и бытовые услуги в мессенджере **MAX** (Малаховка · Томилино · Красково · Быково · Лыткарино, с масштабированием на Октябрьский и Люберцы).

## Документация проекта

| Файл | Описание |
|---|---|
| [`docs/00_audit_and_decisions.md`](./docs/00_audit_and_decisions.md) | Аудит исходного КП/ТЗ (v1.0), сверка с актуальной документацией MAX Bot API (`platform-api2.max.ru`) и ЮKassa СБП, реестр архитектурных решений (ADR-001..010) и список вопросов для владельца, бухгалтера и юриста. |
| [`docs/01_commercial_proposal_and_tz.md`](./docs/01_commercial_proposal_and_tz.md) | **Основной мастер-документ (v2.0):** Коммерческое предложение (Часть A1–A8) и полное Техническое задание (Часть B1–B14). |
| [`docs/02_database_schema.sql`](./docs/02_database_schema.sql) | Эталонная DDL-схема PostgreSQL 16 (23 таблицы, enums, индексы и seed-данные). |
| [`.env.example`](./.env.example) | Шаблон переменных окружения для локальной разработки и production-развёртывания. |
| [`docs/04_marketplace_transition.md`](./docs/04_marketplace_transition.md) | План перехода к клиентскому сервису: выявленные расхождения, этапы и блокеры. Новая схема пока не включена. |
| [`docs/06_release_readiness.md`](./docs/06_release_readiness.md) | Что усилено в действующей системе и что ещё блокирует запуск новой модели. |
| [`docs/08_local_marketplace_simulation.md`](./docs/08_local_marketplace_simulation.md) | Новый тестовый сценарий и его ограничения. |
| [`docs/09_operator_reconciliation_and_deploy.md`](./docs/09_operator_reconciliation_and_deploy.md) | Ручная проверка платежей и безопасная подготовка обновления сервера. |

## Реализованная архитектура

```text
src/
├── core/         # Конфигурация (с prod-защитами), enums, исключения, JWT/Argon2/IP-фильтры, DI-контейнер
├── domain/       # Чистая бизнес-логика: Decimal-калькулятор (округление до 50 ₽), геозоны, статусная машина
├── infra/        # SQLAlchemy 2.0 (23 таблицы, PG16 + SQLite dev), seed, Local/S3 хранилище, ARQ worker
├── services/     # MessengerTransport (MaxApiClient + SimulatorTransport), PaymentProvider (YooKassa + manual operator verification + Mock),
│                 # WeatherProvider (Open-Meteo + Mock), OrderOrchestrator (атомарный «Беру», фото-гейты, НПД)
├── bot/          # FSMStorage (Redis / InMemory), клавиатуры MAX, единый маршрутизатор MAX Update
└── api/          # FastAPI: /webhooks/max, /webhooks/yookassa, /mock-pay, /api/v1/admin/*, /api/v1/simulator/*
web/              # UI: стартовая (/), мультичат-симулятор MAX (/simulator), веб-админка (/admin)
migrations/       # Alembic (0001_initial_schema)
docker/           # Dockerfile (Python 3.12 + сертификаты Минцифры РФ), nginx HTTPS, docker-compose.yml
tests/            # Unit, integration (20-поточная гонка «Беру», вебхуки, безопасность) и E2E тесты
```

## Быстрый старт (локально с симулятором и админкой)

Без токена MAX, без ЮKassa, без PostgreSQL/Redis — из коробки поднимается на SQLite + InMemory FSM:

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/uvicorn src.main:app --host 0.0.0.0 --port 8000
```

После запуска откройте в браузере:
- **`/`** — главная страница со статусом подсистем
- **`/simulator`** — интерактивный мультичат-симулятор MAX (Клиенты, Общий чат бригады, Исполнители, Бригадир, Mock-СБП, гонка «Беру», фото «ДО/ПОСЛЕ», таймеры, снегопад)
- **`/simulator/marketplace`** — локальная имитация нового сценария 27% (SQLite, mock и симулятор; не реальный заказ).
- **`/admin`** — веб-админка (dev-доступ: владелец `owner@sneg.local` / `admin12345`, бригадир `foreman@sneg.local` / `foreman12345`). Раздел «Новая модель · проект» доступен владельцу и администратору; это только предпросмотр, он не создаёт заказы, платежи или сообщения в MAX.
- **`/docs`** — Swagger / OpenAPI 3.1

## Подготовка к развёртыванию

Файлы Docker Compose — основа развёртывания, но их наличие не означает готовность к реальным заказам и платежам. Режим `PAYMENT_PROVIDER=manual` не создаёт платёжных ссылок: оператор сверяет поступление в банке и вручную отмечает платёж, но приложение не интегрировано с банком и не формирует фискальные чеки. До реальных заказов подтвердите способ выдачи чеков и условия оплаты с банком/бухгалтером. Не копируйте `.env.example` поверх существующего `.env`; план проверки и отката — в [`docs/09_operator_reconciliation_and_deploy.md`](./docs/09_operator_reconciliation_and_deploy.md). Критические блокеры — в [`docs/06_release_readiness.md`](./docs/06_release_readiness.md).

## Проверка качества и тесты

```bash
.venv/bin/ruff check src tests
.venv/bin/mypy src
.venv/bin/pytest -v
```
