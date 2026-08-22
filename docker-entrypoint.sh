#!/bin/sh
set -eu

# Generate deterministic prepared data inside the container. This preserves the
# normal local workflow while making the packaged API self-contained.
python -m bdi_pipeline.pipeline \
  --rows "${BDI_DEMO_ROWS:-24000}" \
  --output-dir data/processed

if [ "${BDI_LOAD_WAREHOUSE:-true}" = "true" ]; then
  python -m bdi_pipeline.warehouse_loader \
    --data-dir data/processed \
    --sql-dir sql \
    --dsn "${BDI_PG_DSN:?BDI_PG_DSN is required when BDI_LOAD_WAREHOUSE=true}"
fi

exec "$@"
