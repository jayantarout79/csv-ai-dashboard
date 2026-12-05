# Settings for the CSV -> AI Dashboard.

CHAT_MODEL = "gemini-3.5-flash-lite"  # Gemini model that writes the pandas code and the answer.
SAMPLE_ROWS_IN_PROMPT = 5        # Rows of the data the AI sees (only to understand the columns).
MAX_RESULT_ROWS_IN_PROMPT = 30   # Rows of the RESULT the AI sees when writing the answer.
MAX_CODE_CHARS = 600             # Longest pandas expression we will run.
MAX_UPLOAD_MB = 20               # Keep demos fast.
