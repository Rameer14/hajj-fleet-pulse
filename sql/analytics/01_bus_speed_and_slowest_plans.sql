-- Q1: Bus speed view, plan speeds, 5 slowest plans, and zone dwell explanation
CREATE OR REPLACE VIEW dw.v_bus_run_speed AS
SELECT
    b_id,
    run_no,
    round((twAvg(speed(traj)) * 3.6)::numeric, 1) AS avg_kmh,
    round((length(traj) / 1000.0)::numeric, 1) AS km
FROM mob.bus_run;

-- 1a. Speed & distance per plan (5 slowest plans)
WITH run_plan_speed AS (
    SELECT
        bp.plan_id,
        p.period,
        p.number_of_buses,
        v.b_id,
        v.run_no,
        v.km,
        v.avg_kmh
    FROM dw.v_bus_run_speed v
    JOIN ref.bus_plan bp
        ON bp.b_id = v.b_id
    LEFT JOIN ref.plan p
        ON p.plan_id = bp.plan_id
)
SELECT
    plan_id,
    period,
    number_of_buses,
    count(*) AS bus_runs,
    round(sum(km)::numeric, 1) AS total_km,
    round(avg(avg_kmh)::numeric, 1) AS mean_bus_avg_kmh
FROM run_plan_speed
GROUP BY plan_id, period, number_of_buses
ORDER BY mean_bus_avg_kmh ASC NULLS LAST
LIMIT 5;

-- 1b. Where buses on the 5 slowest plans spent their dwell time (by role and zone)
WITH slowest_plans AS (
    SELECT bp.plan_id
    FROM dw.v_bus_run_speed v
    JOIN ref.bus_plan bp
        ON bp.b_id = v.b_id
    GROUP BY bp.plan_id
    ORDER BY avg(v.avg_kmh) ASC NULLS LAST
    LIMIT 5
)
SELECT
    sp.plan_id,
    zv.role,
    zv.zone_id,
    count(*) AS visit_count,
    round((extract(epoch FROM sum(zv.dwell)) / 60.0)::numeric, 1) AS total_dwell_min,
    round((extract(epoch FROM avg(zv.dwell)))::numeric, 1) AS avg_dwell_sec
FROM slowest_plans sp
JOIN ref.bus_plan bp
    ON bp.plan_id = sp.plan_id
JOIN mob.zone_visit zv
    ON zv.b_id = bp.b_id
GROUP BY sp.plan_id, zv.role, zv.zone_id
ORDER BY sp.plan_id, total_dwell_min DESC;
