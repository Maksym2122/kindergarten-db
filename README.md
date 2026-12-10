
# Інформаційна система «Дитячий садок»

Курсова робота з дисципліни «Бази даних».

**Виконав:** Носко Максим Віталійович  
**Група:** ФЕП-21  
**Університет:** Львівський національний університет імені Івана Франка

## Опис проєкту

Інформаційна система для автоматизації обліку дітей, батьків, працівників, відвідуваності та оплати харчування в закладі дошкільної освіти.

Основна бізнес-логіка реалізована на рівні PostgreSQL за допомогою функцій, тригерів, представлень та обмежень цілісності.

## Функціональні можливості

- Облік дітей та їхніх батьків.
- Облік працівників і розподіл за групами.
- Контроль наповненості груп та віку дітей.
- Ведення табеля відвідуваності.
- Формування місячної статистики відвідуваності.
- Розрахунок плати за харчування.
- Реєстрація оплат та перегляд заборгованості.
- Авторизація та розмежування прав доступу.

## Технології

- PostgreSQL 16
- Python 3.12
- FastAPI
- SQLAlchemy 2.0
- Pydantic 2
- PyJWT
- Jinja2
- HTML, CSS, JavaScript
- Docker Compose
- Pytest

## База даних

База даних складається з 12 таблиць:

- `age_categories` — вікові категорії;
- `groups` — групи;
- `positions` — посади;
- `staff` — працівники;
- `group_staff` — закріплення працівників за групами;
- `children` — діти;
- `parents` — батьки;
- `child_parent` — зв'язки дітей та батьків;
- `attendance` — відвідуваність;
- `meal_rates` — тарифи на харчування;
- `payments` — оплати;
- `app_users` — облікові записи користувачів.

Для демонстрації роботи системи підготовлено тестові дані за вересень — листопад 2026 року.

| Дані | Кількість |
|---|---:|
| Групи | 6 |
| Діти | 101 |
| Батьки | 173 |
| Працівники | 24 |
| Відмітки відвідуваності | 6464 |
| Оплати | 257 |

## Структура проєкту

```text
kindergarten/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   ├── routers/
│   │   ├── auth.py
│   │   ├── children.py
│   │   ├── directory.py
│   │   ├── attendance.py
│   │   ├── payments.py
│   │   └── pages.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── login.html
│   │   ├── index.html
│   │   ├── children.html
│   │   ├── attendance.html
│   │   └── debts.html
│   └── static/
│       └── style.css
├── db/
│   ├── 01_schema.sql
│   ├── 02_logic.sql
│   ├── 03_seed.sql
│   ├── 04_tests.sql
│   └── gen_seed.py
├── tests/
│   ├── conftest.py
│   └── test_api.py
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Запуск проєкту

Для запуску необхідні Python 3.12 та Docker.

### 1. Запуск PostgreSQL

```powershell
docker compose up -d
```

Під час першого запуску автоматично створюються таблиці, функції, представлення, тригери та тестові дані.

### 2. Створення віртуального оточення

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Налаштування змінних оточення

```powershell
Copy-Item .env.example .env
```

Приклад вмісту файлу `.env`:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/kindergarten
SECRET_KEY=your-secret-key
TOKEN_TTL_MINUTES=480
```

Перед запуском необхідно замінити SECRET_KEY на власний довгий випадковий рядок.

### 4. Запуск застосунку

```powershell
uvicorn app.main:app --reload
```

- Вебінтерфейс: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Тестові облікові записи

| Роль | Логін | Пароль |
|---|---|---|
| Адміністратор | admin | Admin2026! |
| Вихователь | kyrylenko | Vyhovatel1 |
| Бухгалтер | buh_belyaieva | Buh2026 |

Паролі зберігаються у вигляді хешів PBKDF2-SHA256. Для автентифікації використовуються JWT-токени.

Облікові записи призначені лише для демонстрації роботи системи.

## Тестування

### Перевірка бази даних

```powershell
docker compose cp db/04_tests.sql db:/tmp/04_tests.sql
docker compose exec -T db psql -U postgres -d kindergarten -v ON_ERROR_STOP=1 -f /tmp/04_tests.sql
```

### Підготовка тестової бази

```powershell
docker compose exec -T db psql -U postgres -d postgres -c "CREATE DATABASE kindergarten_test;"
docker compose exec -T db psql -U postgres -d kindergarten_test -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/01_schema.sql
docker compose exec -T db psql -U postgres -d kindergarten_test -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/02_logic.sql
docker compose exec -T db psql -U postgres -d kindergarten_test -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/03_seed.sql
```

Ці команди виконуються один раз для створення окремої тестової бази.

### Запуск тестів API

```powershell
$env:DATABASE_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/kindergarten_test"
python -m pytest -v
Remove-Item Env:DATABASE_URL
```

Набір містить 20 автоматичних тестів REST API. Тести перевіряють авторизацію, права доступу, обмеження бази даних, відвідуваність, розрахунок плати за харчування та реєстрацію оплат.

## Зупинка проєкту

Для зупинки сервера необхідно натиснути Ctrl+C.

Для зупинки контейнера PostgreSQL:

```powershell
docker compose down
```

Дані зберігаються у Docker volume.
