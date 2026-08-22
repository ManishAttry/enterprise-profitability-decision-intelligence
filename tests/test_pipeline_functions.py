from pathlib import Path

import pandas as pd

from bdi_pipeline.config import PipelineConfig
from bdi_pipeline.generator import build_business_tables, make_demo_transactions
from bdi_pipeline.io import read_retail_source
from bdi_pipeline.pipeline import run
from bdi_pipeline.quality import check_foreign_key, check_unique, quality_summary


def test_demo_generation_is_deterministic():
    left = make_demo_transactions(42, 100, "2023-01-01", 24)
    right = make_demo_transactions(42, 100, "2023-01-01", 24)
    pd.testing.assert_frame_equal(left, right)
    assert left["source_type"].eq("SYNTHETIC_DEMO").all()


def test_source_normalization(tmp_path: Path):
    source = tmp_path / "retail.csv"
    pd.DataFrame({
        "Invoice": ["100", "C101"], "StockCode": ["A", "B"],
        "Description": ["One", "Two"], "Quantity": [2, -1],
        "InvoiceDate": ["2024-01-01", "2024-01-02"], "Price": [5, 8],
        "Customer ID": [1, 2], "Country": ["UK", "UK"],
    }).to_csv(source, index=False)
    result = read_retail_source(source)
    assert result["quantity"].tolist() == [2, 1]
    assert result["is_return"].tolist() == [False, True]


def test_relationships_and_quality_pass():
    core = make_demo_transactions(7, 600, "2023-01-01", 24)
    tables = build_business_tables(core, 7)
    assert check_unique(tables["transactions"], ["transaction_id"])
    assert check_foreign_key(tables["transactions"], "product_id", tables["products"], "product_id")
    assert quality_summary(tables)["status"] == "pass"
    assert tables["returns"]["return_quantity"].gt(0).all()


def test_complete_pipeline_outputs_are_byte_deterministic(tmp_path: Path):
    output = tmp_path / "processed"
    config = PipelineConfig(
        raw_retail_path=tmp_path / "missing.csv",
        output_dir=output,
        seed=42,
        demo_rows=200,
        start_date="2023-01-01",
        months=24,
    )
    run(config)
    first = {path.name: path.read_bytes() for path in output.iterdir()}
    run(config)
    second = {path.name: path.read_bytes() for path in output.iterdir()}
    assert first == second
