-- Bronze: crm_contacts exactly as received. Silver does the typing and cleaning.
CREATE OR REFRESH MATERIALIZED VIEW bronze.bronze_crm_contacts (
  CONSTRAINT has_key EXPECT (crm_contact_id IS NOT NULL)
)
COMMENT 'CRM (SaaS): contacts and the renewal status entered by the sales rep. As received: one row per row in the source files, plus the source file and when it landed. Synthetic data.'
AS SELECT
  *,
  _metadata.file_path AS source_file,
  _metadata.file_modification_time AS file_landed_at
FROM read_files(
  '${landing_path}/crm_contacts/',
  format => 'csv',
  header => true,
  inferColumnTypes => false
);
