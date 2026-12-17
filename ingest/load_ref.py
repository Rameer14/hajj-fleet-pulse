import csv
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
import requests

DB_DSN = "postgresql://student:student@localhost:5432/transit"
SIM_URL = "http://localhost:8080"
DATA_DIR = Path("data")

GEOM_COLS = [
    "get_parking_geom",
    "set_parking_geom",
    "start_point_geom",
    "entrance_polygon",
    "entrance_point_geom",
    "end_geom",
    "path_geom",
    "internal_path",
]


def ensure_ref_tables(conn):
  with conn.cursor() as cur:
    cur.execute("""
            CREATE SCHEMA IF NOT EXISTS ref;

            CREATE TABLE IF NOT EXISTS ref.buses_csv (
                bus_id text PRIMARY KEY,
                raw_row jsonb NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ref.plans_raw (
                plan_id text PRIMARY KEY,
                get_parking_geom geometry(Geometry, 4326),
                set_parking_geom geometry(Geometry, 4326),
                start_point_geom geometry(Geometry, 4326),
                entrance_polygon geometry(Geometry, 4326),
                entrance_point_geom geometry(Geometry, 4326),
                end_geom geometry(Geometry, 4326),
                path_geom geometry(Geometry, 4326),
                internal_path geometry(Geometry, 4326),
                raw_row jsonb NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ref.bus_plan_api (
                bus_key text PRIMARY KEY,
                b_id bigint NOT NULL,
                plan_id text NOT NULL,
                raw_item jsonb NOT NULL
            );
        """)
  conn.commit()


def load_buses_csv(conn):
  csv_path = DATA_DIR / "buses.csv"
  with csv_path.open("r", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))

  loaded = 0
  with conn.cursor() as cur:
    for r in rows:
      bus_id = (r.get("bus_id") or "").strip()
      if not bus_id:
        continue
      cur.execute(
          """
                INSERT INTO ref.buses_csv (bus_id, raw_row)
                VALUES (%s, %s)
                ON CONFLICT (bus_id) DO UPDATE
                SET raw_row = EXCLUDED.raw_row;
                """,
          (bus_id, Jsonb(r)),
      )
      loaded += 1
  conn.commit()
  print(f"Loaded {loaded} rows into ref.buses_csv")


def load_plans_csv(conn):
  csv_path = DATA_DIR / "plans.csv"
  with csv_path.open("r", encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))

  loaded = 0
  with conn.cursor() as cur:
    for r in rows:
      plan_id = (r.get("plan_id") or "").strip()
      if not plan_id:
        continue
      wkt_values = []
      for col in GEOM_COLS:
        val = (r.get(col) or "").strip()
        wkt_values.append(val if val else None)

      cur.execute(
          """
                INSERT INTO ref.plans_raw (
                    plan_id,
                    get_parking_geom, set_parking_geom, start_point_geom,
                    entrance_polygon, entrance_point_geom, end_geom,
                    path_geom, internal_path, raw_row
                )
                VALUES (
                    %s,
                    ST_GeomFromText(%s, 4326), ST_GeomFromText(%s, 4326),
                    ST_GeomFromText(%s, 4326), ST_GeomFromText(%s, 4326),
                    ST_GeomFromText(%s, 4326), ST_GeomFromText(%s, 4326),
                    ST_GeomFromText(%s, 4326), ST_GeomFromText(%s, 4326),
                    %s
                )
                ON CONFLICT (plan_id) DO UPDATE
                SET get_parking_geom = EXCLUDED.get_parking_geom,
                    set_parking_geom = EXCLUDED.set_parking_geom,
                    start_point_geom = EXCLUDED.start_point_geom,
                    entrance_polygon = EXCLUDED.entrance_polygon,
                    entrance_point_geom = EXCLUDED.entrance_point_geom,
                    end_geom = EXCLUDED.end_geom,
                    path_geom = EXCLUDED.path_geom,
                    internal_path = EXCLUDED.internal_path,
                    raw_row = EXCLUDED.raw_row;
                """,
          (plan_id, *wkt_values, Jsonb(r)),
      )
      loaded += 1
  conn.commit()
  print(f"Loaded {loaded} rows into ref.plans_raw")


def load_bus_plan_from_api(conn):
  offset = 0
  limit = 5000
  total_seen = 0

  with conn.cursor() as cur:
    while True:
      resp = requests.get(
          f"{SIM_URL}/buses", params={"limit": limit, "offset": offset}, timeout=30
      )
      resp.raise_for_status()
      data = resp.json()
      items = data.get("items", [])
      total = data.get("total", len(items))

      for item in items:
        b_id = int(item["bId"])
        plan_id = str(item["planId"])
        bus_key = str(item.get("busId") or f"{plan_id}:{b_id}")
        cur.execute(
            """
                    INSERT INTO ref.bus_plan_api (bus_key, b_id, plan_id, raw_item)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (bus_key) DO UPDATE
                    SET b_id = EXCLUDED.b_id,
                        plan_id = EXCLUDED.plan_id,
                        raw_item = EXCLUDED.raw_item;
                    """,
            (bus_key, b_id, plan_id, Jsonb(item)),
        )

      total_seen += len(items)
      offset += len(items)
      if not items or offset >= total:
        break

  conn.commit()
  print(f"Loaded {total_seen} rows into ref.bus_plan_api")


def main():
  with psycopg.connect(DB_DSN, options="-c client_encoding=UTF8") as conn:
    ensure_ref_tables(conn)
    load_buses_csv(conn)
    load_plans_csv(conn)
    load_bus_plan_from_api(conn)


if __name__ == "__main__":
  main()