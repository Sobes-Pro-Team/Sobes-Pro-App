# HR-Tech & Ed-Tech Startup

MVP-тренажёр для подготовки к собеседованиям: AI-интервью, анализ резюме,
тесты и голосовой режим.

## Стек

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS.
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy, Alembic, uv.
- **БД:** PostgreSQL 16.
- **Инфраструктура:** Docker Compose, Caddy, GitHub Actions, GHCR.

## Структура

```text
.
├── frontend/              # React SPA
├── backend/               # FastAPI, БД, AI, тесты
├── deploy/                # VPS setup и backup-скрипты
├── .github/workflows/     # CI, сборка образов, deploy
├── docker-compose.yml     # db + api + frontend + caddy
├── Caddyfile              # HTTPS и reverse proxy
├── scripts/               # служебные скрипты
└── .env.example
```

## Локальный запуск через Docker

```bash
cp .env.example .env
docker compose up --build -d
```

Приложение: https://localhost

Caddy выпускает локальный сертификат — примите предупреждение браузера.
Наружу открываются только 80/443. PostgreSQL и API доступны только внутри
Docker-сети.

## Публичный адрес (домен или IP)

`scripts/set_public_url.py` — единственное место, где переключается адрес.

```bash
python3 scripts/set_public_url.py https://127.0.0.1     # локально, по IP
python3 scripts/set_public_url.py https://localhost     # локально, по имени
python3 scripts/set_public_url.py https://app.example.com
```

Скрипт обновляет `.env` (`APP_DOMAIN`, `APP_PUBLIC_URL`,
`TELEGRAM_REDIRECT_URI`, `CADDY_TLS_LINE`) и печатает, какие URL добавить
в BotFather (Login Widget → Allowed URLs) и как перезапустить контейнеры.
Принимает только `https` без пути и только порт 443 (другие наружу не
опубликованы). Секреты и `AI_CORS_ORIGINS` не трогает.

Подключение нового домена по шагам:

1. Направить A/AAAA домена на IP сервера и открыть наружу 80/443.
2. `python3 scripts/set_public_url.py https://app.example.com`
3. В BotFather добавить напечатанные URL (тестовый `127.0.0.1` можно удалить).
4. `docker compose up -d`
5. Проверить: `curl https://app.example.com/health`

Для локального IP скрипт ставит `CADDY_TLS_LINE=tls internal` — Caddy выпускает
локальный сертификат и отвечает без SNI (браузер покажет предупреждение,
примите его). Для публичного домена строка пустая: Caddy сам получает
сертификат Let's Encrypt.

## Production на VPS 1 GB / 1 CPU

Стек рассчитан на один Uvicorn worker, пул БД из 5 соединений, один
одновременный PDF/DOCX-парсинг и rate limit AI-запросов. Образы собираются
в GitHub Actions и скачиваются с GHCR, поэтому VPS не тратит память на
`npm build` и `uv sync`.

Кратко:

```bash
sudo apt-get update && sudo apt-get install -y git
git clone <repo> /opt/hrtech
cd /opt/hrtech
sudo bash deploy/vps-setup.sh
cp .env.example .env
nano .env
docker compose pull
docker compose up -d
curl -fsS https://<APP_DOMAIN>/ready
```

Подробный runbook, переменные GitHub Actions, обновление, rollback и бэкапы:
см. [deploy/README.md](deploy/README.md).

Главное для `.env` на сервере:

```env
APP_DOMAIN=app.example.com
APP_PUBLIC_URL=https://app.example.com
AI_CORS_ORIGINS=https://app.example.com
TELEGRAM_REDIRECT_URI=https://app.example.com/api/v1/auth/telegram/callback
POSTGRES_PASSWORD=<сильный URL-safe пароль>
SESSION_SECRET=<openssl rand -hex 32>
EMAIL_BACKEND=smtp
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=<smtp-user>
SMTP_PASSWORD=<smtp-password>
EMAIL_FROM=no-reply@example.com
CONSENT_VERSION=2026-12
```

## GitHub Actions

- `CI` — backend-тесты, frontend lint/build, сборка и push образов в GHCR
  при push в `main`.
- `Deploy` — pull готовых образов на VPS, `docker compose up -d`,
  проверка `/ready`, автоматический rollback на предыдущий тег.

Автодеплой включается переменной репозитория `DEPLOY_ENABLED=true`.
Список secrets и variables — в [deploy/README.md](deploy/README.md).

## Запуск без Docker

### Режим разработчика без регистрации

```bash
./scripts/dev.sh
```

Скрипт поднимает backend на SQLite (`backend/dev.db`) и frontend на
https://localhost:5273. `DEMO_MODE=true` автоматически открывает приложение
под общим гостевым аккаунтом: без логина, с доступным профилем и скрытой
кнопкой «Выйти». В production `DEMO_MODE=false` по умолчанию — пользователи
входят через email/пароль, Google или Telegram.

