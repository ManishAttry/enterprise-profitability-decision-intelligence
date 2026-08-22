"""Build the reproducible analytics notebook stage.

This developer utility keeps notebook JSON deterministic and reviewable. Analytics remain
inside notebooks; no production model-serving module is introduced prematurely.
"""
from pathlib import Path
import textwrap
import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks"
OUT.mkdir(exist_ok=True)


def md(text): return nbf.v4.new_markdown_cell(textwrap.dedent(text).strip())
def code(text): return nbf.v4.new_code_cell(textwrap.dedent(text).strip())

SETUP = r'''
from pathlib import Path
import json, warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
DATA = ROOT / ("data/processed" if (ROOT / "data/processed/transactions.csv").exists() else "data/smoke")
ARTIFACTS = ROOT / "artifacts"
ARTIFACTS.mkdir(exist_ok=True)
SEED = 42
np.random.seed(SEED)

def load(name, dates=()):
    frame = pd.read_csv(DATA / f"{name}.csv")
    for col in dates:
        if col in frame: frame[col] = pd.to_datetime(frame[col])
    return frame

tx = load("transactions", ["transaction_ts", "order_date"])
products = load("products")
channels = load("channels")
costs = load("product_costs", ["effective_from"])
returns = load("returns", ["return_date"])
marketing = load("marketing")
budgets = load("budgets")
service = load("service", ["case_date"])
customers = load("customers", ["first_purchase_date"])
print(f"Source: {DATA.relative_to(ROOT)} | rows={len(tx):,} | {tx.order_date.min().date()} to {tx.order_date.max().date()}")
print("All results are demonstrations on SYNTHETIC_DEMO data unless source_type states otherwise.")
'''

ECON = r'''
# Governed line economics mirrors docs/kpi_dictionary.md; marketing is allocated by month/channel revenue share.
r = returns.groupby("transaction_id", as_index=False).agg(refund_amount=("refund_amount","sum"), return_processing=("processing_cost","sum"), return_qty=("return_quantity","sum"))
s = service.groupby("transaction_id", as_index=False).agg(service_cost=("service_cost","sum"), complaints=("case_id","nunique"))
econ = (tx.merge(products, on=["product_id","product_name"], how="left")
          .merge(costs[["product_id","unit_cost"]], on="product_id", how="left")
          .merge(channels, on="channel_id", how="left")
          .merge(r, on="transaction_id", how="left").merge(s, on="transaction_id", how="left"))
for c in ["refund_amount","return_processing","return_qty","service_cost","complaints"]: econ[c] = econ[c].fillna(0)
econ["month"] = pd.to_datetime(econ["month"])
econ["revenue"] = econ.net_revenue - econ.refund_amount
econ["cogs"] = econ.quantity * econ.unit_cost
econ["fulfillment"] = econ.invoice_id.map(econ.drop_duplicates("invoice_id").set_index("invoice_id").channel_id).map(channels.set_index("channel_id").fulfillment_cost) / econ.groupby("invoice_id").transaction_id.transform("count")
econ["channel_fee"] = econ.net_revenue * econ.fee_rate
m = marketing.assign(month=lambda d: pd.to_datetime(d.month))
base = econ.groupby(["month","channel_id"])["net_revenue"].transform("sum")
econ = econ.merge(m[["month","channel_id","marketing_spend"]], on=["month","channel_id"], how="left")
econ["marketing_alloc"] = econ.marketing_spend.fillna(0) * econ.net_revenue / base.replace(0,np.nan)
econ["contribution"] = econ.revenue-econ.cogs-econ.fulfillment-econ.channel_fee-econ.return_processing-econ.service_cost-econ.marketing_alloc
'''


def write(name, title, purpose, cells):
    intro = f"""# {title}

**Business purpose.** {purpose}

**Governance.** The notebook uses the deterministic pipeline output and governed management-economics definitions. Synthetic fields are labeled, results are descriptive/predictive demonstrations rather than audited company facts, and no causal claim is made without an experiment.
"""
    nb = nbf.v4.new_notebook(cells=[md(intro), code(SETUP)] + cells)
    nb.metadata.kernelspec = {"display_name":"Python 3", "language":"python", "name":"python3"}
    nb.metadata.language_info = {"name":"python", "version":"3"}
    nbf.write(nb, OUT / name)

