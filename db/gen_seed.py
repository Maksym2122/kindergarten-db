import random
import hashlib
import base64
from datetime import date, timedelta
from pathlib import Path
rng = random.Random(42)
sql = ['BEGIN;']

def value(v):
    if v is None:
        return 'NULL'
    if isinstance(v, bool):
        return 'TRUE' if v else 'FALSE'
    if isinstance(v, (int, float)):
        return str(v)
    return "'" + str(v).replace("'", "''") + "'"

def insert(table, columns, rows):
    sql.append(f"\nINSERT INTO {table} ({', '.join(columns)}) VALUES")
    lines = ['(' + ', '.join((value(v) for v in row)) + ')' for row in rows]
    sql.append(',\n'.join((', '.join(lines[i:i + 4]) for i in range(0, len(lines), 4))) + ';')

def hash_password(password, salt):
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 600000)
    return f'pbkdf2_sha256$600000${salt}${base64.b64encode(dk).decode()}'
categories = [(1, 'ранній вік', 2, 3), (2, 'молодший вік', 3, 4), (3, 'середній вік', 4, 5), (4, 'старший вік', 5, 7)]
insert('age_categories', ['id', 'name', 'min_age', 'max_age'], categories)
groups = [(1, 'Сонечко', 1, '101', 15, 13), (2, 'Зайчики', 2, '102', 20, 17), (3, 'Ромашка', 3, '201', 20, 18), (4, 'Барвінок', 3, '202', 20, 16), (5, 'Калинка', 4, '203', 20, 19), (6, 'Веселка', 4, '204', 20, 18)]
insert('groups', ['id', 'name', 'age_category_id', 'room', 'capacity'], [g[:5] for g in groups])
positions = [(1, 'Директор', 18000), (2, 'Вихователь', 12000), (3, 'Помічник вихователя', 9000), (4, 'Бухгалтер', 14000), (5, 'Медична сестра', 11000), (6, 'Кухар', 10000), (7, 'Музичний керівник', 11000), (8, 'Завідувач господарства', 10000)]
insert('positions', ['id', 'title', 'base_salary'], positions)
surnames = ['Шевченко', 'Бондаренко', 'Коваленко', 'Ткаченко', 'Кравченко', 'Мельник', 'Олійник', 'Петренко', 'Савченко', 'Гончаренко', 'Марченко', 'Поліщук', 'Пономаренко', 'Гаврилюк', 'Павленко', 'Левченко', 'Захарченко', 'Костенко', 'Романюк', 'Кириленко']
male_names = ['Олександр', 'Артем', 'Максим', 'Богдан', 'Дмитро', 'Назар', 'Роман', 'Остап', 'Михайло', 'Ярослав', 'Андрій', 'Захар']
female_names = ['Анна', 'Марія', 'Софія', 'Вікторія', 'Дарина', 'Аліса', 'Злата', 'Ангеліна', 'Вероніка', 'Катерина', 'Єва', 'Ярина']
staff = [(1, 'Мельник', 'Олена', 'Іванівна', 1), (2, 'Кириленко', 'Ірина', 'Петрівна', 2), (3, 'Бєляєва', 'Наталія', 'Олександрівна', 4)]
for i in range(4, 25):
    if i <= 14:
        position = 2
    elif i <= 20:
        position = 3
    elif i == 21:
        position = 5
    elif i == 22:
        position = 6
    elif i == 23:
        position = 7
    else:
        position = 8
    staff.append((i, rng.choice(surnames), rng.choice(female_names), 'Іванівна', position))
staff_rows = []
for row in staff:
    i = row[0]
    staff_rows.append(row + (f'+38067001{i:04d}', f'staff{i}@example.com', date(2024, 9, 1), True))
insert('staff', ['id', 'last_name', 'first_name', 'patronymic', 'position_id', 'phone', 'email', 'hire_date', 'is_active'], staff_rows)
educators = [2] + list(range(4, 15))
assistants = list(range(15, 21))
group_staff = []
for i in range(6):
    group_staff.extend([(i + 1, educators[i * 2], 'вихователь'), (i + 1, educators[i * 2 + 1], 'вихователь'), (i + 1, assistants[i], 'помічник вихователя')])