Если порт 8000 занят:

```bash
API_PORT=8010 ./scripts/dev.sh
```

Проверить реальный вход/регистрацию локально:

```bash
DEMO_MODE=false ./scripts/dev.sh
```

Для просмотра заполненной недельной лиги в демо:

```bash
cd backend
uv run python ../scripts/seed_rating_demo.py
```

### Backend

```bash
cd backend
cp .env.example .env
uv sync

cd ..
docker compose up -d db
cd backend

uv run alembic upgrade head
uv run uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Открыть: https://localhost:5273

### Перед запуском для пользователей

- `DEMO_MODE=false` — вход через email/пароль, Google или Telegram.
- Задать публичный домен: `python3 scripts/set_public_url.py https://your-domain`.
- Проверить `AI_CORS_ORIGINS`, `TELEGRAM_REDIRECT_URI`, `APP_PUBLIC_URL`.
- Задать сильные `SESSION_SECRET` и `POSTGRES_PASSWORD`.
- Убедиться, что пароль PostgreSQL совпадает с существующим volume `pgdata`.
- `ADMIN_USER_IDS` — UUID администраторов через запятую. Даёт доступ к `/api/v1/admin/pro-interest` и CSV.
- Применить миграции: `docker compose up -d` (API сам выполнит `alembic upgrade head`).
- Проверить: `curl -fsS https://your-domain/ready`.

Демо-скрипт `seed_rating_demo.py` в production не запускать: он создаёт
фейковых участников лиги.

## API

- `/api/v1/auth/*` — регистрация и вход (email/пароль, Google, Telegram), подтверждение email, сброс/смена пароля, выход со всех устройств, удаление аккаунта, согласие на обработку ПДн и онбординг.
- `/api/v1/ai/*` — модели и AI-стрим.
- `/api/v1/interviews/*` — интервью и история чатов.
- `/api/v1/resumes/*` — загрузка, анализ и история резюме.
- `/api/v1/tests/*` — тесты, попытки и рейтинг (`/tests/rating/me`).
- `/api/v1/rating/*` — недельная лига, intro и отказ от лиг.
- `/api/v1/pro-interest/*` — Fake Door «Хочу Pro».
- `/api/v1/admin/pro-interest*` — список нажавших и CSV, только для `ADMIN_USER_IDS`.
- `/api/v1/profile/*` — профиль.

Проверки:

- `/health` — liveness.
- `/ready` — API и подключение к БД.
- `/docs` — Swagger.

## Проверки

```bash
cd backend
uv run pytest -q

cd frontend
npm run lint
npm run build

docker compose config --quiet
```

## Ограничения под 1 GB

| Параметр | Значение по умолчанию |
| --- | --- |
| Uvicorn workers | 1 |
| `--limit-concurrency` | 20 |
| `DATABASE_POOL_SIZE` | 5 |
| `DATABASE_MAX_OVERFLOW` | 2 |
| PostgreSQL `shared_buffers` | 128 MB |
| PostgreSQL `max_connections` | 20 |
| `AI_RATE_LIMIT_REQUESTS` | 30 за 60 с на пользователя |
| `RESUME_PARSE_CONCURRENCY` | 1 |
| Лимит тела запроса (Caddy) | 16 MB |

Rate limit хранится в памяти процесса. Это корректно только при одном
Uvicorn worker; при масштабировании нужен Redis.

## Текущий статус

- Каталог: 8 языков по 300 вопросов. При старте API синхронизирует каталог и добавляет недостающие языки/наборы/вопросы без сброса попыток.
- Пресеты готовых резюме убраны: только свой текст или PDF/DOCX.
- AI, интервью, резюме и тесты работают через backend.
- Недельные лиги: группы до 20, повышение/понижение, отдельная вкладка «Рейтинг».
- В тестах и профиле показываются общие баллы, в рейтинге — баллы за неделю.
- Баллы за тесты копятся в `rating_events`, агрегат и место в лиге — в `user_ratings`.
- PostgreSQL подключён, схема управляется Alembic.
- Авторизация через email/пароль, Google и Telegram, сессия в HttpOnly cookie.
- Подтверждение email, сброс и смена пароля, выход со всех устройств и удаление аккаунта.
- Согласие на обработку персональных данных (`ConsentPage`, `CONSENT_VERSION`), документы `frontend/public/privacy.html` и `terms.html`.
- Экран «Настройки»: направление/грейд, статус email, смена пароля, сессии, удаление аккаунта, документы.
- В dev письма печатаются в лог (`EMAIL_BACKEND=console`); в production нужен SMTP.
- Без авторизации приложение показывает только страницу входа.
- TTS пока использует клиентские ключи.
