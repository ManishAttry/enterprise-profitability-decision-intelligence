# Data provenance

## Preferred public core

- **Source:** UCI Machine Learning Repository, Online Retail II.
- **Expected local input:** a user-supplied `.xlsx`, `.xls`, or `.csv` file configured by `BDI_RAW_RETAIL_PATH` or `config/pipeline.json`.
- **Repository policy:** raw data is ignored by Git. Users must review the source page and applicable usage/citation conditions when downloading.
- **Transformations:** column normalization, date/numeric coercion, invalid required-row removal, cancellation/negative-quantity return identification, and positive quantity normalization.

## Offline fallback

If the configured local input does not exist, the pipeline creates a 24-month transaction core labeled `SYNTHETIC_DEMO`. It then creates a documented synthetic business layer. The manifest records which source path was used.

No download is performed automatically, which keeps execution predictable and avoids silently accepting changing external content.
