# Step 3: ask a question in plain English or Odia -> AI writes pandas code -> we run it -> AI explains.
# The numbers in the answer always come from running code on YOUR data, never from the AI's memory.
import json
from dataclasses import dataclass, field

import pandas as pd

import config
import safe_eval

CODE_PROMPT = """You are a careful data analyst. A pandas DataFrame named `df` is loaded.

COLUMNS (name: type):
{schema}

FIRST {n} ROWS:
{sample}

Total rows: {rows}

QUESTION (may be English, Hindi or Odia written in English letters):
{question}

Write ONE pandas expression that answers the question using `df` (and `pd` if needed).
Rules:
- One expression only. No imports, no assignments, no lambda, no .apply, no .query, no .eval, no printing.
- Use only the columns listed above, spelled exactly.
- For "highest/lowest/top" questions, return the matching rows (sort_values + head), not only a number.
- Keep useful columns in the result so a person can check it.
- If the question cannot be answered from these columns, set "can_answer": false.
{error_hint}
Return JSON only:
{{"can_answer": true, "code": "<pandas expression>", "chart": "bar" | "line" | "none", "x": "<column in the result or null>", "y": "<column in the result or null>", "reason": "<one short line>"}}"""

ANSWER_PROMPT = """QUESTION: {question}

RESULT (computed with pandas from the user's own data; {nrows} rows, first {shown} shown):
{result}

Write the answer in 1-3 short sentences.
- Reply in the same language and style as the question (Odia in English letters -> reply in Odia in English letters, simple words).
- Use ONLY the numbers and names in RESULT. Do not guess, round sensibly, never invent.
- If RESULT is empty, say no matching data was found."""


@dataclass
class Answer:
    question: str
    ok: bool
    text: str
    code: str = ""
    table: pd.DataFrame = field(default_factory=pd.DataFrame)
    chart: str = "none"
    x: str | None = None
    y: str | None = None
    attempts: int = 0


def _schema(df: pd.DataFrame) -> str:
    lines = []
    for c in df.columns:
        s = df[c]
        extra = ""
        if not pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_datetime64_any_dtype(s):
            vals = s.dropna().astype(str).unique()[:8]
            extra = f" e.g. {', '.join(vals)}"
        lines.append(f"- {c}: {s.dtype}{extra}")
    return "\n".join(lines)


def _parse_json(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        t = t.strip("`")
        t = t[t.find("{"):]
    start, end = t.find("{"), t.rfind("}")
    return json.loads(t[start:end + 1])


def ask(df: pd.DataFrame, question: str, llm) -> Answer:
    """llm(prompt: str, json_mode: bool) -> str"""
    question = question.strip()
    error_hint = ""
    last_err = ""
    for attempt in (1, 2):  # one retry: we show the AI its own error
        prompt = CODE_PROMPT.format(
            schema=_schema(df),
            n=config.SAMPLE_ROWS_IN_PROMPT,
            sample=df.head(config.SAMPLE_ROWS_IN_PROMPT).to_csv(index=False),
            rows=len(df),
            question=question,
            error_hint=error_hint,
        )
        try:
            plan = _parse_json(llm(prompt, True))
        except Exception as e:  # bad JSON from the model
            last_err = f"JSON parse: {e}"
            error_hint = "\nYour last reply was not valid JSON. Return JSON only."
            continue
        if not plan.get("can_answer", True):
            return Answer(question, False, "Ei prashna ra uttar ei data re nahin. " + str(plan.get("reason", "")), attempts=attempt)
        code = str(plan.get("code", ""))
        try:
            result = safe_eval.run(code, df)
        except Exception as e:
            last_err = str(e)
            error_hint = f"\nYour previous code `{code}` failed with: {last_err}. Fix it."
            continue
        table = safe_eval.to_frame(result)
        shown = min(len(table), config.MAX_RESULT_ROWS_IN_PROMPT)
        text = llm(
            ANSWER_PROMPT.format(question=question, nrows=len(table), shown=shown, result=table.head(shown).to_csv(index=False)),
            False,
        ).strip()
        chart = plan.get("chart") or "none"
        x, y = plan.get("x"), plan.get("y")
        if chart != "none" and (x not in table.columns or y not in table.columns):
            chart = "none"
        return Answer(question, True, text, code, table, chart, x, y, attempt)
    return Answer(question, False, f"AI code chalila nahin ({last_err}). Prashna ta au sahaja kari pachara.", attempts=2)
