-- Use dimensions at the time the production fact occurred; a later reclassification
-- must not mutate historic OEE/quality reporting.
-- Compute a ratio from sums, not an average of ratios with unequal denominators.
WITH classified AS (
  SELECT f.tenant, f.site, d.line, f.shift_day,
         f.planned_minutes, f.run_minutes, f.ideal_cycle_seconds,
         f.units_total, f.units_good
  FROM shift_facts f
  JOIN asset_dimension d
    ON f.tenant=d.tenant AND f.site=d.site AND f.asset=d.asset
   AND f.shift_day >= d.valid_from AND f.shift_day < d.valid_to
), totals AS (
  SELECT tenant, site, line, shift_day, SUM(planned_minutes) AS planned,
         SUM(run_minutes) AS runtime, SUM(units_total) AS total,
         SUM(units_good) AS good,
         SUM(units_total * ideal_cycle_seconds)/60.0 AS ideal_minutes,
         SUM(units_good * ideal_cycle_seconds)/60.0 AS good_ideal_minutes
  FROM classified GROUP BY tenant,site,line,shift_day
)
SELECT *,
       runtime / NULLIF(planned,0) AS availability,
       ideal_minutes / NULLIF(runtime,0) AS performance,
       good / NULLIF(total,0) AS quality,
       good_ideal_minutes / NULLIF(planned,0) AS time_weighted_oee,
       1 - good / NULLIF(total,0) AS scrap_fraction,
       -- Explicit partition, stable chronological ordering; this aggregate can't
       -- mix tenant A's same-named line with tenant B.
       SUM(good) OVER(PARTITION BY tenant,site,line ORDER BY shift_day
                      ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS three_shift_good
FROM totals ORDER BY tenant,site,line,shift_day;
