-- Silver: one row per 2026 account, plus the cleaned keys that let the other systems match to it.
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_accounts (
  CONSTRAINT has_member_id EXPECT (member_id IS NOT NULL),
  CONSTRAINT positive_value EXPECT (annual_value_usd > 0)
)
COMMENT 'Exactly one row per 2026 season-ticket account (latest copy if exported twice). member_id is the account number without its prefix and zeros, so ticketing, finance, scans and the old warehouse all match. email_is_shared marks an email used by more than one account, which is flagged and never guessed. Synthetic data.'
AS WITH latest AS (
  SELECT *
  FROM bronze.bronze_ticketing_accounts
  QUALIFY ROW_NUMBER() OVER (PARTITION BY account_id ORDER BY try_cast(last_updated AS DATE) DESC) = 1
)
SELECT
  try_cast(regexp_extract(account_id, '([0-9]+)', 1) AS BIGINT) AS member_id,
  account_id,
  trim(account_name)                              AS member_name,
  lower(trim(email))                              AS email,
  COUNT(*) OVER (PARTITION BY lower(trim(email))) > 1 AS email_is_shared,
  try_cast(member_since AS INT)                   AS member_since,
  2026 - try_cast(member_since AS INT) + 1        AS tenure_years,
  plan_type,
  seat_tier,
  try_cast(seats AS INT)                          AS seats,
  try_cast(annual_value_usd AS DECIMAL(12, 2))    AS annual_value_usd
FROM latest;
