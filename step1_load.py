# Step 1: read any CSV and clean it so pandas can work with it.
import io
import re

import pandas as pd


def _clean_name(name) -> str:
    n = re.sub(r"[^0-9a-zA-Z]+", "_", str(name).strip()).strip("_").lower()
    return n or "column"


def _read_bytes(src) -> bytes:
    if hasattr(src, "getvalue"):
        return src.getvalue()
    if hasattr(src, "read"):
        return src.read()
    with open(src, "rb") as f:
        return f.read()


def load_csv(src):
    """Return (clean_df, report). src = file path or an uploaded file."""
    raw = _read_bytes(src)
    text = None
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    df = pd.read_csv(io.StringIO(text), sep=None, engine="python")  # sep=None: works for , ; and tabs
    return clean(df)


def clean(df: pd.DataFrame):
    report = {"renamed": {}, "to_number": [], "to_date": [], "rows_dropped": 0}
    df = df.copy()

    # 1) Column names: lower_case_with_underscores, no duplicates.
    new_cols, seen = [], {}
    for c in df.columns:
        n = _clean_name(c)
        if n in seen:
            seen[n] += 1
            n = f"{n}_{seen[n]}"
        else:
            seen[n] = 0
        if n != c:
            report["renamed"][str(c)] = n
        new_cols.append(n)
    df.columns = new_cols

    # 2) Drop fully empty rows and columns.
    before = len(df)
    df = df.dropna(how="all").dropna(axis=1, how="all")
    report["rows_dropped"] = before - len(df)

    # 3) Text that is really numbers ("85%", "1,200", "Rs 50") -> numbers. Text that is dates -> dates.
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]) or pd.api.types.is_datetime64_any_dtype(df[c]):
            continue
        present = df[c].notna()
        if present.sum() == 0:
            continue
        s = df[c].astype(str).str.strip()
        num = pd.to_numeric(s.str.replace(r"(?i)rs\.?|inr|[,%₹\s]", "", regex=True), errors="coerce")
        if num[present].notna().mean() >= 0.9:
            df[c] = num.where(present)
            report["to_number"].append(c)
            continue
        if re.search(r"date|month|day|time|period", c):
            dt = pd.to_datetime(s.where(present), errors="coerce", dayfirst=True, format="mixed")
            if dt[present].notna().mean() >= 0.9:
                df[c] = dt
                report["to_date"].append(c)
                continue
        df[c] = s.where(present)

    return df.reset_index(drop=True), report
