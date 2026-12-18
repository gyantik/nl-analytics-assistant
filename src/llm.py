"""Gemini calls with controlled prompts. Raise on any problem so callers can fall back."""
import os
import re

SQL_PROMPT = """You write DuckDB SQL. {schema}

Rules: return ONE read-only SELECT statement only. No comments, no explanation, no markdown.
Use only the table and columns above. Add LIMIT 100 unless the question asks for an aggregate.

Question: {question}"""

SUMMARY_PROMPT = """Using ONLY the data below, answer the question in at most 60 words of plain business English.
Do not invent numbers. Do not give advice.

Question: {question}
Result rows (up to 20):
{rows}"""


def _client():
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY not set")
    from google import genai
    return genai.Client(api_key=key)


def _generate(prompt):
    resp = _client().models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), contents=prompt)
    if not resp.text or not resp.text.strip():
        raise RuntimeError("Empty response")
    return resp.text.strip()


def clean_sql(text):
    text = re.sub(r"^```(?:sql)?\s*|\s*```$", "", text.strip(), flags=re.I)
    return text.strip()


def generate_sql(question, schema):
    return clean_sql(_generate(SQL_PROMPT.format(schema=schema, question=question)))


def summarize(question, result):
    return _generate(SUMMARY_PROMPT.format(question=question, rows=result.head(20).to_string(index=False)))
