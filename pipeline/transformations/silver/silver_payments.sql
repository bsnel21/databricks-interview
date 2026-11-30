-- Silver: one row per payment, with the renewal deposits marked.
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_payments (
  CONSTRAINT has_member_id EXPECT (member_id IS NOT NULL),
  CONSTRAINT positive_amount EXPECT (amount_usd > 0)
)
COMMENT 'Exactly one row per payment in finance, every type. is_renewal_deposit marks 2027 renewal deposits; is_cleared means the money arrived. Synthetic data.'
AS SELECT
  try_cast(payment_id AS BIGINT)                  AS payment_id,
  try_cast(customer_no AS BIGINT)                 AS member_id,
  payment_type,
  payment_type = '2027 RENEWAL DEPOSIT'           AS is_renewal_deposit,
  try_cast(payment_date AS DATE)                  AS payment_date,
  try_cast(amount_usd AS DECIMAL(12, 2))          AS amount_usd,
  payment_status,
  payment_status = 'CLEARED'                      AS is_cleared
FROM bronze.bronze_finance_payments
QUALIFY ROW_NUMBER() OVER (PARTITION BY payment_id ORDER BY file_landed_at DESC) = 1;
