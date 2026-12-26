# Azure Databricks

Databricks Data Classification scans can skip tables and columns tagged system.data_classification_scan_strategy=skip (Beta)

- Data Classification scans now honor the system tag system.data_classification_scan_strategy set to skip
- Tag can be applied to a table, column, schema, or catalog
- Skipped tables and columns are not scanned or classified
- Existing classification results for skipped objects are kept
- Feature is in Beta

Source: https://learn.microsoft.com/azure/databricks/release-notes/data-classification#skip-tables-and-columns-in-data-classification-scans-beta
Permalink: https://kagamashi.github.io/release-freshener/r/databricks-azure/2026-12-21-skip-tables-and-columns-in-data-classification-s/
