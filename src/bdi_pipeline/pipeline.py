"""Command-line orchestration for the foundation data pipeline."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import PipelineConfig
from .generator import build_business_tables, enrich_source_transactions, make_demo_transactions
from .io import read_retail_source, write_tables
from .quality import quality_summary


def run(config: PipelineConfig) -> dict[str, object]:
    raw_path = config.raw_retail_path
    if raw_path.exists():
        core = enrich_source_transactions(read_retail_source(raw_path), config.seed)
        source = "UCI Online Retail II-compatible local source"
    else:
        core = make_demo_transactions(config.seed, config.demo_rows, config.start_date, config.months)
        source = "SYNTHETIC_DEMO (no local UCI source supplied)"
    tables = build_business_tables(core, config.seed)
    file_manifest = write_tables(tables, config.output_dir)
    quality = quality_summary(tables)
    manifest = {
        "deterministic_build": True,
        "seed": config.seed,
        "source": source,
        "synthetic_business_layer": True,
        "files": file_manifest,
        "quality": quality,
    }
    output = Path(config.output_dir)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (output / "data_quality_summary.json").write_text(json.dumps(quality, indent=2), encoding="utf-8")
    if quality["status"] != "pass":
        raise RuntimeError("Pipeline completed with failed data-quality checks")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Business Decision Intelligence foundation datasets")
    parser.add_argument("--config", default="config/pipeline.json")
    parser.add_argument("--rows", type=int, help="Override demo transaction row count")
    parser.add_argument("--output-dir", help="Override generated output directory")
    args = parser.parse_args()
    config = PipelineConfig.load(args.config)
    if args.rows is not None or args.output_dir is not None:
        config = PipelineConfig(**{**config.__dict__, "demo_rows": args.rows or config.demo_rows, "output_dir": Path(args.output_dir or config.output_dir)})
    manifest = run(config)
    print(json.dumps({"source": manifest["source"], "quality": manifest["quality"], "files": len(manifest["files"])}, indent=2))


if __name__ == "__main__":
    main()
