-- Silver: last year's members and what they did, the basis for "members like this".
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_member_history (
  CONSTRAINT has_member_id EXPECT (member_id IS NOT NULL),
  CONSTRAINT renewed_has_date EXPECT (renewed_for_2026 = (renewed_date IS NOT NULL))
)
COMMENT 'Exactly one row per 2025 member, from the old reporting warehouse, with whether and when they renewed for 2026. Ticket use is the share of their tickets that were scanned. attendance_trend is Falling when ticket use dropped 20 points or more from the first to the second half. Synthetic data.'
AS SELECT
  try_cast(regexp_extract(account_id, '([0-9]+)', 1) AS BIGINT) AS member_id,
  tenure_years, plan_type, seat_tier, seats, annual_value_usd,
  first_half_ticket_use, second_half_ticket_use, renewed_for_2026, renewed_date,
  CASE WHEN tenure_years = 1 THEN 'First year' WHEN tenure_years < 5 THEN '2 to 4 years' ELSE '5+ years' END AS tenure_group,
  CASE WHEN first_half_ticket_use - second_half_ticket_use >= 0.20 THEN 'Falling' ELSE 'Steady' END AS attendance_trend
FROM bronze.bronze_warehouse_member_history
QUALIFY ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY file_landed_at DESC) = 1;