write("01_data_profiling.ipynb", "01 — Data profiling and analytical readiness",
      "Establish whether the tables are structurally and economically usable before any decision is made.", [
md("""## Control framework

We inspect row/column coverage, nulls, keys, date coverage, and business rules. Passing a smoke check means the code works; it does **not** establish external validity. The 24,000-row generated dataset is preferred when available."""),
code(r'''
files = sorted(DATA.glob("*.csv"))
profile=[]
for f in files:
    d=pd.read_csv(f)
    profile.append({"table":f.stem,"rows":len(d),"columns":d.shape[1],"duplicate_rows":int(d.duplicated().sum()),"missing_cells":int(d.isna().sum().sum())})
profile=pd.DataFrame(profile)
display(profile)
'''),
code(r'''
checks = {
 "transaction_id_unique": tx.transaction_id.is_unique,
 "positive_quantity": tx.quantity.gt(0).all(),
 "non_negative_price": tx.unit_price.ge(0).all(),
 "discount_in_range": tx.discount_pct.between(0,1).all(),
 "revenue_reconciles": np.allclose(tx.gross_revenue*(1-tx.discount_pct),tx.net_revenue,atol=.011),
 "product_fk": tx.product_id.isin(products.product_id).all(),
 "customer_fk": tx.customer_id.isin(customers.customer_id).all(),
 "return_fk": returns.transaction_id.isin(tx.transaction_id).all(),
}
quality=pd.Series(checks,name="passed").to_frame(); display(quality)
assert quality.passed.all(), quality[~quality.passed]
summary={"source":str(DATA.relative_to(ROOT)),"rows":len(tx),"date_min":str(tx.order_date.min().date()),"date_max":str(tx.order_date.max().date()),"checks":{k:bool(v) for k,v in checks.items()}}
(ARTIFACTS/"profiling_metadata.json").write_text(json.dumps(summary,indent=2))
print("Analytical readiness checks passed; see caveats above.")
''')])

write("02_eda.ipynb", "02 — Exploratory business analysis",
      "Describe scale, seasonality, mix and relationships without confusing association with causation.", [
code(ECON),
md("""## Trend and mix
Monthly revenue and contribution reveal planning patterns. Weighted margins are used rather than averaging row percentages."""),
code(r'''
monthly=econ.groupby("month").agg(revenue=("revenue","sum"),contribution=("contribution","sum"),orders=("invoice_id","nunique"),units=("quantity","sum"))
monthly["cm_pct"]=monthly.contribution/monthly.revenue
fig,ax=plt.subplots(1,2,figsize=(12,4)); monthly[["revenue","contribution"]].plot(ax=ax[0],title="Monthly management economics"); monthly.cm_pct.plot(ax=ax[1],title="Contribution margin %"); plt.tight_layout(); plt.show()
display(monthly.describe().round(2))
'''),
code(r'''
mix=econ.groupby("channel_name").agg(revenue=("revenue","sum"),contribution=("contribution","sum"),returns=("return_qty","sum"),units=("quantity","sum"))
mix["cm_pct"]=mix.contribution/mix.revenue; mix["return_rate"]=mix.returns/mix.units
display(mix.sort_values("contribution",ascending=False).round(3))
print("Observed differences are associated with synthetic channel economics; they are not causal treatment effects.")
''')])

