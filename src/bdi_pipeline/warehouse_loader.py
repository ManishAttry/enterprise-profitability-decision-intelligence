"""Reusable PostgreSQL CSV loader/orchestrator for the governed warehouse."""
from __future__ import annotations
import argparse
import csv
import os
from pathlib import Path

TABLES = ("transactions","customers","products","channels","product_costs","returns","marketing","budgets","inventory","service")
SCRIPTS = ("00_init.sql","01_raw_tables.sql","02_clean.sql","03_warehouse.sql","04_governed_analytics.sql","05_tests.sql")

def split_sql(text: str) -> list[str]:
    """Split ordinary scripts while preserving PostgreSQL dollar-quoted DO blocks."""
    out, buf, in_dollar = [], [], False
    for line in text.splitlines():
        if line.lstrip().startswith("\\"): continue
        if "$$" in line: in_dollar = not in_dollar
        buf.append(line)
        if not in_dollar and line.rstrip().endswith(";"):
            out.append("\n".join(buf)); buf=[]
    if "\n".join(buf).strip(): out.append("\n".join(buf))
    return out

def run(data_dir: Path, sql_dir: Path, dsn: str) -> None:
    try: import psycopg
    except ImportError as exc: raise SystemExit("Install PostgreSQL driver: python -m pip install 'psycopg[binary]>=3.1,<4'") from exc
    missing=[str(data_dir/f"{t}.csv") for t in TABLES if not (data_dir/f"{t}.csv").exists()]
    if missing: raise FileNotFoundError("Missing pipeline outputs: "+", ".join(missing))
    with psycopg.connect(dsn, autocommit=True) as conn:
        for name in SCRIPTS[:2]:
            for statement in split_sql((sql_dir/name).read_text(encoding="utf-8")): conn.execute(statement)
        run_id=conn.execute("INSERT INTO audit.etl_run(source_directory,status) VALUES (%s,'RUNNING') RETURNING run_id",(str(data_dir.resolve()),)).fetchone()[0]
        try:
            with conn.transaction():
                for table in TABLES:
                    path=data_dir/f"{table}.csv"
                    with path.open("r",encoding="utf-8-sig",newline="") as fh:
                        header=next(csv.reader(fh)); fh.seek(0)
                        cols=", ".join('"'+c.replace('"','""')+'"' for c in header)
                        with conn.cursor().copy(f'COPY raw.{table} ({cols}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)') as copy: copy.write(fh.read())
            for name in SCRIPTS[2:]:
                for statement in split_sql((sql_dir/name).read_text(encoding="utf-8")): conn.execute(statement)
        except Exception as exc:
            conn.execute("UPDATE audit.etl_run SET status='FAIL',completed_at=clock_timestamp(),message=%s WHERE run_id=%s",(str(exc)[:1000],run_id)); raise
    print(f"Warehouse load {run_id} passed from {data_dir}")

def main() -> None:
    p=argparse.ArgumentParser(); p.add_argument("--data-dir",default="data/processed"); p.add_argument("--sql-dir",default="sql"); p.add_argument("--dsn",default=os.getenv("BDI_PG_DSN","postgresql://postgres:postgres@localhost:5432/bdi")); a=p.parse_args(); run(Path(a.data_dir),Path(a.sql_dir),a.dsn)
if __name__=="__main__": main()
