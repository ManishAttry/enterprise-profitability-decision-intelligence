\set ON_ERROR_STOP on
DO $$ DECLARE v_run bigint; v_fail bigint; BEGIN
SELECT max(run_id) INTO v_run FROM audit.etl_run;
IF v_run IS NULL THEN RAISE EXCEPTION 'No ETL run exists'; END IF;
DELETE FROM audit.test_result WHERE run_id=v_run;
INSERT INTO audit.test_result SELECT v_run,'fact_orders_pk_unique','structural',count(*)-count(DISTINCT order_line_key),clock_timestamp() FROM dw.fact_orders;
INSERT INTO audit.test_result SELECT v_run,'required_order_fields','structural',count(*) FILTER(WHERE transaction_id IS NULL OR customer_key IS NULL OR product_key IS NULL OR channel_key IS NULL),clock_timestamp() FROM dw.fact_orders;
INSERT INTO audit.test_result SELECT v_run,'orphan_order_dimensions','structural',count(*),clock_timestamp() FROM dw.fact_orders o LEFT JOIN dw.dim_customer c USING(customer_key) LEFT JOIN dw.dim_product p USING(product_key) LEFT JOIN dw.dim_channel h USING(channel_key) WHERE c.customer_key IS NULL OR p.product_key IS NULL OR h.channel_key IS NULL;
INSERT INTO audit.test_result SELECT v_run,'revenue_formula','business',count(*) FILTER(WHERE abs(net_revenue-(quantity*unit_price*(1-discount_pct)))>.02),clock_timestamp() FROM dw.fact_orders;
INSERT INTO audit.test_result SELECT v_run,'return_quantity_limit','business',count(*) FILTER(WHERE r.return_quantity>o.quantity OR r.refund_amount>o.net_revenue+.02),clock_timestamp() FROM dw.fact_returns r JOIN dw.fact_orders o USING(order_line_key);
INSERT INTO audit.test_result SELECT v_run,'nonnegative_costs','business',count(*) FILTER(WHERE cogs<0 OR fulfillment_cost<0 OR channel_fee<0),clock_timestamp() FROM dw.fact_costs;
INSERT INTO audit.test_result SELECT v_run,'inventory_identity','business',count(*) FILTER(WHERE closing_units<>GREATEST(0,opening_units+receipts_units-units_sold)),clock_timestamp() FROM dw.fact_inventory;
INSERT INTO audit.test_result SELECT v_run,'transaction_freshness','freshness',CASE WHEN max(d.full_date)<current_date-interval '120 days' THEN 1 ELSE 0 END,clock_timestamp() FROM dw.fact_orders o JOIN dw.dim_date d USING(date_key);
INSERT INTO audit.test_result SELECT v_run,'raw_to_fact_row_count','reconciliation',abs((SELECT count(*) FROM raw.transactions WHERE lower(is_return) IN ('false','0','f'))-(SELECT count(*) FROM dw.fact_orders)),clock_timestamp();
INSERT INTO audit.test_result SELECT v_run,'raw_to_fact_revenue','reconciliation',CASE WHEN abs((SELECT sum(net_revenue::numeric) FROM raw.transactions WHERE lower(is_return) IN ('false','0','f'))-(SELECT sum(net_revenue) FROM dw.fact_orders))>.02 THEN 1 ELSE 0 END,clock_timestamp();
INSERT INTO audit.test_result SELECT v_run,'governed_revenue_reconciliation','reconciliation',CASE WHEN abs((SELECT sum(net_revenue)-COALESCE(sum(refund_amount),0) FROM dw.fact_orders LEFT JOIN dw.fact_returns USING(order_line_key))-(SELECT sum(revenue) FROM governance.v_order_line_economics))>.02 THEN 1 ELSE 0 END,clock_timestamp();
SELECT COALESCE(sum(failures),0) INTO v_fail FROM audit.test_result WHERE run_id=v_run;
IF v_fail>0 THEN UPDATE audit.etl_run SET status='FAIL',completed_at=clock_timestamp(),message=v_fail||' test failures' WHERE run_id=v_run; RAISE EXCEPTION 'Warehouse tests failed: % failing rows/checks. Inspect audit.test_result.',v_fail; ELSE UPDATE audit.etl_run SET status='PASS',completed_at=clock_timestamp(),message='All SQL controls passed' WHERE run_id=v_run; END IF;
END $$;
TABLE audit.test_result;
