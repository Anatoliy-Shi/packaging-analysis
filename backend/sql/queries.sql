-- ============================================================
-- packaging-analysis / SQL-слой
-- Источник: Postgres, таблица raw_production_data (flat table)
-- Все агрегаты округлены через ::numeric + ROUND(..., 2) —
-- чтобы избежать артефактов IEEE 754 (double precision).
-- ============================================================


-- 1. Объём и простой по сменам (простая агрегация)
SELECT shift,
       ROUND(SUM(volume_kg)::numeric, 2)    AS total_volume,
       ROUND(AVG(downtime_min)::numeric, 2) AS avg_downtime
FROM raw_production_data
GROUP BY shift
ORDER BY total_volume DESC;


-- 2. MoM-динамика объёма по месяцам (CTE + LAG OVER)
WITH monthly AS (
    SELECT date_trunc('month', date) AS month,
           SUM(volume_kg)            AS volume
    FROM raw_production_data
    GROUP BY 1
)
SELECT month,
       ROUND(volume::numeric, 2)                                        AS volume,
       ROUND(LAG(volume) OVER (ORDER BY month)::numeric, 2)             AS prev_month_volume,
       ROUND((volume - LAG(volume) OVER (ORDER BY month))::numeric, 2)  AS delta
FROM monthly
ORDER BY month;


-- 3. Накопительный итог по смене «Первая» (SUM OVER ORDER BY)
SELECT date,
       ROUND(volume_kg::numeric, 2)                            AS volume_kg,
       ROUND(SUM(volume_kg) OVER (ORDER BY date)::numeric, 2)  AS running_total
FROM raw_production_data
WHERE shift = 'Первая'
ORDER BY date;


-- 4. Рейтинг линий по объёму (RANK OVER)
SELECT line,
       ROUND(SUM(volume_kg)::numeric, 2)          AS total_volume,
       RANK() OVER (ORDER BY SUM(volume_kg) DESC) AS line_rank
FROM raw_production_data
GROUP BY line
ORDER BY line_rank;


-- 5. Доля каждой линии в общем объёме (SUM OVER ())
SELECT line,
       ROUND(SUM(volume_kg)::numeric, 2) AS total_volume,
       ROUND(
           (100.0 * SUM(volume_kg) / SUM(SUM(volume_kg)) OVER ())::numeric,
           2
       ) AS pct_of_total
FROM raw_production_data
GROUP BY line
ORDER BY total_volume DESC;


-- 6. Топ-3 линии в каждом месяце (RANK OVER PARTITION BY)
WITH monthly AS (
    SELECT date_trunc('month', date) AS month,
           line,
           SUM(volume_kg)            AS volume
    FROM raw_production_data
    GROUP BY 1, 2
)
SELECT month,
       line,
       ROUND(volume::numeric, 2) AS volume
FROM (
    SELECT *,
           RANK() OVER (PARTITION BY month ORDER BY volume DESC) AS rnk
    FROM monthly
) t
WHERE rnk <= 3
ORDER BY month, rnk;


-- 7. «Плохие» дни: простой выше среднего по своей линии (AVG OVER PARTITION BY)
WITH stats AS (
    SELECT date,
           line,
           ROUND(downtime_min::numeric, 2)                              AS downtime_min,
           ROUND(AVG(downtime_min) OVER (PARTITION BY line)::numeric, 2) AS avg_line_downtime
    FROM raw_production_data
)
SELECT *
FROM stats
WHERE downtime_min > avg_line_downtime
ORDER BY downtime_min DESC
LIMIT 50;