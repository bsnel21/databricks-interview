-- Bronze: warehouse_member_history exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_warehouse_member_history (
  CONSTRAINT has_key EXPECT (account_id IS NOT NULL)
)
COMMENT 'Old reporting warehouse (Parquet): 2025 members and whether they renewed for 2026. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/warehouse_member_history/',
  format => 'parquet'
);
