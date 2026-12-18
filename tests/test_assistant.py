import pandas as pd
import pytest
from src.assistant import answer
from src.rules import rule_sql
from src.sql_guard import is_safe_select, run_readonly

DF = pd.DataFrame({"order_date": pd.to_datetime(["2025-01-05", "2025-01-20", "2025-02-03", "2025-02-10"]),
                   "region": ["N", "S", "N", "S"], "units": [1, 2, 3, 4], "revenue": [10.0, 20.0, 30.0, 40.0]})


def boom(*a, **k):
    raise RuntimeError("no key")


@pytest.mark.parametrize("sql", ["DROP TABLE data", "select 1; select 2", "delete from data",
                                 "select * from read_csv('x')", "select 1 -- hi", ""])
def test_guard_blocks(sql):
    assert not is_safe_select(sql)


def test_guard_allows_and_limits():
    assert is_safe_select("SELECT * FROM data")
    assert len(run_readonly(DF, "select * from data", max_rows=2)) == 2


def test_rules_top_and_agg():
    assert rule_sql("top 1 region by revenue", DF) is not None
    out = answer("top 1 region by revenue", DF, sql_fn=boom)
    assert out["source"] == "rule-based fallback" and out["result"].iloc[0, 0] == "S"


def test_rules_trend_and_total():
    assert len(answer("monthly revenue trend", DF, sql_fn=boom)["result"]) == 2
    assert answer("total units", DF, sql_fn=boom)["result"].iat[0, 0] == 10


def test_unsafe_llm_sql_falls_back():
    out = answer("top region by revenue", DF, sql_fn=lambda q, s: "DROP TABLE data")
    assert out["ok"] and out["source"] == "rule-based fallback"


def test_llm_path_used_when_safe():
    out = answer("anything", DF, sql_fn=lambda q, s: "SELECT SUM(revenue) AS value FROM data",
                 summary_fn=lambda q, r: "Revenue is 100.")
    assert out["source"] == "Gemini" and out["summary"] == "Revenue is 100."


def test_unknown_question_graceful():
    assert answer("what is the meaning of life", DF, sql_fn=boom)["ok"] is False
