-- Gold: are renewals ahead of or behind last year at the same point in the campaign?
CREATE OR REFRESH MATERIALIZED VIEW gold.gold_renewal_pace
COMMENT 'One row per campaign and day since renewals opened (October 1): cumulative officially renewed members and rate. This year stops at November 30, 2026; last year runs to the January 15 deadline. The campaign dates are assumed, not the real Mariners dates. Synthetic data.'
AS WITH e AS (
  SELECT 'This year (2027 renewals)' AS campaign, datediff(official_renewal_date, DATE'2026-10-01') AS day_no, 1 AS renewed FROM gold.gold_member_renewal_outlook WHERE is_officially_renewed
  UNION ALL
  SELECT 'Last year (2026 renewals)', datediff(renewed_date, DATE'2025-10-01'), 1 FROM silver.silver_member_history WHERE renewed_for_2026
),
b AS (
  SELECT 'This year (2027 renewals)' AS campaign, DATE'2026-10-01' AS opens, COUNT(*) AS members, datediff('${as_of_date}', DATE'2026-10-01') AS last_day FROM silver.silver_accounts
  UNION ALL
  SELECT 'Last year (2026 renewals)', DATE'2025-10-01', COUNT(*), 106 FROM silver.silver_member_history
),
d AS (SELECT b.*, explode(sequence(0, b.last_day)) AS day_no FROM b),
n AS (SELECT campaign, day_no, COUNT(*) AS renewed FROM e GROUP BY campaign, day_no)
SELECT d.campaign, d.day_no AS days_since_open, date_add(d.opens, d.day_no) AS calendar_date, d.members AS total_members,
  SUM(COALESCE(n.renewed, 0)) OVER w AS renewed_to_date,
  ROUND(SUM(COALESCE(n.renewed, 0)) OVER w / d.members, 4) AS renewal_rate_to_date
FROM d LEFT JOIN n ON d.campaign = n.campaign AND d.day_no = n.day_no
WINDOW w AS (PARTITION BY d.campaign ORDER BY d.day_no);
