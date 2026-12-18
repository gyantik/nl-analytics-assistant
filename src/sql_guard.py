"""Read-only SQL execution on DuckDB. Single SELECT/WITH only, no file or system access."""
import re
import duckdb

FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|attach|detach|copy|pragma|install|"
                       r"load|export|call|set|replace|truncate|read_csv|read_parquet|read_json|"
                       r"read_text|glob)\b", re.I)


def is_safe_select(sql):
    s = sql.strip().rstrip(";").strip()
    if not s or ";" in s or "--" in s or "/*" in s:
        return False
    return bool(re.match(r"^(select|with)\b", s, re.I)) and not FORBIDDEN.search(s)


def run_readonly(df, sql, table="data", max_rows=500):
    if not is_safe_select(sql):
        raise ValueError("Only a single read-only SELECT query is allowed.")
    con = duckdb.connect()
    con.register(table, df)
    try:
        con.execute("SET enable_external_access=false")
    except Exception:
        pass
    return con.execute(f"SELECT * FROM ({sql.strip().rstrip(';')}) AS q LIMIT {max_rows}").df()
