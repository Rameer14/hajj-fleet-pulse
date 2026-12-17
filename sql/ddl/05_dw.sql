DROP TABLE IF EXISTS dw.fact_bus_zone_dwell;
DROP TABLE IF EXISTS dw.fact_zone_visit_summary;
DROP TABLE IF EXISTS dw.fact_bus_run_summary;

CREATE TABLE dw.fact_bus_run_summary AS
SELECT
    br.b_id,
    br.run_no,
    b.company_id,
    b.carrier_id,
    startTimestamp(br.traj) AS run_start_ts,
    endTimestamp(br.traj) AS run_end_ts,
    duration(br.traj) AS run_duration,
    numInstants(br.traj) AS point_count,
    ROUND((length(br.traj) / 1000.0)::numeric, 3) AS distance_km,
    CASE
        WHEN EXTRACT(EPOCH FROM duration(br.traj)) > 0
        THEN ROUND(((length(br.traj) / 1000.0) / (EXTRACT(EPOCH FROM duration(br.traj)) / 3600.0))::numeric, 2)
        ELSE 0
    END AS avg_speed_kmh,
    COALESCE(zv.visit_count, 0) AS zone_visit_count,
    COALESCE(zv.total_dwell, '00:00:00'::interval) AS total_dwell
FROM mob.bus_run br
LEFT JOIN ref.bus b
    ON b.b_id = br.b_id
LEFT JOIN (
    SELECT
        b_id,
        run_no,
        count(*) AS visit_count,
        sum(dwell) AS total_dwell
    FROM mob.zone_visit
    GROUP BY b_id, run_no
) zv
    ON zv.b_id = br.b_id
   AND zv.run_no = br.run_no;

ALTER TABLE dw.fact_bus_run_summary
    ADD PRIMARY KEY (b_id, run_no);

CREATE TABLE dw.fact_zone_visit_summary AS
SELECT
    zv.zone_id,
    zv.role,
    count(*) AS visit_count,
    count(DISTINCT zv.b_id) AS distinct_buses,
    min(zv.dwell) AS min_dwell,
    avg(zv.dwell) AS avg_dwell,
    max(zv.dwell) AS max_dwell,
    sum(zv.dwell) AS total_dwell
FROM mob.zone_visit zv
GROUP BY zv.zone_id, zv.role;

ALTER TABLE dw.fact_zone_visit_summary
    ADD PRIMARY KEY (zone_id, role);

CREATE TABLE dw.fact_bus_zone_dwell AS
SELECT
    zv.visit_id,
    zv.b_id,
    zv.run_no,
    b.company_id,
    b.carrier_id,
    zv.zone_id,
    zv.role,
    zv.enter_ts,
    zv.exit_ts,
    zv.dwell,
    ROUND(EXTRACT(EPOCH FROM zv.dwell)::numeric, 2) AS dwell_sec
FROM mob.zone_visit zv
LEFT JOIN ref.bus b
    ON b.b_id = zv.b_id;

ALTER TABLE dw.fact_bus_zone_dwell
    ADD PRIMARY KEY (visit_id);

CREATE INDEX idx_dw_bus_zone_dwell_zone_role ON dw.fact_bus_zone_dwell (zone_id, role);
CREATE INDEX idx_dw_bus_zone_dwell_company ON dw.fact_bus_zone_dwell (company_id);
