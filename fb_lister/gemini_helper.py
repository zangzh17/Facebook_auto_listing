"""
Gemini 2.5 Flash integration.

Usage:
  - pick_subcategory(title, desc, chips) → called at runtime after FB shows chip options
  - batch_pick_categories(products) → NOT used (keyword rules are more reliable for top-level)

Requires GEMINI_TOKEN in .env
"""

import os
import json

from dotenv import load_dotenv
from google import genai

load_dotenv()

_client: genai.Client | None = None


def _get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.environ.get("GEMINI_TOKEN")
        if not api_key:
            raise RuntimeError("GEMINI_TOKEN not set in .env")
        _client = genai.Client(api_key=api_key)
    return _client


def pick_subcategory(title: str, description: str, chips: list[str]) -> str | None:
    """
    Given the subcategory chips Facebook shows after category selection,
    ask Gemini to pick the single best one.

    Returns the chosen chip text, or None to keep the main category as-is.
    """
    if not chips:
        return None

    chips_list = "\n".join(f"- {c}" for c in chips)
    prompt = f"""You are helping list an item on Facebook Marketplace.
Facebook is suggesting these subcategory options. Pick the single best one,
or reply "none" if none fit well.
Reply with ONLY the exact subcategory name or "none".

Item title: {title}
Item description: {description}

Subcategory options:
{chips_list}"""

    try:
        response = _get_client().models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        result = response.text.strip().strip('"').strip("'")
        if result.lower() == "none":
            return None
        if result in chips:
            return result
        # Fuzzy fallback
        for chip in chips:
            if result.lower() in chip.lower() or chip.lower() in result.lower():
                return chip
        return None
    except Exception as e:
        from .logger import setup_logger
        setup_logger().warning(f"Gemini subcategory pick failed: {e}")
        return None
