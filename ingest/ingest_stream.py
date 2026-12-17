import asyncio
import json
import time
import urllib.request
import psycopg
from psycopg.types.json import Jsonb
import websockets

DB_DSN = "postgresql://student:student@localhost:5432/transit"
WS_URL = "ws://localhost:8080/ws/positions"
STATUS_URL = "http://localhost:8080/status"

BATCH_MAX_ROWS = 100
BATCH_MAX_SECONDS = 1.5
STATUS_POLL_SECONDS = 60.0


def fetch_status() -> dict:
  with urllib.request.urlopen(STATUS_URL, timeout=10) as resp:
    return json.loads(resp.read().decode("utf-8"))


def record_status(conn, status: dict):
  with conn.cursor() as cur:
    cur.execute(
        """
            INSERT INTO raw.sim_status (
                running, finished, runs, active_buses,
                window_start, window_end, speed_factor, raw_status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
            """,
        (
            status.get("running"),
            status.get("finished"),
            status.get("runs"),
            status.get("activeBuses"),
            status.get("windowStart"),
            status.get("windowEnd"),
            status.get("speedFactor"),
            Jsonb(status),
        ),
    )
  conn.commit()


def flush_batch(conn, rows: list[tuple], run_no: int | None):
  if not rows:
    return

  first_st = min(r[1] for r in rows if r[1] is not None)
  last_st = max(r[1] for r in rows if r[1] is not None)

  with conn.cursor() as cur:
    cur.executemany(
        """
            INSERT INTO raw.position (
                bid, st, dt, lt, ln, sp, ang, run_no, payload
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);
            """,
        rows,
    )
    cur.execute(
        """
            INSERT INTO raw.load_audit (
                run_no, rows_loaded, first_st, last_st
            )
            VALUES (%s, %s, %s, %s);
            """,
        (run_no, len(rows), first_st, last_st),
    )
  conn.commit()
  print(f"Flushed batch: {len(rows)} rows (run_no={run_no})")


async def consume_stream():
  backoff = 1.0
  max_backoff = 30.0

  with psycopg.connect(DB_DSN, options="-c client_encoding=UTF8") as conn:
    last_status_poll = 0.0
    current_status = {}

    while True:
      now_mono = time.monotonic()
      if now_mono - last_status_poll >= STATUS_POLL_SECONDS:
        try:
          current_status = fetch_status()
          record_status(conn, current_status)
          last_status_poll = now_mono
        except Exception as exc:
          print(f"Status poll warning: {exc}")

      run_no = current_status.get("runs")
      batch: list[tuple] = []
      last_flush = time.monotonic()

      try:
        async with websockets.connect(WS_URL, ping_interval=20) as ws:
          print("Connected to WebSocket stream")
          backoff = 1.0

          while True:
            now_mono = time.monotonic()
            if now_mono - last_status_poll >= STATUS_POLL_SECONDS:
              try:
                current_status = fetch_status()
                record_status(conn, current_status)
                run_no = current_status.get("runs")
                last_status_poll = now_mono
              except Exception as exc:
                print(f"Status poll warning: {exc}")

            timeout = max(
                0.05, BATCH_MAX_SECONDS - (time.monotonic() - last_flush)
            )
            try:
              msg = await asyncio.wait_for(ws.recv(), timeout=timeout)
              frame = json.loads(msg)
              positions = frame.get("positions") or {}

              for _, rec in positions.items():
                bid = rec.get("bId")
                st = rec.get("st")
                dt = rec.get("dt")
                lt = rec.get("lt")
                ln = rec.get("ln")
                sp = rec.get("sp")
                ang = rec.get("ang")
                row = (
                    int(bid) if bid is not None else None,
                    int(st) if st is not None else None,
                    int(dt) if dt is not None else None,
                    float(lt) if lt is not None else None,
                    float(ln) if ln is not None else None,
                    float(sp) if sp is not None else None,
                    int(round(ang)) if ang is not None else None,
                    int(run_no) if run_no is not None else None,
                    Jsonb(rec),
                )
                batch.append(row)

            except asyncio.TimeoutError:
              pass

            elapsed = time.monotonic() - last_flush
            if len(batch) >= BATCH_MAX_ROWS or (
                batch and elapsed >= BATCH_MAX_SECONDS
            ):
              flush_batch(conn, batch, int(run_no) if run_no is not None else None)
              batch.clear()
              last_flush = time.monotonic()

            if current_status.get("finished") and not positions and not batch:
              print("Simulator run finished; stopping ingester cleanly.")
              return

      except Exception as exc:
        if batch:
          try:
            flush_batch(
                conn, batch, int(run_no) if run_no is not None else None
            )
            batch.clear()
          except Exception as flush_exc:
            print(f"Flush error on disconnect: {flush_exc}")
        print(f"Disconnected ({exc}). Reconnecting in {backoff:.1f}s...")
        await asyncio.sleep(backoff)
        backoff = min(max_backoff, backoff * 2)


def main():
  asyncio.run(consume_stream())


if __name__ == "__main__":
  main()