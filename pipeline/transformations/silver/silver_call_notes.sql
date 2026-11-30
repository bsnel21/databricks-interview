-- Silver: one row per call note. AI reads the free text and sorts it into one main reason.
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_call_notes (
  CONSTRAINT has_text EXPECT (note_text IS NOT NULL),
  CONSTRAINT reason_found EXPECT (note_reason IS NOT NULL)
)
COMMENT 'Exactly one row per call note. note_reason is the main reason in the note, sorted by AI (ai_classify) from the free text, so it can be wrong. Matched to an account by cleaned email; shared or unknown emails are flagged. Synthetic data.'
AS WITH k AS (
  SELECT note_id, try_cast(note_date AS DATE) AS note_date, lower(trim(member_email)) AS email, rep, note_text
  FROM bronze.bronze_call_notes
  QUALIFY ROW_NUMBER() OVER (PARTITION BY note_id ORDER BY file_landed_at DESC) = 1
)
SELECT
  k.note_id, k.note_date, k.rep, k.note_text,
  ai_classify(k.note_text, ARRAY('Price', 'Seat location', 'Team performance', 'Cannot attend enough games', 'Service or ballpark experience', 'Positive or no concern')) AS note_reason,
  CASE WHEN a.accounts = 1 THEN a.member_id END     AS member_id,
  CASE WHEN a.accounts = 1 THEN 'Matched' WHEN a.accounts > 1 THEN 'Shared email' ELSE 'No match' END AS match_status
FROM k
LEFT JOIN (SELECT email, MAX(member_id) AS member_id, COUNT(*) AS accounts FROM silver.silver_accounts GROUP BY email) AS a
  ON k.email = a.email;