insert('group_staff', ['group_id', 'staff_id', 'role'], group_staff)
known_children = {30: ('Поліщук', 'Ангеліна', 'ж'), 27: ('Гончаренко', 'Остап', 'ч'), 65: ('Савченко', 'Святослав', 'ч'), 73: ('Петренко', 'Назар', 'ч'), 81: ('Пономаренко', 'Михайло', 'ч'), 86: ('Марченко', 'Аліса', 'ж'), 92: ('Кравченко', 'Богдан', 'ч'), 100: ('Гаврилюк', 'Остап', 'ч'), 38: ('Бондаренко', 'Олександр', 'ч'), 33: ('Гаврилюк', 'Анна', 'ж'), 32: ('Гончаренко', 'Вероніка', 'ж'), 35: ('Гончаренко', 'Ярина', 'ж'), 36: ('Захарченко', 'Марія', 'ж'), 41: ('Коваленко', 'Злата', 'ж'), 45: ('Кравченко', 'Єва', 'ж'), 42: ('Кравченко', 'Ірина', 'ж'), 48: ('Марченко', 'Катерина', 'ж'), 43: ('Марченко', 'Ярослав', 'ч'), 39: ('Мельник', 'Поліна', 'ж'), 47: ('Мельник', 'Ярина', 'ж')}
known_children.update({1: ('Бондаренко', 'Мілана', 'ж'), 2: ('Вовк', 'Дарина', 'ж'), 3: ('Гончаренко', 'Захар', 'ч'), 4: ('Костенко', 'Олександр', 'ч'), 5: ('Левченко', 'Вікторія', 'ж'), 6: ('Левченко', 'Роман', 'ч'), 7: ('Левченко', 'Ярослав', 'ч'), 8: ('Лисенко', 'Аліса', 'ж'), 9: ('Литвиненко', 'Марія', 'ж'), 11: ('Олійник', 'Михайло', 'ч'), 10: ('Петренко', 'Артем', 'ч'), 12: ('Романюк', 'Софія', 'ж'), 13: ('Савченко', 'Остап', 'ч')})
known_contacts = {38: ('2021-09-21', 'Леся', '+380504526995'), 33: ('2022-06-22', 'Світлана', '+380509844201'), 32: ('2022-04-19', 'Марина', '+380502316882'), 35: ('2022-07-31', 'Тетяна', '+380509595052'), 36: ('2022-05-30', 'Вікторія', '+380503383855'), 41: ('2022-06-16', 'Леся', '+380508041453'), 45: ('2021-11-07', 'Катерина', '+380503066673'), 42: ('2021-12-02', 'Анастасія', '+380509905985'), 48: ('2022-07-03', 'Тетяна', '+380504508922'), 43: ('2021-12-12', 'Людмила', '+380504597497'), 39: ('2022-05-20', 'Леся', '+380505666099'), 47: ('2022-05-01', 'Юлія', '+380503941707')}
known_children[42] = ('Кравченко', 'Ярина', 'ж')
children = []
child_groups = {}
child_id = 1
for group in groups:
    group_id, _, category_id, _, _, count = group
    age = categories[category_id - 1][2]
    for _ in range(count):
        gender = rng.choice(['ч', 'ж'])
        last_name = rng.choice(surnames)
        first_name = rng.choice(male_names if gender == 'ч' else female_names)
        if child_id in known_children:
            last_name, first_name, gender = known_children[child_id]
        birth_date = date(2026 - age, rng.randint(1, 8), rng.randint(1, 28))
        if child_id in known_contacts:
            birth_date = date.fromisoformat(known_contacts[child_id][0])
        patronymic = 'Олександрович' if gender == 'ч' else 'Олександрівна'
        children.append((child_id, last_name, first_name, patronymic, birth_date, gender, group_id, date(2026, 9, 1), None, f'м. Львів, буд. {rng.randint(1, 100)}'))
        child_groups[child_id] = group_id
        child_id += 1
