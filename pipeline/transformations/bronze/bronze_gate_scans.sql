-- Bronze: gate_scans exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_gate_scans (
  CONSTRAINT has_key EXPECT (account_id IS NOT NULL)
)
COMMENT 'Cloud storage: gate scans by member and game. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/gate_scans/',
  format => 'csv',
  header => true,
  inferColumnTypes => false
);
