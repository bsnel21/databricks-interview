-- Silver: one row per survey response, matched by cleaned email.
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_surveys (
  CONSTRAINT score_in_range EXPECT (satisfaction_score BETWEEN 1 AND 10)
)
COMMENT 'Exactly one row per post-season survey response (satisfaction 1 to 10), matched to an account by cleaned email; shared or unknown emails are flagged. Synthetic data.'
AS WITH k AS (
  SELECT response_id, lower(trim(email)) AS email, survey_date, satisfaction_1_to_10 FROM bronze.bronze_surveys
  QUALIFY ROW_NUMBER() OVER (PARTITION BY response_id ORDER BY file_landed_at DESC) = 1
)
SELECT
  try_cast(k.response_id AS BIGINT)               AS response_id,
  try_cast(k.survey_date AS DATE)                 AS survey_date,
  try_cast(k.satisfaction_1_to_10 AS INT)         AS satisfaction_score,
  CASE WHEN a.accounts = 1 THEN a.member_id END     AS member_id,
  CASE WHEN a.accounts = 1 THEN 'Matched' WHEN a.accounts > 1 THEN 'Shared email' ELSE 'No match' END AS match_status
FROM k
LEFT JOIN (SELECT email, MAX(member_id) AS member_id, COUNT(*) AS accounts FROM silver.silver_accounts GROUP BY email) AS a
  ON k.email = a.email;