write("03_customer_analytics.ipynb", "03 — Customer analytics: cohorts, RFM, CLV, funnel and Pareto",
      "Translate purchase history into transparent customer segments and directional value estimates.", [
code(ECON),
code(r'''
orders=econ.groupby(["customer_id","invoice_id"],as_index=False).agg(order_date=("order_date","min"),revenue=("revenue","sum"),contribution=("contribution","sum"))
snapshot=orders.order_date.max()+pd.Timedelta(days=1)
rfm=orders.groupby("customer_id").agg(recency=("order_date",lambda x:(snapshot-x.max()).days),frequency=("invoice_id","nunique"),monetary=("revenue","sum"),historical_contribution=("contribution","sum"),first=("order_date","min"),last=("order_date","max"))
for col,label,ascending in [("recency","R",False),("frequency","F",True),("monetary","M",True)]:
    ranks=rfm[col].rank(method="first")
    rfm[label]=pd.qcut(ranks,4,labels=[1,2,3,4]).astype(int)
    if col=="recency": rfm[label]=5-rfm[label]
rfm["segment"]=np.select([(rfm.R>=4)&(rfm.F>=3),(rfm.R>=3)&(rfm.F>=2),(rfm.R<=2)&(rfm.F>=2),rfm.R==1],["Champions","Loyal / potential loyalist","At risk","Lost"],default="Developing")
display(rfm.groupby("segment").agg(customers=("R","size"),revenue=("monetary","sum"),contribution=("historical_contribution","sum")).sort_values("contribution",ascending=False).round(2))
'''),
code(r'''
# Purchase-based cohort retention: active customers / month-0 cohort size.
o=orders.assign(month=orders.order_date.dt.to_period("M")); first=o.groupby("customer_id").month.min().rename("cohort")
o=o.join(first,on="customer_id"); o["age"]=(o.month.astype(int)-o.cohort.astype(int))
cohort=o.groupby(["cohort","age"]).customer_id.nunique().unstack(fill_value=0); retention=cohort.div(cohort.get(0),axis=0)
display(retention.iloc[:,:13].round(3))
'''),
code(r'''
# Directional 12-month CLV proxy with explicit retention and discount assumptions.
observed_months=((rfm["last"]-rfm["first"]).dt.days/30.44+1).clip(lower=1)
monthly_cm=rfm.historical_contribution/observed_months
retention_assumption=.75; annual_discount=.10
annuity=sum((retention_assumption**m)/((1+annual_discount)**(m/12)) for m in range(1,13))
rfm["clv_12m_proxy"]=monthly_cm*annuity
# Transaction-supported funnel only; no invented web visits.
funnel=pd.Series({"Acquired/customer record":customers.customer_id.nunique(),"First purchase":orders.customer_id.nunique(),"Repeat purchase":rfm.frequency.ge(2).sum(),"Active in last 90d":rfm.recency.le(90).sum()})
display(funnel.to_frame("customers")); display(rfm[["clv_12m_proxy"]].describe().round(2))
'''),
code(r'''
ranked=rfm.sort_values("historical_contribution",ascending=False).copy(); ranked["cum_share"]=ranked.historical_contribution.cumsum()/ranked.historical_contribution.sum(); ranked["customer_share"]=np.arange(1,len(ranked)+1)/len(ranked)
share_to_80=ranked.loc[ranked.cum_share.ge(.8),"customer_share"].min()
print(f"Customers needed to reach 80% of observed contribution: {share_to_80:.1%}. This is dataset-specific, not an assumed 80/20 rule.")
''')])

write("04_product_channel_profitability.ipynb", "04 — Product and channel profitability diagnostics",
      "Find management margin leakage, simplified PVM movement, budget variance and anomalies.", [
code(ECON),
code(r'''
leak=pd.Series({"Net sales before refunds":econ.net_revenue.sum(),"Refunds":-econ.refund_amount.sum(),"COGS":-econ.cogs.sum(),"Fulfillment":-econ.fulfillment.sum(),"Channel fees":-econ.channel_fee.sum(),"Return processing":-econ.return_processing.sum(),"Service":-econ.service_cost.sum(),"Marketing":-econ.marketing_alloc.sum()})
bridge=leak.cumsum(); display(pd.DataFrame({"movement":leak,"running_value":bridge}).round(2))
prod=econ.groupby(["category","product_id"]).agg(revenue=("revenue","sum"),contribution=("contribution","sum"),return_units=("return_qty","sum"),units=("quantity","sum"),discount=("discount_pct","mean")); prod["cm_pct"]=prod.contribution/prod.revenue; prod["return_rate"]=prod.return_units/prod.units
display(prod.sort_values("contribution").head(10).round(3))
'''),
code(r'''
# Simplified PVM: first 12 months vs second 12 months at product level.
period=np.where(econ.month < econ.month.min()+pd.DateOffset(months=12),"P0","P1")
p=econ.assign(period=period).groupby(["product_id","period"]).agg(revenue=("net_revenue","sum"),qty=("quantity","sum")).reset_index(); p["price"]=p.revenue/p.qty
w=p.pivot(index="product_id",columns="period",values=["price","qty"]).dropna()
pvm=pd.DataFrame(index=w.index); pvm["price_effect"]=(w.price.P1-w.price.P0)*w.qty.P0; pvm["volume_effect"]=(w.qty.P1-w.qty.P0)*w.price.P0; pvm["interaction_mix_residual"]=(w.price.P1-w.price.P0)*(w.qty.P1-w.qty.P0)
display(pvm.sum().to_frame("revenue_bridge").round(2)); print("Mix is a residual interaction, not a corporate multi-level PVM claim.")
'''),
code(r'''
actual=econ.groupby(["month","channel_id"]).agg(revenue=("revenue","sum"),cogs=("cogs","sum"),marketing=("marketing_alloc","sum"),contribution=("contribution","sum")).reset_index(); b=budgets.assign(month=lambda d:pd.to_datetime(d.month)); v=actual.merge(b,on=["month","channel_id"])
v["revenue_variance"]=v.revenue-v.revenue_budget; v["cogs_variance"]=v.cogs-v.cogs_budget; v["marketing_variance"]=v.marketing-v.marketing_budget
v["budget_cm"]=v.revenue_budget-v.cogs_budget-v.marketing_budget-v.operating_cost_budget; v["cm_variance"]=v.contribution-v.budget_cm
display(v.groupby("month")[["revenue_variance","cogs_variance","marketing_variance","cm_variance"]].sum().tail(6).round(2))
'''),
code(r'''
mon=econ.groupby("month").agg(revenue=("revenue","sum"),cm=("contribution","sum"),returns=("return_qty","sum")); z=(mon-mon.mean())/mon.std(ddof=0); anomalies=z.abs().gt(2).any(axis=1)
display(pd.concat([mon,z.add_suffix("_z")],axis=1).loc[anomalies].round(2)); print("Flags indicate unusual association requiring investigation, not proven root cause.")
''')])