insert('children', ['id', 'last_name', 'first_name', 'patronymic', 'birth_date', 'gender', 'group_id', 'enrollment_date', 'leave_date', 'address'], children)
parents = []
child_parent = []
parent_id = 1
for child in children:
    cid = child[0]
    last_name = child[1]
    relations = ['мати']
    if cid <= 72:
        relations.append('батько')
    for relation in relations:
        first_name = rng.choice(female_names if relation == 'мати' else male_names)
        phone = f'+38063000{parent_id:04d}'
        if relation == 'мати' and cid in known_contacts:
            _, first_name, phone = known_contacts[cid]
        parents.append((parent_id, last_name, first_name, None, phone, f'parent{parent_id}@example.com', None))
        child_parent.append((cid, parent_id, relation))
        parent_id += 1
insert('parents', ['id', 'last_name', 'first_name', 'patronymic', 'phone', 'email', 'workplace'], parents)
insert('child_parent', ['child_id', 'parent_id', 'relation'], child_parent)
meal_rates = []
for category_id in range(1, 5):
    old_rate = 42 if category_id == 1 else 52
    new_rate = 46 if category_id == 1 else 57
    meal_rates.extend([(category_id, old_rate, date(2025, 9, 1)), (category_id, new_rate, date(2026, 9, 1))])
insert('meal_rates', ['age_category_id', 'daily_rate', 'valid_from'], meal_rates)
workdays = {9: [], 10: [], 11: []}
day = date(2026, 9, 1)
while day <= date(2026, 11, 30):
    if day.weekday() < 5 and day != date(2026, 10, 14):
        workdays[day.month].append(day)
    day += timedelta(days=1)
fixed_attendance = {(1, 9): (17, 4, 1), (1, 10): (16, 4, 1), (1, 11): (18, 1, 2), (30, 9): (21, 0, 1), (30, 10): (19, 1, 1), (30, 11): (19, 0, 2), (75, 9): (18, 1, 3), (75, 10): (16, 4, 1), (75, 11): (17, 1, 3)}
november_debtors = {2: 19, 100: 20, 73: 19, 81: 19, 86: 19, 30: 19, 92: 19, 27: 18, 65: 18}
available = [i for i in range(14, 102) if i not in november_debtors and i != 75]
rng.shuffle(available)
for i in range(6):
    november_debtors[available.pop()] = 18
for i in range(4):
    november_debtors[available.pop()] = 17
for i in range(16):
    november_debtors[available.pop()] = 16
fees, counts, attendance, monthly = ({}, {}, [], [])
for cid in child_groups:
    rate = 46 if child_groups[cid] == 1 else 57
    for month, days in workdays.items():
        key = (cid, month)
        if key in fixed_attendance:
            p, h, a = fixed_attendance[key]
        else:
            p = november_debtors[cid] if month == 11 and cid in november_debtors else rng.randint(len(days) - 3, len(days))
            h = rng.randint(0, len(days) - p)
            a = len(days) - p - h
        counts[key] = [p, h, a]
        fees[key] = p * rate
sick_ids = [2, 10, 12] + [cid for cid in child_groups if cid > 13 and counts[cid, 11][1] > 0][:6]
absent_ids = [13] + [cid for cid in child_groups if cid > 13 and cid not in sick_ids and counts[cid, 11][2] > 0][:2]
for cid in child_groups:
    for month, days in workdays.items():
        p, h, a = counts[cid, month]
        statuses = list('P' * p + 'S' * h + 'A' * a)
        rng.shuffle(statuses)
        if month == 11:
            last = 'S' if cid in sick_ids else 'A' if cid in absent_ids else 'P'
            statuses.remove(last)
            statuses.append(last)
        monthly.append((cid, date(2026, month, 1), ''.join(statuses)))
        for day, status in zip(days, statuses):
            attendance.append((cid, day, {'P': 'присутній', 'S': 'хворіє', 'A': 'відсутній'}[status]))
sql.append("\nWITH calendar AS (\n    SELECT d::date AS day, date_trunc('month',d)::date AS period,\n           row_number() OVER (PARTITION BY date_trunc('month',d) ORDER BY d)::int AS n\n    FROM generate_series(DATE '2026-09-01', DATE '2026-11-30', INTERVAL '1 day') d\n    WHERE extract(isodow FROM d) < 6 AND d::date <> DATE '2026-10-14'\n), marks(child_id, period, codes) AS (VALUES")
for i in range(0, len(monthly), 5):
    sql.append(', '.join((f"({cid}, DATE '{period}', '{codes}')" for cid, period, codes in monthly[i:i + 5])) + (',' if i + 5 < len(monthly) else ''))
