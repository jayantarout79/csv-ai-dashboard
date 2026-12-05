# CSV -> AI Dashboard  (Odisha Meets AI · Build Live #005)
# Run:  streamlit run app.py
from pathlib import Path

import plotly.express as px
import streamlit as st


def full(fn, *args, **kwargs):
    """Full-width element that works on old and new Streamlit."""
    try:
        return fn(*args, width="stretch", **kwargs)
    except (TypeError, st.errors.StreamlitAPIException):
        return fn(*args, use_container_width=True, **kwargs)

import config
import gemini_client
from step1_load import load_csv
from step2_profile import ORANGE, TEAL, auto_charts, profile
from step3_ask import ask

SAMPLES = {
    "SAMPLE · Odisha district results (made-up)": (
        "sample_data/SAMPLE_odisha_district_results.csv",
        ["Kau district ra pass rate sabuthu besi?", "2024 ru 2025 re kau 5 ta district sabuthu besi improve kale?", "Girls au boys pass rate average kete?"],
    ),
    "SAMPLE · Small shop sales (made-up)": (
        "sample_data/SAMPLE_small_shop_sales.csv",
        ["Kau item ru sabuthu besi revenue asila?", "Weekend au weekday sales kete?", "UPI re kete percent payment asichi?"],
    ),
}

st.set_page_config(page_title="CSV to AI Dashboard · Odisha Meets AI", page_icon="📊", layout="wide")

st.markdown(
    f"""<style>
    .block-container {{padding-top: 1.6rem; max-width: 1300px;}}
    .brand {{font-weight:800; letter-spacing:.18em; font-size:.85rem; color:{ORANGE};}}
    .hero {{font-size:2.3rem; font-weight:800; line-height:1.1; margin:.2rem 0 .3rem 0;}}
    .hero span {{color:{ORANGE};}}
    .sub {{opacity:.75; margin-bottom:.4rem;}}
    .sample {{display:inline-block; background:#7c2d12; color:#fed7aa; border:1px solid {ORANGE};
              padding:.15rem .6rem; border-radius:999px; font-weight:700; font-size:.8rem; letter-spacing:.08em;}}
    .chip {{display:inline-block; background:rgba(20,184,166,.15); color:{TEAL}; border:1px solid {TEAL};
            padding:.1rem .55rem; border-radius:999px; font-weight:700; font-size:.75rem; letter-spacing:.06em;}}
    .answer {{background:rgba(247,147,30,.08); border-left:5px solid {ORANGE}; padding:1rem 1.2rem;
              border-radius:10px; font-size:1.2rem; margin:.6rem 0;}}
    div[data-testid="stMetricValue"] {{color:{ORANGE};}}
    </style>""",
    unsafe_allow_html=True,
)

# ---------------- sidebar: pick data ----------------
with st.sidebar:
    st.markdown('<div class="brand">ODISHA MEETS AI</div>', unsafe_allow_html=True)
    st.subheader("1. Data dia")
    up = st.file_uploader("CSV upload kara", type=["csv"], help=f"Max {config.MAX_UPLOAD_MB} MB")
    choice = st.selectbox("Na thile sample data nia", ["—"] + list(SAMPLES))
    reel_mode = st.toggle("Reel mode (bada lekha)", value=False)

