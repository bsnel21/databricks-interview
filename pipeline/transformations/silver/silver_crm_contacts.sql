-- Silver: one row per CRM contact, matched to an account by email only when exactly one account has that email.
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_crm_contacts (
  CONSTRAINT matched_to_account EXPECT (match_status = 'Matched')
)
COMMENT 'Exactly one row per CRM contact with the status the sales rep entered. Matched to an account by cleaned email. Shared or unknown emails are flagged in match_status and left without a member_id. Synthetic data.'
AS WITH c AS (
  SELECT *, lower(trim(email)) AS email_clean FROM bronze.bronze_crm_contacts
  QUALIFY ROW_NUMBER() OVER (PARTITION BY crm_contact_id ORDER BY file_landed_at DESC) = 1
),
k AS (SELECT * EXCEPT (email, email_clean), email_clean AS email FROM c)
SELECT
  k.crm_contact_id, k.email, k.assigned_rep,
  k.renewal_status                                AS crm_renewal_status,
  try_to_date(k.last_contact_date, 'MM/dd/yyyy')  AS last_contact_date,
  CASE WHEN a.accounts = 1 THEN a.member_id END     AS member_id,
  CASE WHEN a.accounts = 1 THEN 'Matched' WHEN a.accounts > 1 THEN 'Shared email' ELSE 'No match' END AS match_status
FROM k
LEFT JOIN (SELECT email, MAX(member_id) AS member_id, COUNT(*) AS accounts FROM silver.silver_accounts GROUP BY email) AS a
  ON k.email = a.email;
