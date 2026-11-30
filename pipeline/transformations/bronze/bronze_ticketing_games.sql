-- Bronze: ticketing_games exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_ticketing_games (
  CONSTRAINT has_key EXPECT (game_id IS NOT NULL)
)
COMMENT 'Ticketing database: 2026 home games. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/ticketing_games/',
  format => 'csv',
  header => true,
  inferColumnTypes => false
);
