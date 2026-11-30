-- Gold: "members like this". Of last year's members who had NOT renewed by this same date, how many did in the end?
-- Counting only those still undecided matters: using everyone would make the remaining members look safer than they are.
CREATE OR REFRESH MATERIALIZED VIEW gold.gold_similar_member_rates (
  CONSTRAINT rate_in_range EXPECT (renewal_chance BETWEEN 0 AND 1)
)
COMMENT 'One row per tenure group and attendance trend. How last year''s similar members behaved: undecided_members had not renewed by November 30, 2025, and eventually_renewed of them did by the deadline. renewal_chance is the rate used for this year''s undecided members; groups under 20 members use the rate of their whole tenure group (see rate_basis). Synthetic data.'
AS WITH g AS (
  SELECT
    tenure_group, attendance_trend,
    COUNT(*)                                        AS all_members,
    COUNT_IF(renewed_for_2026)                      AS all_renewed,
    COUNT_IF(renewed_date IS NULL OR renewed_date > add_months('${as_of_date}', -12)) AS undecided_members,
    COUNT_IF(renewed_date > add_months('${as_of_date}', -12)) AS eventually_renewed
  FROM silver.silver_member_history
  GROUP BY tenure_group, attendance_trend
),
t AS (
  SELECT *,
    SUM(undecided_members) OVER (PARTITION BY tenure_group)  AS tenure_undecided,
    SUM(eventually_renewed) OVER (PARTITION BY tenure_group) AS tenure_eventually
  FROM g
)
SELECT
  tenure_group, attendance_trend, all_members, all_renewed,
  ROUND(try_divide(all_renewed, all_members), 4)    AS overall_renewal_rate,
  undecided_members, eventually_renewed,
  ROUND(CASE WHEN undecided_members >= 20 THEN try_divide(eventually_renewed, undecided_members)
             ELSE try_divide(tenure_eventually, tenure_undecided) END, 4) AS renewal_chance,
  CASE WHEN undecided_members >= 20 THEN 'Same tenure and attendance trend' ELSE 'Same tenure only (small group)' END AS rate_basis
FROM t;
