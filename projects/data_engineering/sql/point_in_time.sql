-- DuckDB SQL. All times are UTC epoch seconds. Decision IDs are unique for this fixture.
-- s.available_at prevents late-delivery leakage: event time alone is insufficient.
-- LEFT JOIN preserves missing-data decisions and COUNT(event_id) returns 0, not 1.
SELECT d.decision_id, d.tenant, d.site, d.asset, d.decision_time,
       COUNT(s.event_id) AS sample_count,
       AVG(s.pressure_bar) AS mean_pressure_bar,
       MAX(s.temperature_c) AS max_temperature_c,
       AVG(s.vibration_rms_mm_s) AS mean_vibration_mm_s,
       COUNT(s.vibration_rms_mm_s) AS vibration_count,
       MAX(s.event_time) AS last_event_time
FROM decisions d
LEFT JOIN silver s
  ON s.tenant = d.tenant AND s.site = d.site AND s.asset = d.asset
 AND s.event_time > d.decision_time - 600
 AND s.event_time <= d.decision_time
 AND s.available_at <= d.decision_time
GROUP BY d.decision_id, d.tenant, d.site, d.asset, d.decision_time
ORDER BY d.decision_id;
