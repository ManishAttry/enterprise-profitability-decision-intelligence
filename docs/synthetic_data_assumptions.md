# Synthetic data assumptions

All generated fields and demo rows are synthetic and are never represented as observed business facts.

| Area / fields | Why required | Generation logic and relationships | Limitations |
|---|---|---|---|
| Demo transaction core | Makes the repository runnable without a download | Fixed seed; 24 calendar months; November/December demand uplift and January/February softness; stable product/customer pools | Plausible rather than calibrated to a specific company |
| Channel and fees | Enables channel profitability | Fixed channel mix; marketplace has the highest fee and return propensity; phone has higher fulfillment cost | Simplified channel economics |
| Discounts | Supports margin leakage | Mostly zero/low discounts; discount reduces net revenue and modestly increases return probability | No causal claim |
| Product costs | Supports gross margin | Category cost ratios with small seeded variation; cost derives from observed average product price | Not supplier invoices |
| Returns | Supports refund and leakage analysis | Probability depends on channel and discount; returned units never exceed purchased units | Return dates may extend beyond sales period |
| Marketing | Supports CAC/budget analysis | Spend is a channel-specific share of monthly revenue; impressions and clicks scale with spend | Attribution is synthetic |
| Budgets | Supports variance analysis | Revenue budget is near actual with seeded planning error; cost budgets use stable ratios | Designed for analysis, not a forecast |
| Inventory | Supports service-level analysis | Opening stock and receipts scale with sold units; closing stock follows stock-flow identity | No supplier lead-time model |
| Service | Supports retention-cost analysis | Return cases plus a small sample of other orders; cost increases with resolution time | Text and agent-level details omitted |

The fixed random seed makes identical inputs and configuration reproducible. Change the seed only to create an explicitly different scenario.
