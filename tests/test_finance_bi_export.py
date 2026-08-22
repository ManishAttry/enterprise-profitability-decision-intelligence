from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

from tools.export_finance_bi import build_model, build_workbook, export_extracts, read_inputs, validate_outputs


def test_finance_pack_and_extracts_reconcile(tmp_path: Path):
    model = build_model(read_inputs(Path("data/smoke")))
    export_extracts(model, tmp_path)
    workbook = tmp_path / "finance_pack.xlsx"
    build_workbook(model, workbook)
    result = validate_outputs(workbook, tmp_path)
    assert result["passed"]

    extract = pd.read_csv(tmp_path / "power_bi_extracts" / "fact_economics.csv")
    assert abs(extract["revenue"].sum() - model["economics"]["revenue"].sum()) < 0.01
    assert abs(extract["contribution_margin"].sum() - model["economics"]["contribution_margin"].sum()) < 0.01

    wb = load_workbook(workbook, data_only=False)
    assert wb.sheetnames == [
        "Cover", "Monthly P&L", "Budget vs Actual", "Customer Profitability",
        "Product Profitability", "Channel Profitability", "Variance Bridge",
        "Controls & Definitions",
    ]
    assert wb["Monthly P&L"]["D5"].value == "=B5-C5"
