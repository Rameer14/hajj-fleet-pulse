-- Q2: Index benchmarks on silver.position
-- Requirement:
--   1. Query 1: reports of one bus in one run, in time order (B-tree index)
--   2. Query 2: buses within 200 m of one entrance gate in EPSG:32637 (GiST index on matching expression)
--   3. Query 3: count of reports per bus with speed > 5 km/h (B-tree index)
-- For each query:
--   - Check existing indexes first (\di silver.*)
--   - Run without index (1 warm-up + 5 measured EXPLAIN (ANALYZE, BUFFERS) runs -> take median)
--   - Create index, measure build time & pg_relation_size
--   - Run again (1 warm-up + 5 measured EXPLAIN (ANALYZE, BUFFERS) runs -> take median)
--   - Roll back temporary benchmark indexes so silver.position stays clean

-- Sample parameters helper:
SELECT b_id, run_no, sim_ts, st_x(st_transform(geom, 32637)) AS x_32637, st_y(st_transform(geom, 32637)) AS y_32637
FROM silver.position
LIMIT 1;
