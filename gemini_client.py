# One Gemini client, reused. The key comes from .env (local) or Streamlit secrets (deployed).
import os
from functools import lru_cache

from dotenv import load_dotenv

import config

load_dotenv()


def _get_key():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        try:
            import streamlit as st

            key = st.secrets["GEMINI_API_KEY"]
        except Exception:
            key = None
    return key


def has_key() -> bool:
    return bool(_get_key())


@lru_cache(maxsize=1)
def get_client():
    key = _get_key()
    if not key:
        raise RuntimeError("GEMINI_API_KEY nahin. Ei folder re .env file banao: GEMINI_API_KEY=your-key")
    from google import genai

    return genai.Client(api_key=key)


def gemini_llm(prompt: str, json_mode: bool = False) -> str:
    """Send one prompt to Gemini and return the text."""
    from google.genai import types

    cfg = types.GenerateContentConfig(
        temperature=0,
        response_mime_type="application/json" if json_mode else "text/plain",
    )
    resp = get_client().models.generate_content(model=config.CHAT_MODEL, contents=prompt, config=cfg)
    return resp.text or ""
