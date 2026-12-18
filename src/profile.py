"""Describe a table's schema for prompts and rule-based matching."""
import pandas as pd


def column_kinds(df):
    kinds = {"numeric": [], "date": [], "category": []}
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_datetime64_any_dtype(s):
            kinds["date"].append(c)
        elif pd.api.types.is_numeric_dtype(s):
            kinds["numeric"].append(c)
        else:
            kinds["category"].append(c)
    return kinds


def schema_text(df, table="data", samples=3):
    lines = [f"Table `{table}` ({len(df)} rows) with columns:"]
    for c in df.columns:
        ex = ", ".join(map(str, df[c].dropna().unique()[:samples]))
        lines.append(f"- {c} ({df[c].dtype}); e.g. {ex}")
    return "\n".join(lines)
