"""Question -> validated SQL -> result -> summary, with rule-based fallback at each step."""
from src import llm
from src.profile import schema_text
from src.rules import rule_sql
from src.sql_guard import is_safe_select, run_readonly


def rule_summary(question, result):
    if result.empty:
        return "The query ran but returned no rows."
    if result.shape == (1, 1):
        return f"The answer is {result.iat[0, 0]:,.2f}." if isinstance(result.iat[0, 0], (int, float)) else f"The answer is {result.iat[0, 0]}."
    first = result.iloc[0]
    return f"The result has {len(result)} rows. The first row is: " + ", ".join(f"{c} = {round(v, 2) if isinstance(v, float) else v}" for c, v in first.items()) + "."


def answer(question, df, sql_fn=llm.generate_sql, summary_fn=llm.summarize, table="data"):
    notes, sql, source = [], None, "Gemini"
    try:
        sql = sql_fn(question, schema_text(df, table))
        if not is_safe_select(sql):
            raise ValueError("generated SQL failed the read-only check")
        result = run_readonly(df, sql, table)
    except Exception as e:
        notes.append(f"AI path unavailable ({type(e).__name__}: {e}). Used rule-based fallback.")
        source, sql = "rule-based fallback", rule_sql(question, df, table)
        if sql is None:
            return {"ok": False, "sql": None, "result": None, "summary": None, "source": source,
                    "notes": notes + ["Could not understand this question without the AI path. "
                                      "Try: 'top 3 region by revenue', 'average units by product', 'monthly revenue trend'."]}
        result = run_readonly(df, sql, table)
    try:
        summary = summary_fn(question, result) if source == "Gemini" else rule_summary(question, result)
    except Exception:
        summary = rule_summary(question, result)
        notes.append("Summary written by rules (AI summary unavailable).")
    return {"ok": True, "sql": sql, "result": result, "summary": summary, "source": source, "notes": notes}
