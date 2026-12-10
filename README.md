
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

База даних складається з 12 таблиць, нормалізованих до третьої нормальної форми (3НФ):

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
| Робочі дні | 64 |
| Відмітки відвідуваності | 6464 |
| Оплати | 257 |
| Загальна сума оплат, грн | 250523 |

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
├── docs/
│   └── screenshots/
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

Для запуску необхідні Python 3.12, Docker та Docker Compose.

### 1. Клонування репозиторію

```bash
git clone https://github.com/Maksym2122/kindergarten-db.git
cd kindergarten-db
```

### 2. Запуск PostgreSQL

```bash
docker compose up -d
```

Під час першого запуску з порожнім Docker volume автоматично створюються таблиці, функції, представлення, тригери та тестові дані.

### 3. Створення віртуального оточення

Для Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Для Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 4. Налаштування змінних оточення

Для Windows:

```powershell
Copy-Item .env.example .env
```

Для Linux:

```bash
cp .env.example .env
```

Приклад вмісту файлу `.env`:

```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/kindergarten
SECRET_KEY=your-secret-key
TOKEN_TTL_MINUTES=480
```

Перед запуском необхідно замінити `SECRET_KEY` на власний довгий випадковий рядок.

Для генерації випадкового ключа можна використати команду:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Файл `.env` не повинен додаватися до Git-репозиторію.

### 5. Запуск застосунку

```bash
uvicorn app.main:app --reload
```

Після запуску доступні:

- Вебінтерфейс: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Тестові облікові записи

| Роль | Логін | Пароль |
|---|---|---|
| Адміністратор | admin | Admin2026! |
| Вихователь | kyrylenko | Vyhovatel1 |
| Бухгалтер | buh_belyaieva | Buh2026 |

Паролі зберігаються у вигляді хешів PBKDF2-HMAC-SHA256 із 600 000 ітерацій. Для автентифікації використовуються JWT-токени.

Облікові записи призначені лише для демонстрації роботи системи.

### Розмежування прав доступу

| Функціональність | Адміністратор | Вихователь | Бухгалтер |
|---|---|---|---|
| Перегляд дітей | Усі групи | Закріплені групи | Усі групи |
| Редагування даних дітей | Так | Ні | Ні |
| Перегляд наповненості груп | Так | Так | Так |
| Перегляд відвідуваності | Усі групи | Закріплені групи | Усі групи |
| Ведення відвідуваності | Усі групи | Закріплені групи | Ні |
| Місячна статистика відвідуваності | Усі групи | Закріплені групи | Усі групи |
| Розрахунок плати за харчування | Усі групи | Закріплені групи | Усі групи |
| Перегляд заборгованості | Так | Ні | Так |
| Реєстрація оплат | Так | Ні | Так |
| Перегляд працівників | Так | Ні | Так |

Обмеження доступу реалізовані на рівні REST API та вебінтерфейсу. Вихователь має доступ до індивідуальних даних дітей лише закріплених за ним груп.

## Тестування

### Перевірка бази даних

```bash
docker compose cp db/04_tests.sql db:/tmp/04_tests.sql
docker compose exec -T db psql -U postgres -d kindergarten -v ON_ERROR_STOP=1 -f /tmp/04_tests.sql
```

Набір містить 11 SQL-тестів, які перевіряють обмеження цілісності, роботу тригерів, контроль місткості груп, вікові обмеження, відвідуваність, розрахунок плати за харчування та заборгованості.

Тестування виконується в межах транзакції з подальшим відкатом змін.

### Підготовка тестової бази

Для тестування REST API використовується окрема база даних `kindergarten_test`.

```bash
docker compose exec -T db psql -U postgres -d postgres -c "CREATE DATABASE kindergarten_test;"
docker compose exec -T db psql -U postgres -d kindergarten_test -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/01_schema.sql
docker compose exec -T db psql -U postgres -d kindergarten_test -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/02_logic.sql
docker compose exec -T db psql -U postgres -d kindergarten_test -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/03_seed.sql
```

Ці команди виконуються один раз для створення окремої тестової бази. Якщо база вже створена та заповнена, повторно виконувати їх не потрібно.

### Запуск тестів API

Для Windows:

```powershell
$env:DATABASE_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/kindergarten_test"
python -m pytest -v
Remove-Item Env:DATABASE_URL
```

Для Linux:

```bash
export DATABASE_URL="postgresql+psycopg2://postgres:postgres@localhost:5432/kindergarten_test"
python -m pytest -v
unset DATABASE_URL
```

Набір містить 20 автоматичних тестів REST API. Тести перевіряють авторизацію, права доступу, обмеження бази даних, відвідуваність, розрахунок плати за харчування та реєстрацію оплат.

## Оптимізація запитів

Для прискорення пошуку та формування звітів у базі даних створено індекси:

- `idx_attendance_day`;
- `idx_children_group`;
- `idx_children_name`;
- `idx_payments_child_per`;
- `idx_staff_position`.

Ефективність індексів перевірено за допомогою `EXPLAIN ANALYZE` на прикладі вибірки відвідуваності за 30.11.2026.

| План виконання | Час виконання, мс |
|---|---:|
| Index Scan | 0,107 |
| Seq Scan | 0,717 |

У проведеному вимірюванні використання індексу прискорило виконання запиту приблизно у 6,7 раза. Час виконання може відрізнятися залежно від обладнання та навантаження на систему.

## Скріншоти системи

### Авторизація

![Авторизація](docs/screenshots/login.png)

### Головна сторінка

![Головна сторінка](docs/screenshots/dashboard.png)

### Облік дітей

![Облік дітей](docs/screenshots/children.png)

### Табель відвідуваності

![Табель відвідуваності](docs/screenshots/attendance.png)

### Заборгованість за харчування

![Заборгованість](docs/screenshots/debts.png)

### Документація REST API

![Swagger UI](docs/screenshots/swagger.png)

## Зупинка проєкту

Для зупинки сервера необхідно натиснути Ctrl+C.

Для зупинки контейнера PostgreSQL:

```bash
docker compose down
```

Дані зберігаються у Docker volume та залишаються доступними після повторного запуску контейнера.
