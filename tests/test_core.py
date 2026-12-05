import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import safe_eval  # noqa: E402
from step1_load import clean, load_csv  # noqa: E402
from step2_profile import auto_charts, column_kinds, profile  # noqa: E402
from step3_ask import ask  # noqa: E402

DIST = ROOT / "sample_data/SAMPLE_odisha_district_results.csv"
SHOP = ROOT / "sample_data/SAMPLE_small_shop_sales.csv"


def test_load_samples():
    df, rep = load_csv(DIST)
    assert len(df) == 60 and "pass_rate_pct" in df.columns
    shop, rep2 = load_csv(SHOP)
    assert "date" in rep2["to_date"] and pd.api.types.is_datetime64_any_dtype(shop["date"])


def test_clean_messy():
    raw = pd.DataFrame({"Student Name": ["A", "B", None], "Marks %": ["85%", "1,200", None], "Fee (Rs)": ["Rs 50", "₹70", None]})
    df, rep = clean(raw)
    assert list(df.columns) == ["student_name", "marks", "fee_rs"]
    assert df["marks"].tolist() == [85, 1200]
    assert df["fee_rs"].tolist() == [50, 70]
    assert rep["rows_dropped"] == 1


def test_profile_and_charts():
    for path in (DIST, SHOP):
        df, _ = load_csv(path)
        p = profile(df)
        assert p["rows"] == len(df)
        charts = auto_charts(df)
        assert 2 <= len(charts) <= 4
    df, _ = load_csv(DIST)
    assert column_kinds(df)["years"] == ["year"]


@pytest.mark.parametrize("code", [
    "__import__('os').system('ls')",
    "df.__class__",
    "open('x')",
    "df.to_csv('x.csv')",
    "pd.read_csv('x')",
    "df.query('a > 1')",
    "df.apply(lambda r: r)",
    "pd.io.common",
])
def test_blocked(code):
    df, _ = load_csv(DIST)
    with pytest.raises(safe_eval.UnsafeCode):
        safe_eval.run(code, df)


def test_allowed():
    df, _ = load_csv(DIST)
    r = safe_eval.run("df[df['year'] == 2025].sort_values('pass_rate_pct', ascending=False).head(1)", df)
    assert len(r) == 1
    t = safe_eval.to_frame(df.groupby("year")["pass_rate_pct"].mean())
    assert list(t.columns) == ["year", "pass_rate_pct"]


def fake_llm_factory(first_code, second_code=None):
    calls = {"n": 0}

    def llm(prompt, json_mode):
        if json_mode:
            calls["n"] += 1
            code = first_code if calls["n"] == 1 or second_code is None else second_code
            return json.dumps({"can_answer": True, "code": code, "chart": "bar", "x": "district", "y": "pass_rate_pct", "reason": "x"})
        assert "RESULT" in prompt
        return "Sabuthu besi pass rate achhi."

    return llm, calls


def test_ask_happy_path():
    df, _ = load_csv(DIST)
    llm, _ = fake_llm_factory("df[df['year'] == 2025].sort_values('pass_rate_pct', ascending=False).head(1)[['district', 'pass_rate_pct']]")
    a = ask(df, "Kau district ra pass rate sabuthu besi?", llm)
    assert a.ok and a.attempts == 1 and len(a.table) == 1 and a.chart == "bar"


def test_ask_retry_on_bad_code():
    df, _ = load_csv(DIST)
    llm, calls = fake_llm_factory("df['no_such_col'].max()", "df['pass_rate_pct'].max()")
    a = ask(df, "max?", llm)
    assert a.ok and a.attempts == 2 and calls["n"] == 2
    assert a.chart == "none"  # x/y not in the 1x1 result


def test_ask_unsafe_never_runs():
    df, _ = load_csv(DIST)
    llm, _ = fake_llm_factory("__import__('os').system('echo hacked')")
    a = ask(df, "x", llm)
    assert not a.ok
