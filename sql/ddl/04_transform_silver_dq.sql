-- Clear prior transformed rows if re-running idempotently
TRUNCATE TABLE silver.position RESTART IDENTITY;
TRUNCATE TABLE dq.rejected_position RESTART IDENTITY;

WITH base_rows AS (
    SELECT
        p.pos_id AS raw_pos_id,
        p.run_no,
        p.bid,
        p.st AS st_ms,
        p.dt AS dt_ms,
        to_timestamp(COALESCE(p.dt, p.st)::double precision / 1000.0) AS sim_ts,
        p.lt AS lat,
        p.ln AS lon,
        p.sp AS speed_kmh,
        p.ang AS heading_deg,
        p.payload,
        bp.plan_id,
        (b.bid IS NOT NULL) AS known_bus,
        ROW_NUMBER() OVER (
            PARTITION BY p.run_no, p.bid, p.st, p.dt
            ORDER BY p.pos_id ASC
        ) AS dup_rn
    FROM raw.position p
    LEFT JOIN ref.bus b
        ON b.bid = p.bid
    LEFT JOIN ref.bus_plan bp
        ON bp.bid = p.bid
       AND (p.run_no IS NULL OR bp.run_no IS NULL OR bp.run_no = p.run_no)
),
classified AS (
    SELECT
        *,
        CASE
            WHEN dup_rn > 1 THEN 'duplicate_reading'
            WHEN bid IS NULL OR lat IS NULL OR lon IS NULL THEN 'missing_required_field'
            WHEN NOT known_bus THEN 'unknown_bus'
            WHEN lat = 0 AND lon = 0 THEN 'zero_island_coord'
            WHEN lat < 15.0 OR lat > 33.0 OR lon < 34.0 OR lon > 56.0 THEN 'out_of_bounds_coord'
            WHEN speed_kmh IS NOT NULL AND (speed_kmh < 0 OR speed_kmh > 200) THEN 'invalid_speed'
            ELSE NULL
        END AS reject_reason
    FROM base_rows
),
ins_dq AS (
    INSERT INTO dq.rejected_position (
        raw_pos_id, run_no, bid, st_ms, dt_ms, sim_ts,
        lat, lon, speed_kmh, heading_deg, reject_reason, payload
    )
    SELECT
        raw_pos_id, run_no, bid, st_ms, dt_ms, sim_ts,
        lat, lon, speed_kmh, heading_deg, reject_reason, payload
    FROM classified
    WHERE reject_reason IS NOT NULL
    RETURNING 1
)
INSERT INTO silver.position (
    raw_pos_id, run_no, bid, plan_id, st_ms, dt_ms, sim_ts,
    lat, lon, speed_kmh, heading_deg, geom
)
SELECT
    raw_pos_id,
    run_no,
    bid,
    plan_id,
    st_ms,
    dt_ms,
    sim_ts,
    lat,
    lon,
    speed_kmh,
    heading_deg,
    ST_SetSRID(ST_MakePoint(lon, lat), 4326)
FROM classified
WHERE reject_reason IS NULL;