-- Silver: one row per 2027 renewal order.
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_renewal_orders (
  CONSTRAINT has_member_id EXPECT (member_id IS NOT NULL)
)
COMMENT 'Exactly one row per 2027 renewal order in ticketing. is_cancelled orders do not count as renewals. Synthetic data.'
AS SELECT
  try_cast(order_id AS BIGINT)                    AS order_id,
  try_cast(regexp_extract(account_id, '([0-9]+)', 1) AS BIGINT) AS member_id,
  try_cast(order_date AS DATE)                    AS order_date,
  order_status = 'CANCELLED'                      AS is_cancelled,
  try_cast(order_value_usd AS DECIMAL(12, 2))     AS order_value_usd
FROM bronze.bronze_ticketing_renewal_orders
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY file_landed_at DESC) = 1;
