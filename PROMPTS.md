# Build it yourself: the prompts

These are the exact prompts used in **Odisha Meets AI · Build Live #005** to build this app from an empty folder with an AI coding assistant (Claude Code, Codex, Cursor, …).

Paste them **one at a time**, in order. After each one, read what the AI made and run the test command before moving on. If a step breaks, compare your file with the same file in this repo.

## Before you start
```bash
mkdir dashboard-live
cd dashboard-live
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```
Then open your AI coding tool in this folder (for example, type `claude`).

| Step | Prompt | Then run |
|---|---|---|
| Plan | Prompt 0 | — |
| Setup | Prompt 1 | `pip install -r requirements.txt`, then `cp .env.example .env` and paste your Gemini key into `.env` |
| Load + clean | Prompt 2 | Test 1 below |
| Charts | Prompt 3 | Test 2 below |
| App v1 | Prompt 4 | `streamlit run app.py` |
| Safety | Prompt 5 | Test 3 below |
| Ask the data | Prompt 6 | Test 4 below |
| App v2 | Prompt 7 | `streamlit run app.py` |
| README | Prompt 8 | push to GitHub |

Copy the sample data from this repo's `sample_data/` folder into a `sample_data/` folder in your project.

> 🔑 **Never show or commit your key.** Make `.gitignore` (Prompt 1) before you create `.env`. Check with `git init && git check-ignore .env` — it should print `.env`.

---

## Prompt 0 · MVP plan (no code yet)
````text
We are building a small app LIVE for beginners in Odisha, in this empty folder.

App: "CSV -> AI Dashboard". The user uploads any CSV. The app cleans it, shows rows/columns/missing counts and up to 4 automatic charts. Then the user types a question in English or Odia written in English letters (e.g. "Kau district ra pass rate sabuthu besi?"). Gemini writes ONE pandas expression, our code checks it is safe, runs it on the user's data, and Gemini explains the result in 1-3 sentences in the same language as the question. The numbers must come from running code on the data, never from the AI's memory.

Stack: Python 3.10+, pandas, plotly, streamlit, google-genai (model gemini-3.5-flash-lite), python-dotenv.
Files we will make, in this order: config.py, gemini_client.py, step1_load.py, step2_profile.py, safe_eval.py, step3_ask.py, app.py.

Do NOT write code yet. Give me the MVP plan: one line per file saying what it does, and the 3 biggest risks for this kind of app. Keep it short and simple, for beginners.
````

## Prompt 1 · Project setup
````text
Create the project setup files. Keep every file short with a one-line comment at the top.

1. requirements.txt: streamlit, pandas, plotly, google-genai, python-dotenv (one per line, no versions).
2. .gitignore: .env, .venv/, __pycache__/, .streamlit/secrets.toml, .DS_Store, *.pyc
3. .env.example with one line: GEMINI_API_KEY=your-key-here
4. config.py with: CHAT_MODEL = "gemini-3.5-flash-lite", SAMPLE_ROWS_IN_PROMPT = 5, MAX_RESULT_ROWS_IN_PROMPT = 30, MAX_CODE_CHARS = 600, MAX_UPLOAD_MB = 20
5. gemini_client.py:
   - load_dotenv(); read GEMINI_API_KEY from env, or from st.secrets["GEMINI_API_KEY"] if that fails (wrap in try/except).
   - has_key() -> bool
   - get_client() cached with lru_cache, returns genai.Client(api_key=key); if no key raise RuntimeError("GEMINI_API_KEY nahin. Ei folder re .env file banao: GEMINI_API_KEY=your-key")
   - gemini_llm(prompt: str, json_mode: bool = False) -> str: calls client.models.generate_content with model=config.CHAT_MODEL, temperature=0, response_mime_type "application/json" when json_mode else "text/plain"; returns resp.text or "".
   - Never print the key.
6. .streamlit/config.toml: dark theme, primaryColor "#F7931E", backgroundColor "#0B1020", secondaryBackgroundColor "#151B2E", textColor "#F5F5F5"; [server] maxUploadSize = 20; [browser] gatherUsageStats = false.

Do not create .env itself. Show me the file list when done.
````

**Check the key** (prints OK, never the key):
```bash
python -c "from gemini_client import has_key; print('Key OK' if has_key() else 'Key missing')"
```

## Prompt 2 · Step 1: load + clean any CSV
````text
Create step1_load.py.

