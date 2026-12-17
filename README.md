# \# Hajj Fleet Pulse — Bus Tracking Data Platform

# 

# CEN2901 Data Engineering course project pipeline built with PostgreSQL 17, PostGIS 3.5, MobilityDB 1.3, and Python.

# 

# \## Repository Layout

# 

# \* `README.md` — Execution order, architecture overview, and tool usage notes

# \* `ingest/` — Python WebSocket/REST ingester and `requirements.txt`

# \* `sql/ddl/` — Schema definitions, constraints, MobilityDB objects, and warehouse (`dw`) tables

# \* `sql/transform/` — Data-quality (`silver` / `dq`) and trajectory/zone-visit (`mob`) transformations

# \* `sql/analytics/` — Milestone 4 analytics SQL (`01\_bus\_speed\_and\_slowest\_plans.sql`, `02\_index\_benchmarks.sql`)

# \* `docs/` — ER diagram and final report (`report.pdf`, up to 6 pages)

# 

# \## How to Run Everything in Order

# 

# 1\. \*\*Start the stack:\*\*

# &#x20;  ```bash

&#x20;  docker compose up -d --build


Used AI in the making of this project!!
===

