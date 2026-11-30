-- Silver: one row per member and game.
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_gate_scans (
  CONSTRAINT has_keys EXPECT (member_id IS NOT NULL AND game_id IS NOT NULL),
  CONSTRAINT scanned_within_held EXPECT (tickets_scanned BETWEEN 0 AND tickets_held)
)
COMMENT 'Exactly one row per member and 2026 home game in their plan: tickets held and tickets scanned at the gate. Synthetic data.'
AS SELECT
  try_cast(regexp_extract(account_id, '([0-9]+)', 1) AS BIGINT) AS member_id,
  game_id,
  try_cast(tickets_held AS INT)                   AS tickets_held,
  try_cast(tickets_scanned AS INT)                AS tickets_scanned
FROM bronze.bronze_gate_scans
QUALIFY ROW_NUMBER() OVER (PARTITION BY account_id, game_id ORDER BY file_landed_at DESC) = 1;
