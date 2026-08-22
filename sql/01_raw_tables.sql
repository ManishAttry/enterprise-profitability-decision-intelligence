\set ON_ERROR_STOP on
BEGIN;
CREATE TABLE raw.transactions (transaction_id text, invoice_id text, product_id text, product_name text, customer_id text, country text, transaction_ts text, quantity text, unit_price text, channel_id text, discount_pct text, source_type text, is_return text, order_date text, month text, gross_revenue text, net_revenue text);
CREATE TABLE raw.customers (customer_id text, country text, first_purchase_date text, acquisition_channel_id text);
CREATE TABLE raw.products (product_id text, product_name text, category text);
CREATE TABLE raw.channels (channel_id text, channel_name text, fee_rate text, fulfillment_cost text, base_return_rate text);
CREATE TABLE raw.product_costs (product_id text, unit_cost text, effective_from text);
CREATE TABLE raw.returns (return_id text, transaction_id text, return_date text, return_quantity text, return_reason text, refund_amount text, processing_cost text);
CREATE TABLE raw.marketing (campaign_id text, month text, channel_id text, marketing_spend text, impressions text, clicks text);
CREATE TABLE raw.budgets (month text, channel_id text, revenue_budget text, cogs_budget text, marketing_budget text, operating_cost_budget text);
CREATE TABLE raw.inventory (month text, product_id text, units_sold text, opening_units text, receipts_units text, closing_units text, stockout_flag text);
CREATE TABLE raw.service (case_id text, transaction_id text, customer_id text, case_date text, case_type text, resolution_hours text, service_cost text);
COMMIT;
