"""LLM factory. Returns None when no API key is set, which switches the app to offline mode."""
from functools import lru_cache

from config.settings import get_settings


@lru_cache
def get_llm():
    settings = get_settings()
    key = settings.gemini_api_key.get_secret_value()
    if not key:
        return None
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(model=settings.gemini_model, google_api_key=key,
                                  timeout=settings.llm_timeout, max_retries=2)