load_csv(src) -> (df, report)
- src can be a file path or an uploaded file object (use .getvalue() if it exists, else .read(), else open the path in "rb").
- Decode bytes trying "utf-8-sig", "utf-8", then "latin-1".
- pd.read_csv(io.StringIO(text), sep=None, engine="python") so comma, semicolon and tab files all work.
- Then call clean(df) and return its result.

clean(df) -> (df, report) where report = {"renamed": {}, "to_number": [], "to_date": [], "rows_dropped": 0}
1. Column names: lower case, any non-letter/number becomes "_", strip "_" from the ends; make duplicates unique (name, name_1...). Record renames.
2. Drop rows and columns that are completely empty; record rows_dropped.
3. For each text column: strip spaces. If at least 90% of the non-empty values become numbers after removing commas, %, the rupee sign, "Rs", "INR" and spaces, convert it to numbers (add to to_number).
   Else, if the column name contains date/month/day/time/period and 90% parse with pd.to_datetime(errors="coerce", dayfirst=True, format="mixed"), convert to dates (add to to_date).
   Keep empty cells empty (NaN), never the text "nan".
4. Return df.reset_index(drop=True), report.

Short comments in simple English. No other files.
````

**Test 1:**
```bash
python -c "from step1_load import load_csv; df, r = load_csv('sample_data/SAMPLE_small_shop_sales.csv'); print(df.dtypes); print(r)"
```
Expect `date` as datetime and `to_date: ['date']` in the report.

## Prompt 3 · Step 2: profile + auto charts
````text
Create step2_profile.py using plotly.express. Colors: ORANGE = "#F7931E", TEAL = "#14B8A6".

1. column_kinds(df) -> dict with lists: numeric (number columns, not bool), dates (datetime columns), categories (text columns with 2 to max(40, half the rows) unique values), years (number columns whose name contains "year" and all values between 1900 and 2100; remove these from numeric), text (all non-number, non-date columns).
2. profile(df) -> {"rows", "columns", "numeric_columns", "missing_cells", "kinds"}.
3. auto_charts(df, max_charts=4) -> list of (title, figure):
   - main number column = first numeric column whose name contains one of: rate, pct, percent, revenue, sales, amount, total, marks, score; else the last numeric column.
   - Chart 1 (if a category and a main column): bar of the average main value per category, top 15, sorted high to low, orange.
   - Chart 2 (if a date or year column): line of main over time, teal with markers. For dates, sum per day (or per week if more than 60 dates). For years, average per year and turn the year into text so the axis shows 2024, 2025 (not 2,024.5).
   - Chart 3: histogram of main, 20 bins, teal.
   - Chart 4: if there are 2+ categories, a donut (pie with hole=0.5) of the top 10 counts of the second category; else if 2+ numeric columns, a scatter of another numeric column vs main.
   - Titles in plain words: replace "_" with spaces, Title Case, " Pct" -> " %".
   - Style every chart: template "plotly_dark", transparent backgrounds, font size 14, height 360, small margins, no axis titles.
````

**Test 2:**
```bash
python -c "from step1_load import load_csv; from step2_profile import profile, auto_charts; df,_ = load_csv('sample_data/SAMPLE_odisha_district_results.csv'); print(profile(df)); print([t for t,_ in auto_charts(df)])"
```

## Prompt 4 · App v1 (no AI yet) · milestone 1
````text
Create app.py with Streamlit (wide layout, page title "CSV to AI Dashboard · Odisha Meets AI").

Sidebar:
- small orange label "ODISHA MEETS AI", subheader "1. Data dia"
- st.file_uploader("CSV upload kara", type=["csv"])
- st.selectbox "Na thile sample data nia" with "—" plus two options that load sample_data/SAMPLE_odisha_district_results.csv and sample_data/SAMPLE_small_shop_sales.csv (labels start with "SAMPLE ·" and end with "(made-up)")
- st.toggle "Reel mode (bada lekha)" that makes all text bigger with CSS
- caption: "Puro file AI ku jae nahin: khali column name, 5 ta sample row au answer table jae."

Loading: use st.cache_data. Uploaded file wins over the sample. Reject files bigger than config.MAX_UPLOAD_MB. Show a friendly st.error if the CSV cannot be read.

