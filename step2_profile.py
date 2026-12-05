# Step 2: understand the data and make charts automatically.
import pandas as pd
import plotly.express as px

ORANGE = "#F7931E"
TEAL = "#14B8A6"
PALETTE = [ORANGE, TEAL, "#60A5FA", "#F472B6", "#A3E635", "#FBBF24"]


def column_kinds(df: pd.DataFrame) -> dict:
    numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])]
    dates = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])]
    text = [c for c in df.columns if c not in numeric and c not in dates]
    # A "category" = text column with a manageable number of unique values.
    categories = [c for c in text if 1 < df[c].nunique() <= max(40, int(len(df) * 0.5))]
    # Year-like numeric columns (2019, 2020...) behave like categories / time.
    years = [c for c in numeric if "year" in c and df[c].dropna().between(1900, 2100).all()]
    numeric = [c for c in numeric if c not in years]
    return {"numeric": numeric, "dates": dates, "categories": categories, "years": years, "text": text}


def profile(df: pd.DataFrame) -> dict:
    k = column_kinds(df)
    return {
        "rows": len(df),
        "columns": df.shape[1],
        "numeric_columns": len(k["numeric"]),
        "missing_cells": int(df.isna().sum().sum()),
        "kinds": k,
    }


def _style(fig, title):
    fig.update_layout(
        title=title,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(size=14),
        margin=dict(l=10, r=10, t=50, b=10),
        legend_title_text="",
        height=360,
    )
    return fig


def _pretty(c: str) -> str:
    return c.replace("_", " ").title().replace(" Pct", " %")


def auto_charts(df: pd.DataFrame, max_charts: int = 4):
    """Return a list of (title, plotly_figure). Picks charts from the column types."""
    k = column_kinds(df)
    num, cats, dates, years = k["numeric"], k["categories"], k["dates"], k["years"]
    charts = []
    main = num[-1] if num else None
    # Prefer a column that looks like a rate / revenue / total as the main number.
    for pref in ("rate", "pct", "percent", "revenue", "sales", "amount", "total", "marks", "score"):
        hit = [c for c in num if pref in c]
        if hit:
            main = hit[0]
            break

    if cats and main:
        cat = cats[0]
        g = df.groupby(cat, dropna=True)[main].mean().sort_values(ascending=False).head(15).reset_index()
        fig = px.bar(g, x=cat, y=main, color_discrete_sequence=[ORANGE])
        charts.append((f"Average {_pretty(main)} by {_pretty(cat)} (top 15)", fig))

    time_col = dates[0] if dates else (years[0] if years else None)
    if time_col and main:
        if time_col in dates:
            g = df.set_index(time_col)[main].resample("W" if df[time_col].nunique() > 60 else "D").sum().reset_index()
            title = f"{_pretty(main)} over time"
        else:
            g = df.groupby(time_col)[main].mean().reset_index()
            g[time_col] = g[time_col].astype(int).astype(str)  # 2024, 2025 (not 2,024.5)
            title = f"Average {_pretty(main)} by {_pretty(time_col)}"
        fig = px.line(g, x=time_col, y=main, markers=True, color_discrete_sequence=[TEAL])
        charts.append((title, fig))

    if main:
        fig = px.histogram(df, x=main, nbins=20, color_discrete_sequence=[TEAL])
        charts.append((f"How {_pretty(main)} is spread", fig))

    if len(cats) > 1 or (cats and not num):
        cat = cats[1] if len(cats) > 1 else cats[0]
        g = df[cat].value_counts().head(10).rename_axis(cat).reset_index(name="count")
        fig = px.pie(g, names=cat, values="count", hole=0.5, color_discrete_sequence=PALETTE)
        charts.append((f"Share by {_pretty(cat)}", fig))
    elif len(num) >= 2:
        other = [c for c in num if c != main][0]
        fig = px.scatter(df, x=other, y=main, hover_name=cats[0] if cats else None, color_discrete_sequence=[ORANGE])
        charts.append((f"{_pretty(other)} vs {_pretty(main)}", fig))

    out = []
    for t, f in charts[:max_charts]:
        f.update_xaxes(title_text=None)
        f.update_yaxes(title_text=None)
        out.append((t, _style(f, t)))
    return out
