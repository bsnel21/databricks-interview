-- Silver: one row per 2026 home game (synthetic schedule).
CREATE OR REFRESH MATERIALIZED VIEW silver.silver_games (
  CONSTRAINT has_date EXPECT (game_date IS NOT NULL)
)
COMMENT 'Exactly one row per 2026 home game. Synthetic schedule. season_half splits at July 13, 2026.'
AS SELECT
  game_id,
  try_to_date(game_date, 'MM/dd/yyyy')            AS game_date,
  date_format(try_to_date(game_date, 'MM/dd/yyyy'), 'EEEE') AS day_of_week,
  CASE WHEN try_to_date(game_date, 'MM/dd/yyyy') < DATE'2026-07-13' THEN 'First half' ELSE 'Second half' END AS season_half,
  opponent,
  first_pitch,
  giveaway = 'Y'                                  AS is_giveaway
FROM bronze.bronze_ticketing_games
QUALIFY ROW_NUMBER() OVER (PARTITION BY game_id ORDER BY file_landed_at DESC) = 1;