Main page:
- label "ODISHA MEETS AI · BUILD LIVE #005", big title "CSV → AI Dashboard" (the words "AI Dashboard" orange), subtitle "File dia, chart dekha, prashna pachara. Uttar tuma data ru, anumana ru nuhen."
- If no data: st.info and stop.
- If the data is a sample (or the file name contains "sample"): an orange pill "SAMPLE DATA · made-up numbers for demo".
- 4 st.metric: Rows, Columns, Number columns, Missing cells (from profile()).
- expander "Data preview + cleaning report": first 50 rows + one line from the report.
- subheader "2. Auto charts": charts from auto_charts() in a 2-column grid, width="stretch", each with a unique key.
- footer caption "Built live at Odisha Meets AI Build Live #005 · odishameetsai.com/build-club".
Use width="stretch" (not use_container_width).
````

**Run:** `streamlit run app.py` → opens http://localhost:8501 (stop with Ctrl + C).

## Prompt 5 · Safety: check AI code before running it
````text
Create safe_eval.py. The AI will send us ONE pandas expression as text. We must never run it blindly.

- class UnsafeCode(ValueError)
- check(code) -> ast tree:
  - empty -> UnsafeCode("AI kichhi code dela nahin."); longer than config.MAX_CODE_CHARS -> UnsafeCode("Code bahut lamba.")
  - ast.parse(code, mode="eval"); SyntaxError -> UnsafeCode
  - walk every node. Allow only: Expression, Call, Attribute, Name, Load, Constant, Subscript, Slice, Compare, BoolOp, BinOp, UnaryOp, keyword, List, Tuple, Dict and the normal compare/bool/math operators. Anything else (Lambda, comprehensions, Import, etc.) -> UnsafeCode.
  - Names allowed: df, pd, True, False, None.
  - Block attributes that start with "_", start with "read_", or start with "to_" (except to_frame, to_list, to_dict, to_period, to_timestamp), and these: eval, query, pipe, apply, applymap, map, transform, plot, style, system, popen, open, io, options, set_option, api, util, core, compat, testing, errors, attrs, flags.
  - pd.<name> allowed only for: to_datetime, to_numeric, Timestamp, Timedelta, DateOffset, NA, cut, qcut, concat, crosstab, pivot_table, isna, notna, Grouper, NamedAgg.
- run(code, df): check it, then eval with {"__builtins__": {}} and locals {"df": df.copy(), "pd": pd}.
- to_frame(result): DataFrame -> reset_index if the index is not a plain RangeIndex; Series -> to_frame then reset_index; anything else -> DataFrame({"answer": [result]}).
Error messages short, in simple Odia written in English letters.
````

**Test 3** (the first line prints `3`, then it must stop with **UnsafeCode** — the bad code never runs):
```bash
python -c "import safe_eval as s, pandas as pd; df=pd.DataFrame({'a':[1,2]}); print(s.run('df[\"a\"].sum()', df)); s.run('__import__(\"os\").system(\"ls\")', df)"
```

## Prompt 6 · Step 3: ask the data
````text
Create step3_ask.py.

@dataclass Answer: question, ok, text, code="", table=empty DataFrame, chart="none", x=None, y=None, attempts=0

ask(df, question, llm) -> Answer, where llm(prompt: str, json_mode: bool) -> str (so we can test with a fake AI).

1. CODE prompt (json_mode=True) gives the AI: each column as "name: dtype" (for text columns add up to 8 example values), the first config.SAMPLE_ROWS_IN_PROMPT rows as CSV, the row count, and the question (may be English, Hindi or Odia in English letters). Rules: ONE pandas expression using df (and pd); no imports, assignments, lambda, .apply, .query, .eval, printing; only the listed columns; for highest/lowest/top questions return the matching rows (sort_values + head) not only a number; keep useful columns so a person can check; if it cannot be answered set can_answer false. Return JSON only:
   {"can_answer": true, "code": "...", "chart": "bar"|"line"|"none", "x": "...", "y": "...", "reason": "..."}
