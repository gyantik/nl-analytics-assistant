# Natural-Language Analytics Assistant

A Streamlit app where you ask questions about a CSV in plain English. An LLM (Gemini) writes the SQL,
which is validated and executed read-only on DuckDB. If the AI path fails, a rule-based fallback answers
common questions, so the app never depends on the API being available.

## Safety design
- Only a single `SELECT`/`WITH` statement is allowed; comments, `;`, DDL/DML, file readers and
  external access are blocked (`src/sql_guard.py`).
- Results are capped at 500 rows. LLM output is checked before it ever reaches the database.
- The summary prompt uses only the returned rows, with no advice and no invented numbers.
- If SQL generation, validation or summarisation fails, the app falls back to rules (`src/rules.py`).

## Run
```
pip install -r requirements.txt
pytest
streamlit run app.py
```
Optional: copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Without a key the rule-based path is used.
`data/sample_sales.csv` is SYNTHETIC sample data.

## Example questions (rule-based path)
`top 3 region by revenue`, `average units by product`, `monthly revenue trend`, `how many rows`

## Limitations
- The keyword guard is conservative: it can reject valid queries that use words such as `replace`.
- Rules cover only a few question patterns; complex questions need the Gemini path.
- Column matching relies on column names appearing in the question.
- Single-table only. Not a substitute for database-level read-only permissions in production.
