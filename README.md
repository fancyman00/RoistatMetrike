# RoistatMetrika

Интеграционный сервис: **Roistat + Яндекс.Метрика + Bitrix24**.

Собирает заявки/визиты, сопоставляет их по client_id и целям Метрики, обогащает сделки в Bitrix и складывает срез в SQLite. По API можно выгрузить Excel-отчёт.

## Что делает

1. По cron (часы `0–11`) тянет заказы Roistat за период
2. Запрашивает логи визитов и событий Яндекс.Метрики по счётчикам из `config.json`
3. Сопоставляет визит → цель → сделка Roistat
4. Пишет запись в SQLite и (при наличии сделки) обновляет поля Bitrix24 + параметр визита в Roistat
5. Отдаёт Excel через `GET /files/generate-excel/`

## Архитектура

```
RoistatMetrika/
├── main.py                 # uvicorn entry (локальный запуск)
├── docker-compose.yml      # fastapi + nginx
├── nginx.conf
├── data/                   # SQLite volume (analytics.db локально, не в git)
└── app/
    ├── main.py             # FastAPI + lifespan + scheduler
    ├── config.py           # pydantic-settings из .env
    ├── config.example.json # маппинг project → counters/goals
    ├── .env.example
    ├── api/endpoints/file.py
    ├── models/analytics.py # Record (ORM)
    ├── services/
    │   ├── roistat.py
    │   ├── metrika.py
    │   ├── bitrix.py
    │   └── scheduler.py
    ├── tasks/analytics.py  # основная ночная задача
    ├── database/session.py
    └── tools/              # http, excel, format
```

## API

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/files/generate-excel/` | Выгрузка Excel (фильтры query: даты, project, limit, offset) |
| | `/docs` | Swagger UI |

Пример:

```http
GET /files/generate-excel/?start_date=2024-01-01&end_date=2024-12-31&project=123151
```

Колонки отчёта: проект, даты заявки/обновления, страница входа, страница заказа (цель), запрос, город, стадия Б24, имя, ссылка Б24, сумма.

## Конфигурация

### 1. Секреты — `app/.env`

```bash
cp app/.env.example app/.env
```

| Переменная | Назначение |
|------------|------------|
| `ROISTAT_API_KEY` / `ROISTAT_API_URL` | API Roistat |
| `METRIKA_OAUTH_KEY` | OAuth-токен Яндекс.Метрики |
| `BITRIX_PARAMS_UPDATE_URL` | webhook `crm.deal.update` |
| `SQLITE_DATABASE_*` | путь к SQLite |

### 2. Проекты — `app/config.json`

```bash
cp app/config.example.json app/config.json
```

Формат:

```json
{
  "ROISTAT_PROJECT_ID": {
    "counters": [METRIKA_COUNTER_ID],
    "goals": [GOAL_ID_1, GOAL_ID_2]
  }
}
```

`config.json` в `.gitignore` — не коммитьте боевые id.

## Быстрый старт

### Локально

```bash
git clone https://github.com/fancyman00/RoistatMetrika.git
cd RoistatMetrika

python -m venv venv
source venv/bin/activate
pip install -r app/requirements.txt

cp app/.env.example app/.env
cp app/config.example.json app/config.json
# заполните ключи и счётчики

mkdir -p data
cd app && uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Либо из корня: `python main.py` (нужен корректный `PYTHONPATH`).

### Docker

```bash
docker compose up --build
```

- API: `http://localhost:8000`
- nginx: `http://localhost:80` → proxy на FastAPI
- SQLite: volume `./data`

## Стек

- Python 3.12, FastAPI, Uvicorn
- SQLAlchemy 2.0 + aiosqlite
- APScheduler (cron)
- aiohttp / requests (внешние API)
- pandas + openpyxl (Excel)
- Docker Compose + nginx

## Безопасность

В историю репозитория ранее попадали:

- каталог `venv/`
- `data/analytics.db` (персональные данные заявок)
- захардкоженный OAuth-токен Яндекс.Метрики

Они удалены из дерева. **Обязательно ротируйте** `METRIKA_OAUTH_KEY`, ключ Roistat и Bitrix webhook, если репозиторий уже был публичным.

## Статус

Рабочий интеграционный сервис / pet-project под конкретные проекты Roistat. Для нового окружения нужны свои `.env`, `config.json` и права API Метрики/Roistat/Bitrix.

## Лицензия

MIT
