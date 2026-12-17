CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS dq;

CREATE TABLE IF NOT EXISTS silver.position (
    pos_id        BIGSERIAL PRIMARY KEY,
    raw_pos_id    BIGINT,
    run_no        INTEGER,
    bid           INTEGER NOT NULL,
    plan_id       INTEGER,
    st_ms         BIGINT,
    dt_ms         BIGINT,
    sim_ts        TIMESTAMPTZ NOT NULL,
    lat           DOUBLE PRECISION NOT NULL,
    lon           DOUBLE PRECISION NOT NULL,
    speed_kmh     DOUBLE PRECISION,
    heading_deg   INTEGER,
    geom          geometry(Point, 4326) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_silver_position_bid_sim_ts
    ON silver.position (bid, sim_ts);

CREATE INDEX IF NOT EXISTS ix_silver_position_geom
    ON silver.position USING GIST (geom);

CREATE TABLE IF NOT EXISTS dq.rejected_position (
    rej_id        BIGSERIAL PRIMARY KEY,
    raw_pos_id    BIGINT,
    run_no        INTEGER,
    bid           INTEGER,
    st_ms         BIGINT,
    dt_ms         BIGINT,
    sim_ts        TIMESTAMPTZ,
    lat           DOUBLE PRECISION,
    lon           DOUBLE PRECISION,
    speed_kmh     DOUBLE PRECISION,
    heading_deg   INTEGER,
    reject_reason TEXT NOT NULL,
    payload       JSONB,
    rejected_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_dq_rejected_reason
    ON dq.rejected_position (reject_reason);