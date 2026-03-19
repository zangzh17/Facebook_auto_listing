"""
Load and normalise product data.

Supports two formats:
  - server_data/items.json  (actual data, fields: id, name_en, price, description_en, images, sold)
  - Any JSON with {"products": [...]} or bare [...] using REQ.md schema
  - CSV with header: id,title,price,category,condition,description,images (;-separated),location
"""

import json
import csv
import os
from pathlib import Path

from .config import DEFAULT_CONDITION, DEFAULT_LOCATION
from .category_mapper import guess_category


def load_products(data_path: str) -> list[dict]:
    """Load products from JSON or CSV and return normalised list."""
    path = Path(data_path)
    if not path.exists():
        raise FileNotFoundError(f"Data file not found: {data_path}")
    return _load_csv(path) if path.suffix == ".csv" else _load_json(path)


def _load_json(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    if isinstance(raw, dict) and "products" in raw:
        items = raw["products"]
    elif isinstance(raw, list):
        items = raw
    else:
        raise ValueError("Expected JSON list or {products: [...]}")
    return [_normalise(item, path.parent) for item in items]


def _load_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    for row in rows:
        row["price"] = float(row["price"])
        row["images"] = [p.strip() for p in row.get("images", "").split(";") if p.strip()]
    return [_normalise(row, path.parent) for row in rows]


def _normalise(item: dict, base_dir: Path) -> dict:
    """Map any supported source format to the internal product schema."""
    title = item.get("name_en") or item.get("title") or item.get("name", "")
    description = item.get("description_en") or item.get("description", "")

    # Append pricing note if it carries extra info (e.g. "$10 each", "$15 bundle")
    price_note = item.get("price_text_en", "")
    if price_note and any(kw in price_note.lower() for kw in ["each", "bundle", "pair", "set", "per"]):
        description = f"{description}\n\nPricing: {price_note}".strip()

    # Resolve image paths to absolute
    images = []
    for img in item.get("images", []):
        p = base_dir / img
        if p.exists():
            images.append(str(p.resolve()))
        elif os.path.exists(img):
            images.append(os.path.abspath(img))

    return {
        "id":          str(item.get("id", "")),
        "title":       title[:100],   # FB 100-char limit
        "price":       float(item.get("price", 0)),
        "category":    item.get("category") or guess_category(title, description),
        "condition":   item.get("condition") or DEFAULT_CONDITION,
        "description": description,
        "images":      images,
        "location":    item.get("location") or DEFAULT_LOCATION,
        "tags":        item.get("tags", []),
        "status":      item.get("status", "pending"),
        "sold":        item.get("sold", False),
    }
