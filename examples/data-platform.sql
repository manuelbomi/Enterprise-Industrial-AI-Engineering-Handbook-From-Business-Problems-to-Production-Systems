-- Illustrative SQL: features available at prediction time only.
-- Adapt timestamp syntax and table definitions to your warehouse.
SELECT o.asset_id, o.observed_at, AVG(s.pressure_bar) AS pressure_mean,
       MAX(s.temperature_c) AS temperature_max
FROM observations o JOIN sensor_events s
 ON o.asset_id=s.asset_id AND s.event_time <= o.observed_at
 AND s.event_time > o.observed_at - INTERVAL '1' HOUR
GROUP BY o.asset_id,o.observed_at;
-- Labels are constructed separately from confirmed future failures.
