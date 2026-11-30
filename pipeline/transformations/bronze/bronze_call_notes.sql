-- Bronze: call_notes exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_call_notes (
  CONSTRAINT has_key EXPECT (note_id IS NOT NULL)
)
COMMENT 'Cloud storage documents: free-text call notes. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/call_notes/',
  format => 'json',
  inferColumnTypes => false
);