if reel_mode:
    st.markdown(
        "<style>html, body, [class*='css'] {font-size:19px;} .hero{font-size:2.9rem;} .answer{font-size:1.45rem;}</style>",
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def _load_path(path: str):
    return load_csv(path)


@st.cache_data(show_spinner=False)
def _load_bytes(name: str, data: bytes):
    import io

    return load_csv(io.BytesIO(data))


df, report, source_name, examples, is_sample = None, None, None, [], False
try:
    if up is not None:
        if up.size > config.MAX_UPLOAD_MB * 1024 * 1024:
            st.error(f"File {config.MAX_UPLOAD_MB} MB ru bada.")
            st.stop()
        df, report = _load_bytes(up.name, up.getvalue())
        source_name = up.name
        is_sample = "sample" in up.name.lower()
    elif choice != "—":
        path, examples = SAMPLES[choice]
        df, report = _load_path(str(Path(__file__).parent / path))
        source_name, is_sample = choice, True
except Exception as e:
    st.error(f"CSV padhi parili nahin: {e}")
    st.stop()

# ---------------- header ----------------
st.markdown('<div class="brand">ODISHA MEETS AI · BUILD LIVE #005</div>', unsafe_allow_html=True)
st.markdown('<div class="hero">CSV → <span>AI Dashboard</span></div>', unsafe_allow_html=True)
st.markdown('<div class="sub">File dia, chart dekha, prashna pachara. Uttar tuma data ru, anumana ru nuhen.</div>', unsafe_allow_html=True)

if df is None:
    st.info("Left side re CSV upload kara, na hele gote SAMPLE data bachha.")
    st.stop()

if is_sample:
    st.markdown('<span class="sample">SAMPLE DATA · made-up numbers for demo</span>', unsafe_allow_html=True)
st.caption(f"Source: {source_name}")

# ---------------- KPIs ----------------
p = profile(df)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Rows", f"{p['rows']:,}")
c2.metric("Columns", p["columns"])
c3.metric("Number columns", p["numeric_columns"])
c4.metric("Missing cells", p["missing_cells"])

with st.expander("Data preview + cleaning report"):
    full(st.dataframe, df.head(50), hide_index=True)
    r = report or {}
    st.write(
        f"Renamed columns: {len(r.get('renamed', {}))} · Text → number: {', '.join(r.get('to_number', [])) or 'none'} · "
        f"Text → date: {', '.join(r.get('to_date', [])) or 'none'} · Empty rows dropped: {r.get('rows_dropped', 0)}"
    )

# ---------------- auto charts ----------------
st.subheader("2. Auto charts")
charts = auto_charts(df)
if not charts:
    st.caption("Ei data re chart pain number column nahin.")
for i in range(0, len(charts), 2):
    cols = st.columns(2)
    for col, (title, fig) in zip(cols, charts[i:i + 2]):
        with col:
            full(st.plotly_chart, fig, key=f"auto_{i}_{title}")

# ---------------- ask ----------------
st.subheader("3. Data ku prashna pachara")
if not gemini_client.has_key():
    st.warning("GEMINI_API_KEY set hoini. .env file re key dia (README dekha). Charts kaama karuchi, prashna pain key darkar.")

if "history" not in st.session_state:
    st.session_state.history = []
if "q" not in st.session_state:
    st.session_state.q = ""

if examples:
    ex_cols = st.columns(len(examples))
    for col, ex in zip(ex_cols, examples):
        if full(col.button, ex):
            st.session_state.q = ex

with st.form("ask_form", clear_on_submit=False):
    q = st.text_input("Prashna", key="q", placeholder="Kau district ra pass rate sabuthu besi?")
    go = st.form_submit_button("Ask AI", type="primary")

if go and q.strip():
    if not gemini_client.has_key():
        st.error("Key nahin, tenu AI ku pacharibaku parilu nahin.")
    else:
        with st.spinner("AI tuma data padhuchi..."):
            try:
                ans = ask(df, q, gemini_client.gemini_llm)
            except Exception as e:
                st.error(f"AI call fail hela: {e}")
                ans = None
        if ans:
            st.session_state.history.insert(0, ans)

for n, ans in enumerate(st.session_state.history):
    st.markdown(f"**Q: {ans.question}**")
    if not ans.ok:
        st.warning(ans.text)
        continue
    st.markdown('<span class="chip">FROM YOUR DATA</span>', unsafe_allow_html=True)
    st.markdown(f'<div class="answer">{ans.text}</div>', unsafe_allow_html=True)
    left, right = st.columns([1, 1])
    with left:
        full(st.dataframe, ans.table.head(100), hide_index=True)
    with right:
        if ans.chart in ("bar", "line") and len(ans.table) > 1:
            fn = px.bar if ans.chart == "bar" else px.line
            fig = fn(ans.table.head(30), x=ans.x, y=ans.y, color_discrete_sequence=[ORANGE])
            fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=320, margin=dict(l=10, r=10, t=10, b=10))
            full(st.plotly_chart, fig, key=f"ans_{n}")
    with st.expander("Proof: AI lekhila ei pandas code (aame ehaku tuma data upare chalaili)"):
        st.code(ans.code, language="python")
    st.divider()

st.caption("Built live at Odisha Meets AI Build Live #005 · odishameetsai.com/build-club")
