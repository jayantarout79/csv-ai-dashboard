# CSV → AI Dashboard

**Odisha Meets AI · Build Live #005**

Upload any CSV, get charts automatically, and ask questions about your data in English or Odia (written in English letters).

How it works: the AI writes **one line of pandas code**, the app checks that the line is safe, runs it on **your** data, and only then does the AI write the answer from that result. So the numbers come from your file, not from the AI's memory.

> 🛠️ **Want to build it yourself from scratch?** Follow the step-by-step AI prompts (0–8) in **[PROMPTS.md](PROMPTS.md)**, the same ones used in the live session.

---

## What you need
- **Python 3.10 or newer** ([python.org/downloads](https://www.python.org/downloads/))
- A **free Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)
- Git (optional — you can also click **Code → Download ZIP** on GitHub)

## Setup (first time)

### 1. Get the code
```bash
git clone https://github.com/jayantarout79/csv-ai-dashboard.git
cd csv-ai-dashboard
```

### 2. Create a virtual environment and install packages

**Mac / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
> If you use Anaconda and see `(base)` in your terminal, run `conda deactivate` first.

### 3. Add your Gemini key
Copy the example file and paste your own key into it:

- Mac / Linux: `cp .env.example .env`
- Windows: `copy .env.example .env`

Open `.env` and change the line to:
```
GEMINI_API_KEY=your-real-key
```
⚠️ **Never share or upload your `.env` file.** It is already listed in `.gitignore`, so git will not commit it.

### 4. Run the app
```bash
streamlit run app.py
```
Your browser opens at http://localhost:8501.

**Next time:** open the folder, activate the venv (`source .venv/bin/activate` or `.venv\Scripts\Activate.ps1`), then `streamlit run app.py`.

---

## Try it with the sample data
Two **made-up** CSV files are in `sample_data/` (the file names start with `SAMPLE_`):

| File | What's inside | Try asking |
|---|---|---|
| `SAMPLE_odisha_district_results.csv` | Exam results per Odisha district, 2024 & 2025 | *Kau district ra pass rate sabuthu besi?* · *2024 ru 2025 re kau 5 ta district sabuthu besi improve kale?* · *Girls au boys pass rate average kete?* |
| `SAMPLE_small_shop_sales.csv` | Daily sales from a small tea shop | *Kau item ru sabuthu besi revenue asila?* · *Weekend au weekday sales kete?* · *UPI re kete percent payment asichi?* |

In the app sidebar, pick a sample from the dropdown or upload the file. Then click an example question or type your own and press **Ask AI**. Open **Proof** to see the exact pandas code the AI wrote.

Then try your **own** CSV!

---

## Files
| File | What it does |
|---|---|
| `step1_load.py` | Reads any CSV (`,` `;` or tab), cleans column names, turns "85%", "1,200", "Rs 50" into numbers, finds dates |
| `step2_profile.py` | Rows / columns / missing count + up to 4 automatic charts |
| `safe_eval.py` | Checks the AI's pandas line before running it (no imports, files, `eval`, `query`, `apply`, private attributes) |
| `step3_ask.py` | Question → AI writes pandas line → run → AI explains the result (1 retry if the code fails) |
| `app.py` | The Streamlit website |
| `gemini_client.py`, `config.py` | Gemini key + model name |
| `sample_data/` | Two made-up CSVs for practice |
| `tests/test_core.py` | Tests (loading, cleaning, charts, safety checks, ask flow with a fake AI) |

Run the tests (no API key needed):
```bash
python -m pytest -q tests
```

---

## Deploy it free (optional)
1. Fork this repo to your own GitHub account.
2. Go to [share.streamlit.io](https://share.streamlit.io) → **Create app** → choose your fork and `app.py`.
3. **Advanced settings → Secrets**, paste:
   ```
   GEMINI_API_KEY = "your-key"
   ```
4. Deploy. Your key stays in Streamlit's secrets, never in the code.

## Limits (good to know)
- One pandas expression per question. Very complex questions may need to be split into smaller ones.
- The AI sees column names, 5 sample rows and the result table — not your whole file. Still, **don't upload private or personal data** to a public deployment.
- Sample data is made up, for practice only.

## License
MIT — free to use, change and share. See [LICENSE](LICENSE).
