"""
Keyword-based mapping: product title/description → Facebook Marketplace top-level category.

Rules are ordered: first match wins. Each rule is (keywords, category).
The keyword list uses word-start boundary matching (plural-safe).

To add/fix a rule: edit KEYWORD_RULES below. categories.json holds the valid FB category names.
"""

import json
import os
import re

# ── Rules ────────────────────────────────────────────────────────────────────
# Order matters — put more specific rules before general ones.

KEYWORD_RULES: list[tuple[list[str], str]] = [
    # Sporting / Exercise
    (["yoga", "kettlebell", "dumbbell", "barbell", "fitness", "exercise",
      "sport", "gym", "bicycle", "bike", "skateboard", "hiking", "camping",
      "tent", "sleeping bag", "golf", "tennis", "basketball", "jump rope",
      "resistance band", "pilates", "core trainer", "treadmill", "rowing machine",
      "weight bench"],
     "Sporting Goods"),

    # Clothing / Accessories
    (["shirt", "pants", "dress", "jacket", "coat", "shoes", "sneakers", "boots",
      "bag", "purse", "backpack", "scarf", "hat", "cap", "towel", "hair",
      "clothing", "apparel", "socks", "underwear", "swimsuit"],
     "Clothing, Shoes & Accessories"),

    # Health / Beauty
    (["beauty", "skincare", "makeup", "lotion", "shampoo", "conditioner",
      "perfume", "cologne", "vitamin", "supplement", "medicine", "health",
      "massage", "body wash", "serum", "nail polish", "face wash", "face mask",
      "moisturizer", "sunscreen", "hair dryer", "hair drying"],
     "Health & Beauty"),

    # Baby Products
    (["baby", "infant", "toddler", "diaper", "stroller", "crib", "pacifier",
      "bottle", "nursing", "child", "kid"],
     "Baby Products"),

    # Cell Phones (before generic Electronics)
    (["iphone", "android", "samsung", "pixel", "cell phone", "smartphone",
      "phone case", "screen protector"],
     "Cell Phones & Accessories"),

    # Electronics
    (["phone", "laptop", "computer", "tablet", "ipad", "camera", "speaker",
      "headphone", "earphone", "earbud", "monitor", "keyboard", "mouse",
      "charger", "cable", "drone", "printer", "scanner", "smartwatch",
      "tv", "television", "projector", "router", "smart tv", "roku"],
     "Electronics"),

    # Home & Kitchen (organizers, storage, kitchen tools, décor)
    (["organizer", "storage bin", "storage box", "container", "bin", "rack",
      "hook", "hanger", "basket", "tray", "jar", "bottle", "cup", "mug",
      "plate", "bowl", "pot", "pan", "knife", "cutting board", "oven",
      "microwave", "blender", "mixer", "coffee", "kitchen", "laundry",
      "cleaning", "vacuum", "broom", "mop", "pillow", "blanket", "curtain",
      "rug", "frame", "clock", "lamp", "light", "bulb", "candle", "vase",
      "decoration", "decor", "plant pot", "ice cube", "food jar", "thermos",
      "tumbler", "goblet", "scissors", "drying rack", "colander", "can opener",
      "air purifier", "humidifier", "fan", "hamper"],
     "Home & Kitchen"),

    # Furniture (actual furniture pieces — keep after Home & Kitchen)
    (["sofa", "couch", "armchair", "dining chair", "office chair", "table",
      "desk", "standing desk", "bed frame", "mattress", "dresser", "wardrobe",
      "cabinet", "shelf unit", "shelving", "bookcase", "bookshelf", "nightstand",
      "night stand", "bench", "bar stool", "ottoman", "drawer cabinet",
      "drawer unit", "storage cabinet", "side table", "folding table",
      "folding sofa"],
     "Furniture"),

    # Tools & Home Improvement
    (["drill", "hammer", "screwdriver", "wrench", "saw", "tool", "ladder",
      "paint", "brush", "roller", "tape measure", "extension cord",
      "power tool", "hand tool"],
     "Tools & Home Improvement"),

    # Patio & Garden
    (["garden", "plant", "flower", "soil", "fertilizer", "hose",
      "outdoor", "patio", "lawn", "mower", "shovel", "rake"],
     "Patio & Garden"),

    # Toys & Games
    (["toy", "game", "puzzle", "lego", "doll", "action figure", "board game",
      "card game", "plush", "stuffed", "remote control"],
     "Toys & Games"),

    # Books, Movies & Music
    (["book", "novel", "textbook", "magazine", "dvd", "blu-ray", "vinyl",
      "record", "cd", "movie", "film"],
     "Books, Movies & Music"),

    # Musical Instruments
    (["guitar", "piano", "violin", "drum", "bass", "microphone",
      "amplifier", "ukulele", "instrument", "music stand"],
     "Musical Instruments"),

    # Pet Supplies
    (["pet", "dog", "cat", "fish", "bird", "hamster", "collar", "leash",
      "cage", "aquarium", "food bowl", "pet food", "scratcher"],
     "Pet Supplies"),

    # Office Supplies
    (["office", "desk organizer", "pen", "pencil", "notebook", "binder",
      "printer paper", "stapler", "file folder", "whiteboard", "punch",
      "pencil case"],
     "Office Supplies"),

    # Jewelry & Watches
    (["ring", "necklace", "bracelet", "earring", "jewelry", "watch",
      "pendant", "brooch", "charm"],
     "Jewelry & Watches"),

    # Travel & Luggage
    (["luggage", "suitcase", "travel bag", "passport", "travel"],
     "Travel & Luggage"),

    # Video Games & Consoles
    (["nintendo", "playstation", "xbox", "video game", "gaming",
      "console", "controller"],
     "Video Games & Consoles"),

    # Arts & Crafts
    (["craft", "art supply", "canvas", "yarn", "fabric", "sewing",
      "knitting", "scrapbook"],
     "Arts & Crafts"),
]

# ── Category validation ───────────────────────────────────────────────────────

_FB_CATEGORIES: list[str] | None = None


def _load_fb_categories() -> list[str]:
    global _FB_CATEGORIES
    if _FB_CATEGORIES is None:
        path = os.path.join(os.path.dirname(__file__), "categories.json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                _FB_CATEGORIES = json.load(f)
        else:
            _FB_CATEGORIES = ["Home & Kitchen", "Miscellaneous"]
    return _FB_CATEGORIES


# ── Public API ────────────────────────────────────────────────────────────────

def guess_category(title: str, description: str = "") -> str:
    """Return the best matching FB Marketplace top-level category for a product."""
    fb_cats = _load_fb_categories()
    text = f"{title} {description}".lower()

    for keywords, category in KEYWORD_RULES:
        if category not in fb_cats:
            continue
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw), text):
                return category

    return "Miscellaneous"
