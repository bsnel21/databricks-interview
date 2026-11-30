-- Gold: "whose number is right?" The same question answered by each system, beside the official definition.
CREATE OR REFRESH MATERIALIZED VIEW gold.gold_renewal_count_by_system
COMMENT 'One row per definition of "renewed" as of November 30, 2026: what each system would report, beside the official definition (order exists AND first payment cleared). The rate uses all 2026 members. Synthetic data.'
AS WITH base AS (SELECT COUNT(*) AS members FROM silver.silver_accounts),
c AS (
  SELECT 1 AS sort_order, 'Sales (CRM)' AS reported_by, 'Rep marked the member renewed, including verbal yeses' AS definition, COUNT(*) AS members_renewed
  FROM silver.silver_crm_contacts WHERE crm_renewal_status = 'Renewed'
  UNION ALL
  SELECT 2, 'Ticketing', 'A 2027 renewal order exists', COUNT(DISTINCT member_id) FROM silver.silver_renewal_orders WHERE NOT is_cancelled
  UNION ALL
  SELECT 3, 'Finance', 'The first 2027 payment cleared', COUNT(DISTINCT member_id) FROM silver.silver_payments WHERE is_renewal_deposit AND is_cleared
  UNION ALL
  SELECT 4, 'Official', 'A 2027 order exists AND the first payment cleared', COUNT_IF(is_officially_renewed) FROM gold.gold_member_renewal_outlook
)
SELECT c.sort_order, c.reported_by, c.definition, c.members_renewed, base.members AS total_members,
  ROUND(try_divide(c.members_renewed, base.members), 4) AS renewal_rate
FROM c CROSS JOIN base;