2. Parse the JSON safely (strip ``` fences, take the text from the first { to the last }).
3. If can_answer is false -> Answer(ok=False, text="Ei prashna ra uttar ei data re nahin. " + reason).
4. Run the code with safe_eval.run. If parsing or running fails, try ONE more time and tell the AI its own code and the error. After 2 failures return ok=False with a friendly message.
5. table = safe_eval.to_frame(result). ANSWER prompt (json_mode=False) gives the question and the first config.MAX_RESULT_ROWS_IN_PROMPT rows of the table as CSV, and says: answer in 1-3 short sentences, same language and style as the question, use ONLY numbers and names from the result, never invent, if empty say nothing matched.
6. If chart is bar/line but x or y is not a column of the table, set chart to "none".
Return Answer(ok=True, ...) with attempts filled.
````

**Test 4** (needs your key in `.env`):
```bash
python -c "from step1_load import load_csv; from step3_ask import ask; from gemini_client import gemini_llm; df,_ = load_csv('sample_data/SAMPLE_odisha_district_results.csv'); a = ask(df, 'Kau district ra pass rate sabuthu besi?', gemini_llm); print(a.text); print(a.code); print(a.table)"
```

## Prompt 7 · App v2: ask box + proof · milestone 2
````text
Update app.py, add section "3. Data ku prashna pachara" below the charts:

- If gemini_client.has_key() is False: st.warning explaining to put the key in .env (charts still work).
- For the sample datasets, show 3 example question buttons in one row:
  district file: "Kau district ra pass rate sabuthu besi?", "2024 ru 2025 re kau 5 ta district sabuthu besi improve kale?", "Girls au boys pass rate average kete?"
  shop file: "Kau item ru sabuthu besi revenue asila?", "Weekend au weekday sales kete?", "UPI re kete percent payment asichi?"
  Clicking one fills the question box (st.session_state, set before the text_input is created).
- st.form with text_input "Prashna" (placeholder "Kau district ra pass rate sabuthu besi?") and a primary submit button "Ask AI".
- On submit: spinner "AI tuma data padhuchi...", call ask(df, q, gemini_client.gemini_llm) inside try/except, put the Answer at the top of st.session_state.history.
- For each answer in history: bold "Q: ...". If not ok: st.warning. If ok: a teal pill "FROM YOUR DATA", the answer text in a big card with an orange left border, then two columns: left = result table (first 100 rows), right = plotly bar or line chart of the table if chart is bar/line and there is more than 1 row. Then an expander "Proof: AI lekhila ei pandas code (aame ehaku tuma data upare chalaili)" with st.code(ans.code). st.divider() between answers. Unique keys for every chart.
````

**Run:** `streamlit run app.py` again (Ctrl + C first if it is still running).

## Prompt 8 · README for GitHub
````text
Create README.md for GitHub, simple English:
- Title "CSV -> AI Dashboard", one-line description, "Built live at Odisha Meets AI Build Live #005".
- How it works in 4 steps (load + clean, auto charts, AI writes one pandas line, safety check + run + explain).
- Run locally (venv, pip install -r requirements.txt, .env with GEMINI_API_KEY, streamlit run app.py).
- Deploy on Streamlit Community Cloud with the key in Secrets.
- Limits: one pandas expression per question; the AI sees column names, 5 sample rows and the result table, not the whole file; sample data is made up.
- A "What I learned" section with 4 bullets I can edit.
Do not include any key.
````

**Push to GitHub** (create an empty repo on github.com first, no README):
```bash
git add .
git status          # check .env and .venv/ are NOT in the list
git commit -m "AI Data Dashboard: Build Live #005"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ai-data-dashboard.git
git push -u origin main
```

---

## Bonus prompts (if you have time)
````text
Add a "Download answer as CSV" button under each answer table (st.download_button, file name answer_1.csv, answer_2.csv ...).
````
````text
Add a sidebar language switch "Answer language: Same as question / English / Odia (English letters)" and pass it into the ANSWER prompt.
````

---

## If something breaks
| Error | Fix |
|---|---|
| `ModuleNotFoundError` | venv off or packages missing: `source .venv/bin/activate` then `pip install -r requirements.txt` |
| `GEMINI_API_KEY nahin` / "Key missing" | `.env` missing or in the wrong folder: `ls -a`, check `.env` is here |
| `UnicodeDecodeError` | Re-save the file as CSV UTF-8 from Excel |
| Answer "AI code chalila nahin" | Open the proof code. Usually a wrong column name. Ask more simply, using the exact column name |
| `UnsafeCode` in Test 3 | Good, that is the point |
| App shows old behaviour after a change | Ctrl + C and `streamlit run app.py` again |
| `429` / quota / rate limit | Free tier limit: wait 1 minute |
| `404 model not found` | Model name changed: check Google AI Studio, update `config.py` |
| `Port 8501 is already in use` | `streamlit run app.py --server.port 8502` |
| `(base)` and `(.venv)` both showing | `conda deactivate`, then `source .venv/bin/activate` |
| Streamlit Cloud: `ModuleNotFoundError` | `requirements.txt` not pushed or a package misspelled. Push again |

**Stuck on one step?** Copy that one file from this repo into your folder (same name), restart Streamlit, and keep going.
