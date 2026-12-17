CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.position (
    position_id  bigserial PRIMARY KEY,
    bid          bigint,
    st           bigint,
    dt           bigint,
    lt           double precision,
    ln           double precision,
    sp           real,
    ang          smallint,
    run_no       integer,
    payload      jsonb NOT NULL,
    ingested_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.sim_status (
    status_id     bigserial PRIMARY KEY,
    polled_at     timestamptz NOT NULL DEFAULT now(),
    running       boolean,
    finished      boolean,
    runs          integer,
    active_buses  integer,
    window_start  bigint,
    window_end    bigint,
    speed_factor  double precision,
    raw_status    jsonb NOT NULL
);

CREATE TABLE IF NOT EXISTS raw.load_audit (
    audit_id     bigserial PRIMARY KEY,
    batch_at     timestamptz NOT NULL DEFAULT now(),
    run_no       integer,
    rows_loaded  integer NOT NULL,
    first_st     bigint,
    last_st      bigint
);

CREATE INDEX IF NOT EXISTS idx_raw_position_bid_dt ON raw.position (bid, dt);
CREATE INDEX IF NOT EXISTS idx_raw_position_st ON raw.position (st);
CREATE INDEX IF NOT EXISTS idx_raw_sim_status_polled ON raw.sim_status (polled_at);