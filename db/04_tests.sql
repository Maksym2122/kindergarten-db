
BEGIN;

CREATE TEMP TABLE test_results (
    id SERIAL PRIMARY KEY,
    test_name TEXT NOT NULL,
    result TEXT NOT NULL
);

-- Перевірка очікуваної помилки
CREATE OR REPLACE FUNCTION pg_temp.expect_error(
    p_name TEXT,
    p_sql TEXT,
    p_expected TEXT
)
RETURNS VOID
LANGUAGE plpgsql AS $$
BEGIN
    BEGIN
        EXECUTE p_sql;
    EXCEPTION WHEN OTHERS THEN
        IF strpos(SQLERRM, p_expected) > 0 THEN
            INSERT INTO test_results (test_name, result)
            VALUES (p_name, 'PASS');
            RETURN;
        ELSE
            INSERT INTO test_results (test_name, result)
            VALUES (p_name, 'FAIL: ' || SQLERRM);
            RETURN;
        END IF;
    END;

    INSERT INTO test_results (test_name, result)
    VALUES (p_name, 'FAIL: помилку не отримано');
END;
$$;


-- Перевірка логічної умови
CREATE OR REPLACE FUNCTION pg_temp.expect_true(
    p_name TEXT,
    p_condition BOOLEAN
)
RETURNS VOID
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO test_results (test_name, result)
    VALUES (
        p_name,
        CASE
            WHEN p_condition IS TRUE THEN 'PASS'
            ELSE 'FAIL'
        END
    );
END;
$$;


-- 1. Некоректна стать дитини
SELECT pg_temp.expect_error(
    'Некоректна стать дитини',
    $sql$
        INSERT INTO children (
            id, last_name, first_name,
            birth_date, gender
        )
        VALUES (
            -1, 'Тестовий', 'Іван',
            '2022-05-15', 'x'
        )
    $sql$,
    'children_gender_check'
);


-- 2. Повторний номер телефону
SELECT pg_temp.expect_error(
    'Дублювання телефону батьків',
    $sql$
        INSERT INTO parents (
            id, last_name, first_name, phone
        )
        SELECT
            -1, 'Тестовий', 'Іван', phone
        FROM parents
        ORDER BY id
        LIMIT 1
    $sql$,
    'parents_phone_key'
);


-- 3. Неіснуюча група
SELECT pg_temp.expect_error(
    'Неіснуюча група',
    $sql$
        INSERT INTO children (
            id, last_name, first_name,
            birth_date, gender, group_id
        )
        VALUES (
            -2, 'Тестовий', 'Іван',
            '2022-05-15', 'ч', 999
        )
    $sql$,
    'children_group_id_fkey'
);


-- 4. Повторна відмітка відвідуваності
SELECT pg_temp.expect_error(
    'Повторна відмітка відвідуваності',
    $sql$
        INSERT INTO attendance (
            id, child_id, day, status
        )
        VALUES (
            -1, 1, '2026-09-01', 'присутній'
        )
    $sql$,
    'attendance_child_id_day_key'
);


-- 5. Перевищення місткості групи
SELECT pg_temp.expect_error(
    'Перевищення місткості групи',
    $sql$
        INSERT INTO children (
            id, last_name, first_name,
            birth_date, gender,
            group_id, enrollment_date
        )
        VALUES
            (-3, 'Тестенко', 'Іван',
             '2024-06-01', 'ч', 1, '2026-12-01'),

            (-4, 'Тестенко', 'Петро',
             '2024-06-01', 'ч', 1, '2026-12-01'),

            (-5, 'Тестенко', 'Олег',
             '2024-06-01', 'ч', 1, '2026-12-01')
    $sql$,
    'Групу заповнено'
);


-- 6. Невідповідність віку дитини
SELECT pg_temp.expect_error(
    'Невідповідність віку дитини',
    $sql$
        INSERT INTO children (
            id, last_name, first_name,
            birth_date, gender,
            group_id, enrollment_date
        )
        VALUES (
            -6, 'Тестовий', 'Іван',
            '2024-03-01', 'ч',
            5, '2026-12-01'
        )
    $sql$,
    'Вік дитини'
);


-- 7. Відмітка у вихідний день
SELECT pg_temp.expect_error(
    'Відмітка у вихідний день',
    $sql$
        INSERT INTO attendance (
            id, child_id, day, status
        )
        VALUES (
            -2, 1, '2026-12-05', 'присутній'
        )
    $sql$,
    'вихідний день'
);


-- 8. Перевірка наповненості груп
SELECT pg_temp.expect_true(
    'Коректність наповненості груп',
    (SELECT COUNT(*) FROM v_group_occupancy) = 6
    AND NOT EXISTS (
        SELECT 1
        FROM v_group_occupancy
        WHERE children_count + free_places <> capacity
           OR free_places < 0
    )
);


-- 9. Перевірка нарахування плати
SELECT pg_temp.expect_true(
    'Коректність нарахування плати',
    fn_monthly_fee(30, DATE '2026-10-01') = (
        SELECT present_days * 57.00
        FROM v_monthly_attendance
        WHERE child_id = 30
          AND period = DATE '2026-10-01'
    )
);


-- 10. Перевірка заборгованості
SELECT pg_temp.expect_true(
    'Коректність заборгованості',
    EXISTS (
        SELECT 1
        FROM fn_debts(DATE '2026-11-01')
    )
    AND NOT EXISTS (
        SELECT 1
        FROM fn_debts(DATE '2026-11-01')
        WHERE debt <= 0
           OR debt <> accrued - paid
    )
);


-- 11. Кількість робочих днів у жовтні
SELECT pg_temp.expect_true(
    'Кількість днів відвідуваності за жовтень',
    (
        SELECT COUNT(*)
        FROM v_monthly_attendance
        WHERE period = DATE '2026-10-01'
    ) = 101
    AND NOT EXISTS (
        SELECT 1
        FROM v_monthly_attendance
        WHERE period = DATE '2026-10-01'
          AND (
              present_days + sick_days + absent_days <> 21
              OR total_days <> 21
          )
    )
);


-- Результати тестування
SELECT id, test_name, result
FROM test_results
ORDER BY id;

SELECT
    COUNT(*) AS total,
    COUNT(*) FILTER (WHERE result = 'PASS') AS passed,
    COUNT(*) FILTER (WHERE result <> 'PASS') AS failed
FROM test_results;


-- Підсумкова перевірка
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM test_results
        WHERE result <> 'PASS'
    ) OR (SELECT COUNT(*) FROM test_results) <> 11 THEN
        RAISE EXCEPTION 'SQL TESTS FAILED';
    END IF;

    RAISE NOTICE 'ALL 11 TESTS PASSED';
END;
$$;

ROLLBACK;
