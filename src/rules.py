"""Rule-based question -> SQL fallback. Handles common patterns only."""
import re
from src.profile import column_kinds

AGGS = [("average", "AVG"), ("avg", "AVG"), ("mean", "AVG"), ("total", "SUM"), ("sum", "SUM"),
        ("maximum", "MAX"), ("max", "MAX"), ("minimum", "MIN"), ("min", "MIN")]


def _mentioned(q, cols):
    found = [(q.find(c.lower().replace("_", " ")), c) for c in cols
             if c.lower().replace("_", " ") in q]
    return [c for _, c in sorted(found)]


def rule_sql(question, df, table="data"):
    """Return SQL string or None if no rule matches."""
    q = question.lower().replace("_", " ")
    k = column_kinds(df)
    nums, cats, dates = (_mentioned(q, k[x]) for x in ("numeric", "category", "date"))
    agg = next((a for w, a in AGGS if re.search(rf"\b{w}\b", q)), None)
    top = re.search(r"\b(top|highest|best|bottom|lowest|worst)\s*(\d+)?", q)
    n = int(top.group(2)) if top and top.group(2) else 5
    desc = "ASC" if top and top.group(1) in ("bottom", "lowest", "worst") else "DESC"

    dates = dates or k["date"][:1]  # default to the table's date column
    if re.search(r"\b(trend|over time|monthly|per month|by month)\b", q) and dates and (nums or "count" in q):
        d = dates[0]
        val = f"{agg or 'SUM'}({nums[0]})" if nums else "COUNT(*)"
        return f"SELECT strftime(date_trunc('month', {d}), '%Y-%m') AS month, {val} AS value FROM {table} GROUP BY 1 ORDER BY 1"
    if cats and nums and (top or agg):
        a = agg or "SUM"
        lim = f" LIMIT {n}" if top else ""
        return f"SELECT {cats[0]}, {a}({nums[0]}) AS value FROM {table} GROUP BY {cats[0]} ORDER BY value {desc}{lim}"
    if cats and re.search(r"\b(count|how many|number of)\b", q):
        return f"SELECT {cats[0]}, COUNT(*) AS value FROM {table} GROUP BY {cats[0]} ORDER BY value DESC"
    if nums and agg:
        return f"SELECT {agg}({nums[0]}) AS value FROM {table}"
    if re.search(r"\b(how many rows|row count|number of rows)\b", q):
        return f"SELECT COUNT(*) AS value FROM {table}"
    return None
