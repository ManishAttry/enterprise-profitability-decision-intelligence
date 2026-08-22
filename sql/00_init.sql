\set ON_ERROR_STOP on
BEGIN;
DROP SCHEMA IF EXISTS governance CASCADE;
DROP SCHEMA IF EXISTS mart CASCADE;
DROP SCHEMA IF EXISTS dw CASCADE;
DROP SCHEMA IF EXISTS clean CASCADE;
DROP SCHEMA IF EXISTS raw CASCADE;
DROP SCHEMA IF EXISTS audit CASCADE;
CREATE SCHEMA raw;
CREATE SCHEMA clean;
CREATE SCHEMA dw;
CREATE SCHEMA mart;
CREATE SCHEMA governance;
CREATE SCHEMA audit;
CREATE TABLE audit.etl_run (
  run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  completed_at timestamptz,
  source_directory text NOT NULL,
  status text NOT NULL CHECK (status IN ('RUNNING','PASS','FAIL')),
  message text
);
CREATE TABLE audit.test_result (
  run_id bigint NOT NULL REFERENCES audit.etl_run(run_id),
  test_name text NOT NULL,
  test_type text NOT NULL CHECK (test_type IN ('structural','business','freshness','reconciliation')),
  failures bigint NOT NULL CHECK (failures >= 0),
  tested_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  PRIMARY KEY (run_id, test_name)
);
COMMIT;