sql.append("), expanded AS (\n    SELECT child_id, day, substr(codes,n,1) AS code\n    FROM marks JOIN calendar USING (period)\n)\nINSERT INTO attendance (child_id, day, status, note)\nSELECT child_id, day,\n    CASE code WHEN 'P' THEN 'присутній' WHEN 'S' THEN 'хворіє' ELSE 'відсутній' END,\n    CASE code WHEN 'S' THEN 'довідка' WHEN 'A' THEN 'за заявою батьків' END\nFROM expanded;")
payment_keys = []
for month in [9, 10]:
    for cid in range(1, 102):
        payment_keys.append((cid, month))
rng.shuffle(payment_keys)
payment_keys = payment_keys[:191]
for cid in range(1, 102):
    if cid not in november_debtors:
        payment_keys.append((cid, 11))
amounts = {key: fees[key] for key in payment_keys}
target_total = 250523
difference = sum(amounts.values()) - target_total
if difference < 0:
    raise ValueError('Недостатня сума нарахувань для контрольної суми')
for key in payment_keys:
    if difference == 0:
        break
    if key[1] == 11:
        continue
    reduction = min(difference, amounts[key] - 1)
    amounts[key] -= reduction
    difference -= reduction
assert difference == 0
sql.append('\nINSERT INTO payments (child_id, period, amount, paid_at, method) VALUES')
payment_lines = []
for cid, month in sorted(payment_keys):
    period = date(2026, month, 1)
    paid_at = f'2026-{month:02d}-25 12:00:00'
    fee = fees[cid, month]
    amount = amounts[cid, month]
    reduction = fee - amount
    expression = f"fn_monthly_fee({cid}, '{period}')"
    if reduction:
        expression += f' - {reduction}'
    payment_lines.append(f"({cid}, '{period}', {expression}, '{paid_at}', 'безготівково')")
sql.append(',\n'.join((', '.join(payment_lines[i:i + 4]) for i in range(0, len(payment_lines), 4))) + ';')
users = [('admin', hash_password('Admin2026!', 'kindergarten_admin_2026'), 'адміністратор', 1), ('kyrylenko', hash_password('Vyhovatel1', 'kindergarten_teacher_2026'), 'вихователь', 2), ('buh_belyaieva', hash_password('Buh2026', 'kindergarten_accountant_2026'), 'бухгалтер', 3)]
insert('app_users', ['login', 'password_hash', 'role', 'staff_id'], users)
for table in ['age_categories', 'groups', 'positions', 'staff', 'children', 'parents']:
    sql.append(f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), (SELECT MAX(id) FROM {table}));")
total_debt = sum((fees[cid, 11] for cid in november_debtors))
last_day = [row for row in attendance if row[1] == date(2026, 11, 30)]
present_last = sum((row[2] == 'присутній' for row in last_day))
sick_last = sum((row[2] == 'хворіє' for row in last_day))
assert len(groups) == 6
assert len(children) == 101
assert len(parents) == 173
assert len(staff) == 24
assert sum(map(len, workdays.values())) == 64
assert len(attendance) == 6464
assert len(payment_keys) == 257
assert sum(amounts.values()) == 250523
assert len(november_debtors) == 35
assert total_debt == 34105
assert present_last == 89
assert sick_last == 9
sql.append('\nCOMMIT;')
output = Path(__file__).with_name('03_seed.sql')
output.write_text('\n'.join(sql), encoding='utf-8')
print('03_seed.sql створено')
print('Груп:', len(groups))
print('Дітей:', len(children))
print('Батьків:', len(parents))
print('Працівників:', len(staff))
print('Відміток:', len(attendance))
print('Оплат:', len(payment_keys))
print('Сума оплат:', sum(amounts.values()))
print('Боржників:', len(november_debtors))
print('Загальний борг:', total_debt)
print('Присутні 30.11.2026:', present_last)
print('Хворіють 30.11.2026:', sick_last)
