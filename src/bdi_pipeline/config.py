"""Typed pipeline configuration loaded from JSON and environment overrides."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PipelineConfig:
    seed: int = 42
    demo_rows: int = 24_000
    start_date: str = "2023-01-01"
    months: int = 24
    raw_retail_path: Path = Path("data/raw/online_retail_II.xlsx")
    output_dir: Path = Path("data/processed")

    @classmethod
    def load(cls, path: str | Path = "config/pipeline.json") -> "PipelineConfig":
        config_path = Path(path)
        values = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
        values["seed"] = int(os.getenv("BDI_RANDOM_SEED", values.get("seed", cls.seed)))
        values["demo_rows"] = int(os.getenv("BDI_DEMO_ROWS", values.get("demo_rows", cls.demo_rows)))
        values["raw_retail_path"] = Path(os.getenv("BDI_RAW_RETAIL_PATH", values.get("raw_retail_path", cls.raw_retail_path)))
        values["output_dir"] = Path(os.getenv("BDI_OUTPUT_DIR", values.get("output_dir", cls.output_dir)))
        return cls(**values)
