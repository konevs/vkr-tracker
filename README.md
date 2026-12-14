# Учёт ВКР

[![CI/CD](https://github.com/konevs/vkr-tracker/actions/workflows/pipeline.yml/badge.svg)](https://github.com/konevs/vkr-tracker/actions/workflows/pipeline.yml)

РГЗ по дисциплине «Разработка программных приложений», вариант 23.
Приложение моделирует процесс подготовки выпускной квалификационной работы (ВКР):
студент загружает работу, руководитель проверяет её, затем параллельно идут нормоконтроль
и внешнее рецензирование, и система определяет допуск к защите.

Стек: Python 3.12, FastAPI, SQLAlchemy 2.x, PostgreSQL 16, Docker, Docker Compose, GitHub Actions.

## Структура

| Путь | Содержимое |
|---|---|
| `docs/` | BPMN-диаграмма (`process.bpmn`, `process.png`), диаграмма состояний (`states.svg`, `states.png`), таблица переходов (`transitions.md`) |
| `app/` | Приложение FastAPI: модели БД, схемы Pydantic, паттерн «Состояние», эндпоинты |
| `scripts/` | `create_schema.py` — создание таблиц БД |
| `tests/` | Тесты pytest |
| `Dockerfile` | Двухэтапная сборка образа |
| `compose.yaml` | Окружение db, migrate, app |
| `.github/workflows/pipeline.yml` | Конвейер lint, test, build, deploy |

## Запуск в Docker

```bash
export POSTGRES_PASSWORD=<пароль>
docker compose up -d --build
curl http://localhost:8000/health
```

Документация API: http://localhost:8000/docs

## Запуск тестов на компьютере

Нужен PostgreSQL 16 с базой `vkr`.

```bash
pip install -r requirements-dev.txt
export POSTGRES_PASSWORD=<пароль> DB_HOST=localhost
python -m scripts.create_schema
ruff check .
pytest -v
```

## Пример работы с API

Роль передаётся в заголовке `X-Role` (`student`, `supervisor`, `norm_controller`, `reviewer`, `system`),
имя исполнителя — в заголовке `X-Actor` (латиницей: HTTP-заголовки допускают только ASCII).

```bash
curl -X POST http://localhost:8000/api/v1/theses \
  -H "X-Role: student" -H "X-Actor: ivanov" -H "Content-Type: application/json" \
  -d '{"title": "Разработка системы учёта ВКР", "student_name": "Иванов И. И.", "group_name": "ФБИ-34",
       "supervisor_name": "Петров П. П.", "page_count": 60, "originality": 85}'

curl -X POST http://localhost:8000/api/v1/theses/<id>/actions/submit \
  -H "X-Role: student" -H "X-Actor: ivanov" -H "Content-Type: application/json" -d '{"comment": "Готово"}'
```
