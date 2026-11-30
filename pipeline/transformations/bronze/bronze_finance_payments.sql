-- Bronze: finance_payments exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_finance_payments (
  CONSTRAINT has_key EXPECT (payment_id IS NOT NULL)
)
COMMENT 'Finance database: payments of every type. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/finance_payments/',
  format => 'csv',
  header => true,
  inferColumnTypes => false
);
