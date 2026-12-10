
BEGIN;

-- Допоміжна функція обчислення віку дитини
CREATE OR REPLACE FUNCTION fn_child_age(
    p_birth_date DATE,
    p_on_date DATE
)
RETURNS INT LANGUAGE sql IMMUTABLE AS $$
    SELECT EXTRACT(YEAR FROM age(p_on_date, p_birth_date))::INT;
$$;


-- Заповненість груп
CREATE VIEW v_group_occupancy AS
SELECT
    g.id,
    g.name AS group_name,
    ac.name AS age_category,
    g.room,
    g.capacity,
    COUNT(c.id)::INT AS children_count,
    g.capacity - COUNT(c.id)::INT AS free_places
FROM groups g
JOIN age_categories ac ON ac.id = g.age_category_id
LEFT JOIN children c
    ON c.group_id = g.id
    AND c.leave_date IS NULL
GROUP BY g.id, g.name, ac.name, g.room, g.capacity;


-- Відвідуваність за місяць
CREATE VIEW v_monthly_attendance AS
SELECT
    child_id,
    date_trunc('month', day)::DATE AS period,
    COUNT(*) FILTER (
        WHERE status = 'присутній'
    )::INT AS present_days,
    COUNT(*) FILTER (
        WHERE status = 'хворіє'
    )::INT AS sick_days,
    COUNT(*) FILTER (
        WHERE status = 'відсутній'
    )::INT AS absent_days,
    COUNT(*)::INT AS total_days
FROM attendance
GROUP BY child_id, date_trunc('month', day)::DATE;


-- Повна інформація про дітей
CREATE VIEW v_children_full AS
SELECT
    c.id,
    c.last_name,
    c.first_name,
    c.patronymic,
    c.birth_date,
    fn_child_age(c.birth_date, CURRENT_DATE) AS age,
    c.gender,
    c.group_id,
    g.name AS group_name,
    c.enrollment_date,
    c.leave_date,
    c.address,
    p.parent_name,
    p.parent_phone
FROM children c
LEFT JOIN groups g ON g.id = c.group_id
LEFT JOIN LATERAL (
    SELECT
        concat_ws(' ', pr.last_name, pr.first_name) AS parent_name,
        pr.phone AS parent_phone
    FROM child_parent cp
    JOIN parents pr ON pr.id = cp.parent_id
    WHERE cp.child_id = c.id
    ORDER BY
        CASE WHEN cp.relation = 'мати' THEN 0 ELSE 1 END,
        pr.id
    LIMIT 1
) p ON TRUE
WHERE c.leave_date IS NULL;


-- Нарахування батьківської плати
CREATE OR REPLACE FUNCTION fn_monthly_fee(p_child_id INT, p_period DATE)
RETURNS NUMERIC LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_days INT;
    v_rate NUMERIC(8,2);
    v_month DATE := date_trunc('month', p_period)::DATE;
BEGIN
    SELECT COUNT(*) INTO v_days
    FROM attendance
    WHERE child_id = p_child_id
      AND status = 'присутній'
      AND day >= v_month AND day < v_month + INTERVAL '1 month';

    SELECT mr.daily_rate INTO v_rate
    FROM children c
    JOIN groups g      ON g.id = c.group_id
    JOIN meal_rates mr ON mr.age_category_id = g.age_category_id
    WHERE c.id = p_child_id AND mr.valid_from <= v_month
    ORDER BY mr.valid_from DESC
    LIMIT 1;

    IF v_rate IS NULL THEN
        RAISE EXCEPTION 'Для дитини % не знайдено ставку харчування', p_child_id;
    END IF;
    RETURN v_days * v_rate;
END;
$$;


-- Перелік боржників за місяць
CREATE OR REPLACE FUNCTION fn_debts(p_period DATE)
RETURNS TABLE (
    child_id INT,
    child_name TEXT,
    group_name VARCHAR(50),
    accrued NUMERIC,
    paid NUMERIC,
    debt NUMERIC
)
LANGUAGE sql STABLE AS $$
    WITH amounts AS (
        SELECT
            c.id AS child_id,
            concat_ws(' ', c.last_name, c.first_name) AS child_name,
            g.name AS group_name,
            fn_monthly_fee(c.id, p_period) AS accrued,
            COALESCE((
                SELECT SUM(p.amount)
                FROM payments p
                WHERE p.child_id = c.id
                  AND p.period = date_trunc('month', p_period)::DATE
            ), 0) AS paid
        FROM children c
        JOIN groups g ON g.id = c.group_id
        WHERE c.leave_date IS NULL
    )
    SELECT
        a.child_id,
        a.child_name,
        a.group_name,
        a.accrued,
        a.paid,
        a.accrued - a.paid AS debt
    FROM amounts a
    WHERE a.accrued > a.paid
    ORDER BY debt DESC, a.child_id;
$$;


-- Перевірка місткості групи та віку дитини
CREATE OR REPLACE FUNCTION trg_check_group()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_cnt INT;
    v_cap SMALLINT;
    v_min SMALLINT;
    v_max SMALLINT;
    v_age INT;
BEGIN
    IF NEW.group_id IS NULL OR NEW.leave_date IS NOT NULL THEN
        RETURN NEW;
    END IF;

    SELECT g.capacity, ac.min_age, ac.max_age
    INTO v_cap, v_min, v_max
    FROM groups g
    JOIN age_categories ac ON ac.id = g.age_category_id
    WHERE g.id = NEW.group_id
    FOR UPDATE OF g;

    IF NOT FOUND THEN
        RETURN NEW;
    END IF;

    SELECT COUNT(*) INTO v_cnt
    FROM children c
    WHERE c.group_id = NEW.group_id
      AND c.leave_date IS NULL
      AND c.id IS DISTINCT FROM NEW.id;

    IF v_cnt >= v_cap THEN
        RAISE EXCEPTION 'Групу заповнено: % з % місць', v_cnt, v_cap
            USING ERRCODE = 'check_violation';
    END IF;

    v_age := fn_child_age(NEW.birth_date, NEW.enrollment_date);

    IF v_age < v_min OR v_age >= v_max THEN
        RAISE EXCEPTION 'Вік дитини (% р.) не відповідає віковій категорії групи (% до % р.)',
            v_age, v_min, v_max USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER children_check_group
BEFORE INSERT OR UPDATE OF group_id, leave_date
ON children
FOR EACH ROW
EXECUTE FUNCTION trg_check_group();


-- Перевірка дати відвідування
CREATE OR REPLACE FUNCTION trg_check_attendance()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_enrollment DATE;
BEGIN
    IF EXTRACT(ISODOW FROM NEW.day) IN (6, 7) THEN
        RAISE EXCEPTION 'Не можна ставити відмітку на вихідний день'
            USING ERRCODE = 'check_violation';
    END IF;

    SELECT enrollment_date INTO v_enrollment
    FROM children
    WHERE id = NEW.child_id;

    IF NEW.day < v_enrollment THEN
        RAISE EXCEPTION 'Дата відвідування раніше дати зарахування дитини'
            USING ERRCODE = 'check_violation';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER attendance_check
BEFORE INSERT OR UPDATE
ON attendance
FOR EACH ROW
EXECUTE FUNCTION trg_check_attendance();

COMMIT;
