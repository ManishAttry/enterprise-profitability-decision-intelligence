"""Build the governed-equivalent Excel finance pack and Power BI import extracts.

This production utility deliberately mirrors sql/04_governed_analytics.sql when a
PostgreSQL connection is not required. It reads only generated pipeline outputs;
no report values are manually entered.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "processed"
DEFAULT_OUTPUT = ROOT / "artifacts" / "finance_bi"
NAVY, BLUE, TEAL, ORANGE, PALE, WHITE = "17365D", "4472C4", "00A6A6", "ED7D31", "D9EAF7", "FFFFFF"
CURRENCY = '£#,##0;[Red]-£#,##0;–'
PERCENT = '0.0%;[Red]-0.0%;–'
INTEGER = '#,##0;[Red]-#,##0;–'


def read_inputs(folder: Path) -> dict[str, pd.DataFrame]:
    names = ["transactions", "returns", "service", "products", "product_costs", "channels", "marketing", "budgets", "customers"]
    frames = {name: pd.read_csv(folder / f"{name}.csv") for name in names}
    tx = frames["transactions"]
    required = {"transaction_id", "invoice_id", "product_id", "customer_id", "channel_id", "order_date", "quantity", "gross_revenue", "net_revenue", "discount_pct"}
    missing = required - set(tx.columns)
    if missing:
        raise ValueError(f"transactions.csv missing columns: {sorted(missing)}")
    return frames


def build_model(f: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    tx = f["transactions"].copy()
    tx["order_date"] = pd.to_datetime(tx["order_date"])
    tx["month"] = tx["order_date"].dt.to_period("M").dt.to_timestamp()
    returns = f["returns"].groupby("transaction_id", as_index=False).agg(refund_amount=("refund_amount", "sum"), return_processing_cost=("processing_cost", "sum"), return_quantity=("return_quantity", "sum"))
    service = f["service"].groupby("transaction_id", as_index=False).agg(service_cost=("service_cost", "sum"))
    costs = f["product_costs"].copy()
    costs["effective_from"] = pd.to_datetime(costs["effective_from"])
    costs = costs.sort_values("effective_from").drop_duplicates("product_id", keep="last")[["product_id", "unit_cost"]]
    products = f["products"][["product_id", "product_name", "category"]].drop_duplicates("product_id")
    channels = f["channels"].drop_duplicates("channel_id")
    econ = tx.merge(products, on="product_id", how="left", suffixes=("", "_dim")).merge(costs, on="product_id", how="left").merge(channels, on="channel_id", how="left").merge(returns, on="transaction_id", how="left").merge(service, on="transaction_id", how="left")
    for col in ["refund_amount", "return_processing_cost", "return_quantity", "service_cost"]:
        econ[col] = econ[col].fillna(0.0)
    econ["cogs"] = econ["quantity"] * econ["unit_cost"]
    econ["fulfillment"] = econ["quantity"] * econ["fulfillment_cost"]
    econ["channel_fees"] = econ["net_revenue"] * econ["fee_rate"]
    marketing = f["marketing"].copy()
    marketing["month"] = pd.to_datetime(marketing["month"])
    marketing = marketing.groupby(["month", "channel_id"], as_index=False)["marketing_spend"].sum()
    econ = econ.merge(marketing, on=["month", "channel_id"], how="left")
    econ["marketing_spend"] = econ["marketing_spend"].fillna(0.0)
    denom = econ.groupby(["month", "channel_id"])["net_revenue"].transform("sum")
    econ["allocated_marketing"] = np.where(denom.ne(0), econ["marketing_spend"] * econ["net_revenue"] / denom, 0.0)
    econ["revenue"] = econ["net_revenue"] - econ["refund_amount"]
    econ["gross_profit"] = econ["revenue"] - econ["cogs"]
    econ["contribution_margin"] = econ["gross_profit"] - econ[["allocated_marketing", "fulfillment", "channel_fees", "return_processing_cost", "service_cost"]].sum(axis=1)
    econ["discount_amount"] = econ["gross_revenue"] - econ["net_revenue"]
    money = ["gross_revenue", "net_revenue", "refund_amount", "revenue", "cogs", "gross_profit", "allocated_marketing", "fulfillment", "channel_fees", "return_processing_cost", "service_cost", "contribution_margin", "discount_amount"]
    econ[money] = econ[money].round(2)

    sum_cols = ["revenue", "cogs", "gross_profit", "allocated_marketing", "fulfillment", "channel_fees", "return_processing_cost", "service_cost", "contribution_margin", "refund_amount", "return_quantity", "quantity", "discount_amount", "gross_revenue"]
    monthly_channel = econ.groupby(["month", "channel_id", "channel_name"], as_index=False)[sum_cols].sum()
    monthly = econ.groupby("month", as_index=False)[sum_cols].sum()

    budgets = f["budgets"].copy()
    budgets["month"] = pd.to_datetime(budgets["month"])
    budgets = budgets.merge(channels[["channel_id", "channel_name"]], on="channel_id", how="left")
    bva = monthly_channel.merge(budgets, on=["month", "channel_id", "channel_name"], how="outer").fillna(0)
    bva["budget_contribution"] = bva["revenue_budget"] - bva["cogs_budget"] - bva["marketing_budget"] - bva["operating_cost_budget"]

    customer = econ.groupby("customer_id", as_index=False).agg(revenue=("revenue", "sum"), contribution_margin=("contribution_margin", "sum"), orders=("invoice_id", "nunique"), refunds=("refund_amount", "sum"), last_purchase=("order_date", "max"))
    med_r, med_c = customer["revenue"].median(), customer["contribution_margin"].median()
    customer["profitability_segment"] = np.select([(customer.revenue >= med_r) & (customer.contribution_margin >= med_c), customer.revenue >= med_r, customer.contribution_margin >= med_c], ["High revenue / high profit", "High revenue / low profit", "Low revenue / high profit"], default="Low revenue / low profit")
    customer["contribution_margin_pct"] = customer["contribution_margin"].div(customer["revenue"].replace(0, np.nan))

    product = econ.groupby(["product_id", "product_name", "category"], as_index=False).agg(revenue=("revenue", "sum"), gross_profit=("gross_profit", "sum"), contribution_margin=("contribution_margin", "sum"), refunds=("refund_amount", "sum"), discounts=("discount_amount", "sum"), gross_revenue=("gross_revenue", "sum"), units=("quantity", "sum"), returned_units=("return_quantity", "sum"))
    product["contribution_margin_pct"] = product["contribution_margin"].div(product["revenue"].replace(0, np.nan))
    product["return_rate"] = product["returned_units"].div(product["units"].replace(0, np.nan))
    product["discount_rate"] = product["discounts"].div(product["gross_revenue"].replace(0, np.nan))

    channel = econ.groupby(["channel_id", "channel_name"], as_index=False).agg(revenue=("revenue", "sum"), gross_profit=("gross_profit", "sum"), contribution_margin=("contribution_margin", "sum"), refunds=("refund_amount", "sum"), units=("quantity", "sum"), returned_units=("return_quantity", "sum"), marketing=("allocated_marketing", "sum"), orders=("invoice_id", "nunique"))
    channel["gross_margin_pct"] = channel["gross_profit"].div(channel["revenue"].replace(0, np.nan))
    channel["contribution_margin_pct"] = channel["contribution_margin"].div(channel["revenue"].replace(0, np.nan))
    channel["return_rate"] = channel["returned_units"].div(channel["units"].replace(0, np.nan))

    return {"economics": econ, "monthly": monthly, "monthly_channel": monthly_channel, "budget_variance": bva, "customer": customer, "product": product, "channel": channel, "budgets": budgets, "customers": f["customers"], "products": products, "channels": channels}


def build_forecast(monthly: pd.DataFrame, horizon: int = 6) -> pd.DataFrame:
    hist = monthly[["month", "quantity"]].sort_values("month").rename(columns={"quantity": "actual_units"})
    last = hist["month"].max()
    residual = hist["actual_units"] - hist["actual_units"].shift(12)
    spread = float(residual.dropna().std() if residual.notna().sum() > 1 else hist["actual_units"].std())
    rows = []
    for i in range(1, horizon + 1):
        month = last + pd.offsets.MonthBegin(i)
        prior = hist.loc[hist.month == month - pd.DateOffset(years=1), "actual_units"]
        point = float(prior.iloc[0] if len(prior) else hist["actual_units"].tail(3).mean())
        rows.append({"month": month, "model": "Seasonal naive", "forecast_units": round(point), "lower_80": max(0, round(point - 1.282 * spread)), "upper_80": round(point + 1.282 * spread), "is_benchmark": True})
    return pd.DataFrame(rows)


def export_extracts(model: dict[str, pd.DataFrame], out: Path) -> None:
    extracts = out / "power_bi_extracts"
    extracts.mkdir(parents=True, exist_ok=True)
    econ_cols = ["transaction_id", "invoice_id", "order_date", "month", "customer_id", "product_id", "channel_id", "quantity", "return_quantity", "gross_revenue", "discount_amount", "net_revenue", "refund_amount", "revenue", "cogs", "gross_profit", "allocated_marketing", "fulfillment", "channel_fees", "return_processing_cost", "service_cost", "contribution_margin"]
    model["economics"][econ_cols].to_csv(extracts / "fact_economics.csv", index=False)
    model["budgets"][["month", "channel_id", "revenue_budget", "cogs_budget", "marketing_budget", "operating_cost_budget"]].to_csv(extracts / "fact_budget.csv", index=False)
    model["customers"].to_csv(extracts / "dim_customer.csv", index=False)
    model["products"].to_csv(extracts / "dim_product.csv", index=False)
    model["channels"][["channel_id", "channel_name"]].to_csv(extracts / "dim_channel.csv", index=False)
    dates = pd.DataFrame({"date": pd.date_range(model["economics"].order_date.min(), model["economics"].order_date.max(), freq="D")})
    dates["month"] = dates.date.dt.to_period("M").dt.to_timestamp(); dates["year"] = dates.date.dt.year; dates["quarter"] = "Q" + dates.date.dt.quarter.astype(str); dates["month_name"] = dates.date.dt.strftime("%b"); dates["year_month"] = dates.date.dt.strftime("%Y-%m")
    dates.to_csv(extracts / "dim_date.csv", index=False)
    build_forecast(model["monthly"]).to_csv(extracts / "fact_forecast.csv", index=False)
    scenario_path = ROOT / "artifacts" / "scenario_metadata.json"
    if scenario_path.exists():
        scenario = json.loads(scenario_path.read_text(encoding="utf-8"))
        pd.DataFrame(scenario.get("results", [])).to_csv(extracts / "scenario_results.csv", index=False)
        pd.DataFrame([{"scenario": k, **v} for k, v in scenario.get("scenarios", {}).items()]).to_csv(extracts / "scenario_parameters.csv", index=False)
    rls = pd.DataFrame([{"user_principal_name": "manager.online@example.com", "channel_id": str(model["channels"].iloc[0].channel_id)}, {"user_principal_name": "manager.store@example.com", "channel_id": str(model["channels"].iloc[min(1, len(model["channels"])-1)].channel_id)}])
    rls.to_csv(extracts / "rls_channel_access.csv", index=False)
    totals = model["economics"][["revenue", "refund_amount", "cogs", "gross_profit", "allocated_marketing", "fulfillment", "channel_fees", "return_processing_cost", "service_cost", "contribution_margin"]].sum().round(2).to_dict()
    totals.update({"order_line_count": int(len(model["economics"])), "invoice_count": int(model["economics"].invoice_id.nunique()), "min_date": str(model["economics"].order_date.min().date()), "max_date": str(model["economics"].order_date.max().date())})
    (extracts / "reconciliation_totals.json").write_text(json.dumps(totals, indent=2), encoding="utf-8")


def title(ws, text: str, subtitle: str, end_col: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=end_col)
    ws["A1"] = text; ws["A1"].font = Font(size=18, bold=True, color=WHITE); ws["A1"].fill = PatternFill("solid", fgColor=NAVY); ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=end_col); ws["A2"] = subtitle; ws["A2"].font = Font(italic=True, color="666666")


def add_table(ws, df: pd.DataFrame, name: str, start_row: int = 4, formats: dict[str, str] | None = None) -> None:
    formats = formats or {}
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(start_row, j, str(col).replace("_", " ").title()); c.fill = PatternFill("solid", fgColor=BLUE); c.font = Font(bold=True, color=WHITE); c.alignment = Alignment(wrap_text=True)
    for i, row in enumerate(df.itertuples(index=False, name=None), start_row + 1):
        for j, value in enumerate(row, 1):
            if pd.isna(value): value = None
            if isinstance(value, pd.Timestamp): value = value.to_pydatetime()
            ws.cell(i, j, value)
            fmt = formats.get(df.columns[j-1])
            if fmt: ws.cell(i, j).number_format = fmt
    end = start_row + len(df)
    tab = Table(displayName=name, ref=f"A{start_row}:{ws.cell(end, len(df.columns)).coordinate}")
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True, showFirstColumn=False, showLastColumn=False)
    ws.add_table(tab); ws.freeze_panes = f"A{start_row+1}"; ws.auto_filter.ref = tab.ref
    from openpyxl.utils import get_column_letter
    for j, col in enumerate(df.columns, 1): ws.column_dimensions[get_column_letter(j)].width = min(28, max(12, len(str(col)) + 3))


def build_workbook(model: dict[str, pd.DataFrame], path: Path) -> None:
    wb = Workbook(); wb.remove(wb.active)
    cover = wb.create_sheet("Cover"); title(cover, "Management Finance Pack", "Governed-equivalent export; management P&L, not a statutory statement", 8)
    cover["A4"] = "Purpose"; cover["A4"].font = Font(bold=True, color=NAVY, size=14)
    cover["A5"] = "Decision-ready monthly performance, budget variance, profitability and reconciliation controls."
    cover["A7"] = "Data period"; cover["B7"] = model["economics"].order_date.min().date(); cover["C7"] = model["economics"].order_date.max().date()
    cover["A8"] = "Generated from"; cover["B8"] = "data/processed/*.csv using governed SQL-equivalent rules"
    cover["A10"] = "Navigation"; cover["A10"].font = Font(bold=True, color=NAVY, size=14)
    for r, name in enumerate(["Monthly P&L", "Budget vs Actual", "Customer Profitability", "Product Profitability", "Channel Profitability", "Variance Bridge", "Controls & Definitions"], 11):
        cover.cell(r, 1, name); cover.cell(r, 1).hyperlink = f"#'{name}'!A1"; cover.cell(r, 1).style = "Hyperlink"
    cover.column_dimensions["A"].width = 28; cover.column_dimensions["B"].width = 60

    m = model["monthly"].sort_values("month").copy()
    pnl = m[["month", "revenue", "cogs", "allocated_marketing", "fulfillment", "channel_fees", "return_processing_cost", "service_cost"]].rename(columns={"allocated_marketing":"marketing", "return_processing_cost":"return_cost"})
    pnl.insert(3, "gross_profit", np.nan); pnl["contribution_margin"] = np.nan; pnl["gross_margin_pct"] = np.nan; pnl["contribution_margin_pct"] = np.nan
    ws = wb.create_sheet("Monthly P&L"); title(ws, "Monthly Management P&L", "Calculated rows use Excel formulas; source amounts come from governed-equivalent line economics", len(pnl.columns)); add_table(ws, pnl, "tblMonthlyPnL", formats={c:CURRENCY for c in pnl.columns if c != "month"})
    for r in range(5, 5 + len(pnl)):
        ws.cell(r,4, f"=B{r}-C{r}"); ws.cell(r,10, f"=D{r}-SUM(E{r}:I{r})"); ws.cell(r,11,f'=IFERROR(D{r}/B{r},0)'); ws.cell(r,12,f'=IFERROR(J{r}/B{r},0)'); ws.cell(r,11).number_format=PERCENT; ws.cell(r,12).number_format=PERCENT
    chart = LineChart(); chart.title="Revenue and Contribution Trend"; chart.y_axis.title="GBP"; chart.add_data(Reference(ws,min_col=2,max_col=10,min_row=4,max_row=4+len(pnl)), titles_from_data=True, from_rows=False); chart.set_categories(Reference(ws,min_col=1,min_row=5,max_row=4+len(pnl))); chart.height=8; chart.width=17; ws.add_chart(chart,"N4")

    b = model["budget_variance"].sort_values(["month","channel_name"])[["month","channel_name","revenue","revenue_budget","cogs","cogs_budget","allocated_marketing","marketing_budget","contribution_margin","budget_contribution"]].rename(columns={"revenue":"actual_revenue","cogs":"actual_cogs","allocated_marketing":"actual_marketing","contribution_margin":"actual_contribution"})
    for pos, name in [(4,"revenue_variance"),(7,"cogs_variance"),(10,"marketing_variance"),(13,"contribution_variance")]: b.insert(pos,name,np.nan)
    ws = wb.create_sheet("Budget vs Actual"); title(ws,"Budget vs Actual","Positive cost variance means actual cost exceeds budget; investigate rather than treating as favorable",len(b.columns)); add_table(ws,b,"tblBudgetActual",formats={c:CURRENCY for c in b.columns if c not in ["month","channel_name"]})
    for r in range(5,5+len(b)):
        ws.cell(r,5,f"=C{r}-D{r}"); ws.cell(r,8,f"=F{r}-G{r}"); ws.cell(r,11,f"=I{r}-J{r}"); ws.cell(r,14,f"=L{r}-M{r}")
    ws.conditional_formatting.add(f"E5:E{4+len(b)}",ColorScaleRule(start_type="min",start_color="F8696B",mid_type="percentile",mid_value=50,mid_color="FFEB84",end_type="max",end_color="63BE7B"))

    formats={"revenue":CURRENCY,"contribution_margin":CURRENCY,"refunds":CURRENCY,"contribution_margin_pct":PERCENT}
    ws=wb.create_sheet("Customer Profitability"); title(ws,"Customer Profitability","Segmented using portfolio medians; use for prioritisation, not causal targeting",len(model["customer"].columns)); add_table(ws,model["customer"].sort_values("contribution_margin",ascending=False),"tblCustomerProfit",formats=formats)
    pf={**formats,"gross_profit":CURRENCY,"discounts":CURRENCY,"gross_revenue":CURRENCY,"return_rate":PERCENT,"discount_rate":PERCENT}
    ws=wb.create_sheet("Product Profitability"); title(ws,"Product Profitability","Revenue, margin, return and discount leakage by product",len(model["product"].columns)); add_table(ws,model["product"].sort_values("contribution_margin",ascending=False),"tblProductProfit",formats=pf)
    cf={**formats,"gross_profit":CURRENCY,"marketing":CURRENCY,"gross_margin_pct":PERCENT,"return_rate":PERCENT}
    ws=wb.create_sheet("Channel Profitability"); title(ws,"Channel Profitability","Channel economics after allocated marketing and variable costs",len(model["channel"].columns)); add_table(ws,model["channel"].sort_values("contribution_margin",ascending=False),"tblChannelProfit",formats=cf)
    chart=BarChart(); chart.title="Contribution Margin by Channel"; chart.add_data(Reference(ws,min_col=4,min_row=4,max_row=4+len(model["channel"])),titles_from_data=True); chart.set_categories(Reference(ws,min_col=2,min_row=5,max_row=4+len(model["channel"]))); ws.add_chart(chart,"N4")

    bridge = pd.DataFrame({"component":["Revenue","COGS","Marketing","Fulfillment","Channel fees","Return processing","Service cost","Contribution margin"],"amount":[m.revenue.sum(),-m.cogs.sum(),-m.allocated_marketing.sum(),-m.fulfillment.sum(),-m.channel_fees.sum(),-m.return_processing_cost.sum(),-m.service_cost.sum(),m.contribution_margin.sum()]})
    ws=wb.create_sheet("Variance Bridge"); title(ws,"Margin Leakage Bridge","Revenue to contribution margin; negative bars are leakage components",2); add_table(ws,bridge,"tblVarianceBridge",formats={"amount":CURRENCY}); chart=BarChart(); chart.type="col"; chart.title="Revenue to Contribution"; chart.add_data(Reference(ws,min_col=2,min_row=4,max_row=12),titles_from_data=True); chart.set_categories(Reference(ws,min_col=1,min_row=5,max_row=12)); chart.height=8; chart.width=15; ws.add_chart(chart,"D4")

    ws=wb.create_sheet("Controls & Definitions"); title(ws,"Controls & Definitions","Workbook totals reconcile to governed-equivalent line economics",5)
    controls=[("Order lines",len(model["economics"]),"Count of governed economics rows"),("Revenue",model["economics"].revenue.sum(),"Discounted sales less refunds"),("Refunds",model["economics"].refund_amount.sum(),"Refund amount on returned lines"),("COGS",model["economics"].cogs.sum(),"Quantity × latest governed unit cost"),("Gross profit",model["economics"].gross_profit.sum(),"Revenue − COGS"),("Contribution margin",model["economics"].contribution_margin.sum(),"Gross profit less marketing, fulfillment, channel fees, return processing and service")]
    cdf=pd.DataFrame(controls,columns=["control","governed_total","definition"]); add_table(ws,cdf,"tblControls",formats={"governed_total":CURRENCY})
    ws["E4"]="Workbook check"; ws["E4"].fill=PatternFill("solid",fgColor=BLUE); ws["E4"].font=Font(bold=True,color=WHITE)
    ws["E5"]="=IF(ABS('Monthly P&L'!J29-B10)<0.01,\"PASS\",\"CHECK\")" if len(pnl)==24 else f'=IF(ABS(SUM(\'Monthly P&L\'!J5:J{4+len(pnl)})-B10)<0.01,"PASS","CHECK")'
    ws["A14"]="Important caveat"; ws["A14"].font=Font(bold=True,color=ORANGE); ws["A15"]="This is a management P&L, not a statutory accounting statement. Synthetic/demo fields remain subject to documented assumptions."
    ws.merge_cells("A15:E16"); ws["A15"].alignment=Alignment(wrap_text=True,vertical="top")

    thin=Side(style="thin",color="D9E1F2")
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines=False
        for row in ws.iter_rows():
            for cell in row:
                if cell.row>3: cell.border=Border(bottom=thin)
        ws.freeze_panes = ws.freeze_panes or "A4"
    path.parent.mkdir(parents=True,exist_ok=True); wb.save(path)


def validate_outputs(workbook: Path, out: Path) -> dict:
    wb = load_workbook(workbook, data_only=False)
    expected = ["Cover","Monthly P&L","Budget vs Actual","Customer Profitability","Product Profitability","Channel Profitability","Variance Bridge","Controls & Definitions"]
    checks = {"sheets_exact": wb.sheetnames == expected, "pnl_formulas": sum(1 for row in wb["Monthly P&L"].iter_rows() for c in row if c.data_type == "f") >= 4, "budget_formulas": sum(1 for row in wb["Budget vs Actual"].iter_rows() for c in row if c.data_type == "f") >= 4, "tables": sum(len(ws.tables) for ws in wb.worksheets) >= 7, "charts": sum(len(ws._charts) for ws in wb.worksheets) >= 3, "freeze_panes": all(ws.freeze_panes for ws in wb.worksheets), "extracts_present": all((out/"power_bi_extracts"/x).exists() for x in ["fact_economics.csv","fact_budget.csv","dim_date.csv","dim_customer.csv","dim_product.csv","dim_channel.csv","fact_forecast.csv","rls_channel_access.csv","reconciliation_totals.json"])}
    checks["passed"] = all(checks.values())
    (out/"validation_report.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")
    if not checks["passed"]: raise AssertionError(checks)
    return checks


def main() -> None:
    parser=argparse.ArgumentParser(); parser.add_argument("--input",type=Path,default=DEFAULT_INPUT); parser.add_argument("--output",type=Path,default=DEFAULT_OUTPUT); args=parser.parse_args()
    model=build_model(read_inputs(args.input)); args.output.mkdir(parents=True,exist_ok=True)
    export_extracts(model,args.output); workbook=args.output/"Enterprise_Management_Finance_Pack.xlsx"; build_workbook(model,workbook); checks=validate_outputs(workbook,args.output)
    print(json.dumps({"workbook":str(workbook),"validation":checks},indent=2))

if __name__ == "__main__": main()