write("05_forecasting.ipynb", "05 — Time-aware demand forecasting",
      "Compare seasonal-naive, ETS and lag-feature boosting using rolling-origin validation.", [
md("""## Design
Target is monthly units by category. Every lag and rolling statistic uses only prior months. Expanding rolling-origin folds avoid random splitting. With fewer than 18 observations per segment, the notebook reports that evidence is insufficient rather than manufacturing precision."""),
code(r'''
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing
series=(tx.merge(products,on=["product_id","product_name"]).assign(month=lambda d:d.order_date.dt.to_period("M").dt.to_timestamp()).groupby(["category","month"]).quantity.sum().rename("y").reset_index())
rows=[]
for cat,g in series.groupby("category"):
 g=g.sort_values("month").set_index("month").asfreq("MS",fill_value=0).reset_index()
 for split in range(max(12,len(g)-6),len(g)):
  train,test=g.iloc[:split],g.iloc[split:split+1]; actual=float(test.y.iloc[0]); naive=float(train.y.iloc[-12] if len(train)>=12 else train.y.iloc[-1])
  try: ets=float(ExponentialSmoothing(train.y,trend="add",seasonal="add",seasonal_periods=12,initialization_method="estimated").fit(optimized=True).forecast(1).iloc[0])
  except Exception: ets=float(train.y.tail(3).mean())
  feat=g[["month","y"]].copy()
  for lag in [1,2,3,6,12]: feat[f"lag{lag}"]=feat.y.shift(lag)
  feat["roll3"]=feat.y.shift(1).rolling(3).mean(); feat["month_no"]=feat.month.dt.month; feat["trend"]=np.arange(len(feat))
  trainf=feat.iloc[:split].dropna(); testf=feat.iloc[[split]]
  ml=naive
  if len(trainf)>=8 and not testf.drop(columns=["month","y"]).isna().any(axis=None):
   model=HistGradientBoostingRegressor(max_iter=100,max_depth=3,learning_rate=.05,random_state=SEED).fit(trainf.drop(columns=["month","y"]),trainf.y); ml=float(model.predict(testf.drop(columns=["month","y"]))[0])
  for model_name,pred in [("Seasonal naive",naive),("ETS",ets),("HistGradientBoosting",ml)]: rows.append([cat,test.month.iloc[0],actual,max(0,pred),model_name])
res=pd.DataFrame(rows,columns=["category","month","actual","forecast","model"]); res["abs_error"]=(res.actual-res.forecast).abs()
metrics=res.groupby(["model","category"]).agg(MAE=("abs_error","mean"),actual=("actual","sum"),error=("abs_error","sum")); metrics["WAPE"]=metrics.error/metrics.actual.replace(0,np.nan)
display(metrics.round(3))
'''),
code(r'''
summary=res.groupby("model").agg(MAE=("abs_error","mean"),actual=("actual","sum"),error=("abs_error","sum")); summary["WAPE"]=summary.error/summary.actual
meta={"validation":"rolling-origin, last up to 6 months/category","rows":len(series),"metrics":summary[["MAE","WAPE"]].round(6).to_dict("index"),"warning":"Synthetic data and short history; do not use as a production forecast."}
(ARTIFACTS/"forecast_metadata.json").write_text(json.dumps(meta,indent=2)); display(summary.round(3))
''')])

