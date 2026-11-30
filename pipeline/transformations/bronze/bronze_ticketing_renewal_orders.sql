-- Bronze: ticketing_renewal_orders exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_ticketing_renewal_orders (
  CONSTRAINT has_key EXPECT (order_id IS NOT NULL)
)
COMMENT 'Ticketing database: 2027 renewal orders. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/ticketing_renewal_orders/',
  format => 'csv',
  header => true,
  inferColumnTypes => false
);
