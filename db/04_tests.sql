
BEGIN;

-- Перевірка кількості записів
DO $$
BEGIN
    ASSERT (SELECT COUNT(*) FROM age_categories) = 4;
    ASSERT (SELECT COUNT(*) FROM groups) = 6;
    ASSERT (SELECT COUNT(*) FROM positions) = 8;
    ASSERT (SELECT COUNT(*) FROM staff) = 24;
    ASSERT (SELECT COUNT(*) FROM group_staff) = 18;
    ASSERT (SELECT COUNT(*) FROM children) = 101;
    ASSERT (SELECT COUNT(*) FROM parents) = 173;
    ASSERT (SELECT COUNT(*) FROM child_parent) = 173;
    ASSERT (SELECT COUNT(*) FROM attendance) = 6464;
    ASSERT (SELECT COUNT(*) FROM meal_rates) = 8;
    ASSERT (SELECT COUNT(*) FROM payments) = 257;
    ASSERT (SELECT COUNT(*) FROM app_users) = 3;

    RAISE NOTICE 'TEST 1: OK';
END;
$$;

-- Перевірка наповненості груп
DO $$
BEGIN
    ASSERT (
        SELECT SUM(children_count)
        FROM v_group_occupancy
    ) = 101;

    ASSERT (
        SELECT SUM(free_places)
        FROM v_group_occupancy
    ) = 14;

    ASSERT NOT EXISTS (
        SELECT 1 FROM v_group_occupancy
        WHERE children_count > capacity
    );

    RAISE NOTICE 'TEST 2: OK';
END;
$$;

-- Перевірка розрахунку віку
DO $$
BEGIN
    ASSERT fn_child_age(
        DATE '2022-05-15',
        DATE '2026-09-01'
    ) = 4;

    RAISE NOTICE 'TEST 3: OK';
END;
$$;

-- Перевірка місячної відвідуваності
DO $$
BEGIN
    ASSERT (
        SELECT present_days
        FROM v_monthly_attendance
        WHERE child_id = 1
          AND period = '2026-09-01'
    ) = 17;

    ASSERT (
        SELECT total_days
        FROM v_monthly_attendance
        WHERE child_id = 30
          AND period = '2026-10-01'
    ) = 21;

    RAISE NOTICE 'TEST 4: OK';
END;
$$;

-- Перевірка вартості харчування
DO $$
BEGIN
    ASSERT fn_monthly_fee(1, '2026-09-01') = 782;
    ASSERT fn_monthly_fee(30, '2026-10-01') = 1083;
    ASSERT fn_monthly_fee(75, '2026-11-01') = 969;

    RAISE NOTICE 'TEST 5: OK';
END;
$$;

-- Перевірка загальної суми оплат
DO $$
BEGIN
    ASSERT (SELECT SUM(amount) FROM payments) = 250523;

    RAISE NOTICE 'TEST 6: OK';
END;
$$;

-- Перевірка заборгованості
DO $$
BEGIN
    ASSERT (
        SELECT COUNT(*)
        FROM fn_debts('2026-11-01')
    ) = 35;

    ASSERT (
        SELECT SUM(debt)
        FROM fn_debts('2026-11-01')
    ) = 34105;

    ASSERT NOT EXISTS (
        SELECT 1 FROM fn_debts('2026-11-01')
        WHERE debt <= 0
    );

    RAISE NOTICE 'TEST 7: OK';
END;
$$;

-- Перевірка відвідуваності за день
DO $$
BEGIN
    ASSERT (
        SELECT COUNT(*) FROM attendance
        WHERE day = '2026-11-30'
          AND status = 'присутній'
    ) = 89;

    ASSERT (
        SELECT COUNT(*) FROM attendance
        WHERE day = '2026-11-30'
          AND status = 'хворіє'
    ) = 9;

    ASSERT (
        SELECT COUNT(*) FROM attendance
        WHERE day = '2026-11-30'
          AND status = 'відсутній'
    ) = 3;

    RAISE NOTICE 'TEST 8: OK';
END;
$$;

ROLLBACK;

SELECT 'ALL TESTS PASSED' AS result;