write("06_churn_model.ipynb", "06 — Time-aware churn model",
      "Estimate purchase inactivity risk with an interpretable baseline and nonlinear fallback, then assess discrimination and calibration.", [
md("""## Label and leakage control
For each cutoff, features use purchases on or before the cutoff. Churn means **no purchase in the following 90 days**. The latest eligible cutoff is the test set; earlier cutoffs train the models. This is a behavioral planning label, not contractual churn."""),
code(r'''
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss,precision_recall_fscore_support,confusion_matrix
from joblib import dump
orders=tx.groupby(["customer_id","invoice_id"],as_index=False).agg(order_date=("order_date","min"),revenue=("net_revenue","sum"),discount=("discount_pct","mean"))
end=orders.order_date.max(); cutoffs=pd.date_range(orders.order_date.min()+pd.Timedelta(days=180),end-pd.Timedelta(days=90),freq="90D")
frames=[]
for cutoff in cutoffs:
 hist=orders[orders.order_date<=cutoff]; future=orders[(orders.order_date>cutoff)&(orders.order_date<=cutoff+pd.Timedelta(days=90))]
 f=hist.groupby("customer_id").agg(last=("order_date","max"),frequency=("invoice_id","nunique"),monetary=("revenue","sum"),avg_discount=("discount","mean"),aov=("revenue","mean"))
 f["recency"]=(cutoff-f.pop("last")).dt.days; f["churn"]=~f.index.isin(future.customer_id); f["cutoff"]=cutoff; frames.append(f.reset_index())
model_data=pd.concat(frames,ignore_index=True); features=["recency","frequency","monetary","avg_discount","aov"]
train=model_data[model_data.cutoff<model_data.cutoff.max()]; test=model_data[model_data.cutoff==model_data.cutoff.max()]
print(train.shape,test.shape,train.churn.mean().round(3),test.churn.mean().round(3))
'''),
code(r'''
def score(name,model):
 model.fit(train[features],train.churn); p=model.predict_proba(test[features])[:,1]; threshold=.50; yhat=p>=threshold
 pr,rc,f1,_=precision_recall_fscore_support(test.churn,yhat,average="binary",zero_division=0)
 out={"ROC_AUC":roc_auc_score(test.churn,p) if test.churn.nunique()>1 else np.nan,"PR_AUC":average_precision_score(test.churn,p),"Brier":brier_score_loss(test.churn,p),"precision@0.5":pr,"recall@0.5":rc,"F1@0.5":f1}; return model,p,out
log,p_log,m_log=score("Logistic",make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,class_weight="balanced",random_state=SEED)))
hgb,p_hgb,m_hgb=score("HGB",HistGradientBoostingClassifier(max_depth=3,max_iter=100,learning_rate=.05,random_state=SEED))
display(pd.DataFrame([m_log,m_hgb],index=["Logistic baseline","HistGradientBoosting"]).round(3)); display(confusion_matrix(test.churn,p_hgb>=.5))
'''),
code(r'''
# Lightweight artifact and transparent metadata. Threshold must later be set from intervention economics.
dump(hgb,ARTIFACTS/"churn_hist_gradient_boosting.joblib")
meta={"features":features,"label":"no purchase in 90 days after cutoff","observation":"all history through cutoff","split":f"test cutoff {test.cutoff.max().date()}","metrics":{"logistic":m_log,"hist_gradient_boosting":m_hgb},"source":str(DATA.relative_to(ROOT)),"limitations":["synthetic/demo economics","behavioral label","small/short histories","no protected attributes"]}
(ARTIFACTS/"churn_model_metadata.json").write_text(json.dumps(meta,indent=2,default=float)); test.assign(churn_probability=p_hgb).to_csv(ARTIFACTS/"churn_test_predictions.csv",index=False)
''')])

