"""Internationalization (i18n) module for ShizoAI — runtime port.

Originally: build/shared/i18n.py
Stripped: Streamlit session_state, st.rerun, st.sidebar, st.radio.
Language is now resolved via an explicit ``set_language(lang)`` call
(no implicit rerun). The current language is held in a module-level
variable that callers can override.
"""
import json
import os
from pathlib import Path

# Get the directory where this file is located
I18N_DIR = Path(__file__).parent / "i18n"

# Load all available languages
_translations = {}

# Get default language from environment variable
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "en")

# Module-level current language. Replaces ss.language.
_current_language: str | None = None


def _load_translations():
    """Load all translation files."""
    global _translations
    if not _translations:
        # Make sure the i18n directory exists (it may not in fresh installs)
        if not I18N_DIR.exists():
            return
        for lang_file in I18N_DIR.glob("*.json"):
            lang_code = lang_file.stem
            try:
                with open(lang_file, "r", encoding="utf-8") as f:
                    _translations[lang_code] = json.load(f)
            except (OSError, json.JSONDecodeError):
                # Skip unreadable / corrupt translation files
                continue


def get_available_languages() -> list[str]:
    """Get list of available language codes."""
    _load_translations()
    return sorted(list(_translations.keys()))


def get_current_language() -> str:
    """Get the current language (module state), falling back to DEFAULT_LANGUAGE."""
    global _current_language
    if _current_language is None:
        available = get_available_languages()
        _current_language = DEFAULT_LANGUAGE if DEFAULT_LANGUAGE in available else "en"
    return _current_language


def set_language(lang_code: str) -> None:
    """Set the current language. No-op if code is not available.

    The OLD Streamlit version called ``st.rerun()`` after setting the
    language; the runtime caller is responsible for any refresh.
    """
    global _current_language
    if lang_code in get_available_languages():
        _current_language = lang_code


def t(key: str, **kwargs) -> str:
    """
    Translate a key to the current language.

    Args:
        key: Translation key in dot notation (e.g., "page.agents", "button.save")
        **kwargs: Variables to interpolate in the translation string

    Returns:
        Translated string, or the key itself if not found
    """
    _load_translations()
    lang = get_current_language()

    # Navigate through nested keys
    keys = key.split(".")
    translation = _translations.get(lang, {})

    for k in keys:
        if isinstance(translation, dict):
            translation = translation.get(k)
        else:
            return key  # Key not found

    if translation is None:
        # Fallback to English
        translation = _translations.get("en", {})
        for k in keys:
            if isinstance(translation, dict):
                translation = translation.get(k)
            else:
                return key

    # If still not found, return the key
    if translation is None:
        return key

    # Handle interpolation
    if kwargs and isinstance(translation, str):
        try:
            return translation.format(**kwargs)
        except (KeyError, ValueError):
            return translation

    return translation


def setup_language_selector():
    """Streamlit-only helper. Stripped from the runtime port.

    In the original UI this rendered a language picker in the sidebar.
    Runtime callers (API, MCP) should use ``set_language()`` directly
    to change the active language.
    """
    raise NotImplementedError(
        "setup_language_selector() requires Streamlit; the runtime port "
        "has no UI layer. Use set_language(code) instead."
    )
