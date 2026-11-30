-- Bronze: surveys exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_surveys (
  CONSTRAINT has_key EXPECT (response_id IS NOT NULL)
)
COMMENT 'Survey tool (SaaS): post-season survey. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/surveys/',
  format => 'csv',
  header => true,
  inferColumnTypes => false
);