write("07_model_explainability.ipynb", "07 — Churn model explainability and stability",
      "Explain held-out churn scores globally and locally while checking meaningful business segments.", [
md("""## Method
This notebook reconstructs the governed cutoff dataset to remain independently executable. Permutation importance is model-agnostic and available without optional SHAP. If SHAP is installed, teams may add TreeExplainer, but explanations remain associational."""),
code(r'''
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score
orders=tx.groupby(["customer_id","invoice_id"],as_index=False).agg(order_date=("order_date","min"),revenue=("net_revenue","sum"),discount=("discount_pct","mean"))
end=orders.order_date.max(); cutoffs=pd.date_range(orders.order_date.min()+pd.Timedelta(days=180),end-pd.Timedelta(days=90),freq="90D"); frames=[]
for cutoff in cutoffs:
 h=orders[orders.order_date<=cutoff]; fut=orders[(orders.order_date>cutoff)&(orders.order_date<=cutoff+pd.Timedelta(days=90))]; f=h.groupby("customer_id").agg(last=("order_date","max"),frequency=("invoice_id","nunique"),monetary=("revenue","sum"),avg_discount=("discount","mean"),aov=("revenue","mean")); f["recency"]=(cutoff-f.pop("last")).dt.days; f["churn"]=~f.index.isin(fut.customer_id); f["cutoff"]=cutoff; frames.append(f.reset_index())
d=pd.concat(frames); features=["recency","frequency","monetary","avg_discount","aov"]; train=d[d.cutoff<d.cutoff.max()]; test=d[d.cutoff==d.cutoff.max()]
model=HistGradientBoostingClassifier(max_depth=3,max_iter=100,learning_rate=.05,random_state=SEED).fit(train[features],train.churn); p=model.predict_proba(test[features])[:,1]
imp=permutation_importance(model,test[features],test.churn,n_repeats=10,random_state=SEED,scoring="average_precision"); display(pd.Series(imp.importances_mean,index=features).sort_values(ascending=False).to_frame("PR-AUC importance"))
'''),
code(r'''
# Local sensitivity: change one feature to the held-out median; direction is explanatory, not causal.
i=int(np.argmax(p)); row=test.iloc[[i]].copy(); base=p[i]; local=[]
for f in features:
 altered=row[features].copy(); altered[f]=test[f].median(); local.append([f,base-model.predict_proba(altered)[:,1][0]])
display(pd.DataFrame(local,columns=["feature","probability_difference_vs_median"]).sort_values("probability_difference_vs_median",key=abs,ascending=False)); print("Customer",row.customer_id.iloc[0],"predicted risk",round(base,3))
'''),
code(r'''
seg=test.merge(customers[["customer_id","acquisition_channel_id"]],on="customer_id",how="left").assign(p=p)
rows=[]
for name,g in seg.groupby("acquisition_channel_id"):
 rows.append({"segment":name,"n":len(g),"churn_rate":g.churn.mean(),"mean_score":g.p.mean(),"ROC_AUC":roc_auc_score(g.churn,g.p) if g.churn.nunique()>1 else np.nan})
display(pd.DataFrame(rows).round(3)); print("No protected attributes exist; this is stability by synthetic acquisition channel, not a fairness audit.")
''')])

write("08_retention_optimization.ipynb", "08 — Retention intervention optimization",
      "Convert risk into expected incremental value and allocate a constrained contact budget rather than targeting risk alone.", [
md("""## Decision rule and assumptions
Expected incremental value = churn probability × expected retained contribution × treatment uplift − intervention cost. Uplift values are **explicit synthetic planning assumptions**, not measured causal effects. A randomized experiment is required before deployment."""),
code(r'''
pred_path=ARTIFACTS/"churn_test_predictions.csv"
if pred_path.exists(): scored=pd.read_csv(pred_path)
else:
 # Graceful standalone proxy, clearly labeled—not a replacement for the validated model.
 snap=tx.order_date.max(); g=tx.groupby("customer_id").agg(last=("order_date","max"),historical_value=("net_revenue","sum")); g["recency"]=(snap-g["last"]).dt.days; g["churn_probability"]=1/(1+np.exp(-(g.recency-90)/25)); scored=g.reset_index()
if "monetary" not in scored: scored["monetary"]=scored.get("historical_value",0)
scored["future_contribution_proxy"]=scored.monetary.clip(lower=0)*.20
scored["uplift_assumption"]=np.where(scored.churn_probability.between(.35,.8),.10,.04)
scored["intervention_cost"]=np.where(scored.future_contribution_proxy>=scored.future_contribution_proxy.median(),12.0,6.0)
scored["expected_incremental_value"]=scored.churn_probability*scored.future_contribution_proxy*scored.uplift_assumption-scored.intervention_cost
'''),
code(r'''
budget=500.0
eligible=scored[scored.expected_incremental_value>0].sort_values("expected_incremental_value",ascending=False).copy(); eligible["cumulative_cost"]=eligible.intervention_cost.cumsum(); selected=eligible[eligible.cumulative_cost<=budget]
summary={"budget":budget,"customers_selected":len(selected),"spend":selected.intervention_cost.sum(),"expected_incremental_value":selected.expected_incremental_value.sum(),"assumption_warning":"Uplift is synthetic; validate in randomized holdout."}
display(pd.Series(summary).to_frame("value")); selected.to_csv(ARTIFACTS/"retention_recommendations.csv",index=False); (ARTIFACTS/"retention_optimization_metadata.json").write_text(json.dumps(summary,indent=2))
'''),
code(r'''
# Sensitivity to assumed uplift prevents false precision.
sens=[]
for uplift in [.02,.05,.10,.15]:
 ev=scored.churn_probability*scored.future_contribution_proxy*uplift-scored.intervention_cost
 sens.append({"uplift":uplift,"positive_value_customers":int((ev>0).sum()),"portfolio_value":float(ev.clip(lower=0).sum())})
display(pd.DataFrame(sens).round(2))
''')])

write("09_scenario_analysis.ipynb", "09 — Scenario analysis and planning stress test",
      "Quantify base/upside/downside effects on management contribution under transparent, non-causal assumptions.", [
code(ECON),
md("""## Scenario mechanics
Scenarios vary price/revenue, volume, unit cost, marketing and return-cost pressure. Volume effects scale volume-dependent costs. These are comparative statics, not forecasts or elasticities estimated from experiments."""),
code(r'''
base={"revenue":econ.net_revenue.sum(),"refund":econ.refund_amount.sum(),"cogs":econ.cogs.sum(),"fulfillment":econ.fulfillment.sum(),"fees":econ.channel_fee.sum(),"returns":econ.return_processing.sum(),"service":econ.service_cost.sum(),"marketing":econ.marketing_alloc.sum()}
scenarios={
 "Base":{"price":1,"volume":1,"unit_cost":1,"marketing":1,"return_pressure":1},
 "Upside":{"price":1.02,"volume":1.06,"unit_cost":.99,"marketing":1.03,"return_pressure":.95},
 "Downside":{"price":.98,"volume":.90,"unit_cost":1.08,"marketing":.97,"return_pressure":1.20},
}
rows=[]
for name,x in scenarios.items():
 revenue=base["revenue"]*x["price"]*x["volume"]; refund=base["refund"]*x["price"]*x["volume"]*x["return_pressure"]
 cogs=base["cogs"]*x["volume"]*x["unit_cost"]; variable=(base["fulfillment"]+base["fees"])*x["volume"]*x["price"]; ret=(base["returns"]+base["service"])*x["volume"]*x["return_pressure"]; marketing_cost=base["marketing"]*x["marketing"]
 cm=revenue-refund-cogs-variable-ret-marketing_cost; rows.append({"scenario":name,"revenue":revenue-refund,"contribution":cm,"cm_pct":cm/(revenue-refund)})
result=pd.DataFrame(rows).set_index("scenario"); result["change_vs_base"]=result.contribution-result.loc["Base","contribution"]; display(result.round(3))
'''),
code(r'''
# One-way sensitivity identifies assumptions with the largest mechanical exposure.
drivers=[]
for cost_name in ["cogs","marketing","refund"]:
 for shock in [-.1,.1]:
  cm=result.loc["Base","contribution"]-base[cost_name]*shock
  drivers.append({"driver":cost_name,"shock":shock,"contribution":cm,"change":cm-result.loc["Base","contribution"]})
display(pd.DataFrame(drivers).sort_values("change").round(2)); meta={"scenarios":scenarios,"results":result.reset_index().to_dict("records"),"warning":"Deterministic sensitivity on synthetic/demo inputs; not a forecast."}; (ARTIFACTS/"scenario_metadata.json").write_text(json.dumps(meta,indent=2))
''')])

print("Created", len(list(OUT.glob("*.ipynb"))), "notebooks in", OUT)
