# Facebook Marketplace Auto-Lister

A Python automation tool that batch-lists items on Facebook Marketplace by driving your **already-logged-in Chrome browser** via the Chrome DevTools Protocol (CDP). No unofficial APIs — it operates exactly like a human filling in forms.

## Features

- **Batch listing** from a local JSON/CSV product catalog
- **Image upload**, title, price, category, condition, description — all auto-filled
- **Smart category selection**: keyword rules for top-level categories + Gemini 2.5 Flash for subcategory chip selection
- **3-step form flow**: item details → delivery (location + door pickup) → publish
- **Resume support**: `progress.json` tracks status per item; re-running skips already-listed items
- **Daily limit** and session breaks to stay under the radar
- **Dry-run mode** (`--dry-run`): fills every field but never clicks Publish
- **Per-item confirmation** (`--confirm`): pauses before each publish for manual review
- All CSS selectors centralised in `config.py` — easy to fix when Facebook's UI changes

---

## How it works

```
Your Chrome (logged in) ←── Playwright CDP ──→ main.py
                                                    │
                                          load products (JSON/CSV)
                                          guess category (keyword rules)
                                                    │
                                          for each product:
                                            open new page
                                            Step 1: upload image, fill form
                                                    └─ subcategory chip → Gemini 2.5 Flash
                                            Step 2: set location, check Door pickup
                                            Step 3: click Publish
                                            navigate to about:blank (clean state)
                                            wait 5–30 s before next item
```

---

## Requirements

- Python 3.13+
- [uv](https://github.com/astral-sh/uv) (package manager)
- Google Chrome installed
- Facebook account logged in to the automation Chrome profile
- Gemini API key ([Google AI Studio](https://aistudio.google.com/))

---

## Installation

```bash
# 1. Clone the repo
git clone https://github.com/your-username/facebook-auto-listing.git
cd facebook-auto-listing

# 2. Install dependencies
uv sync

# 3. Install Playwright browser driver
uv run playwright install chromium

# 4. Create your .env
cp .env.example .env
# Edit .env and add your Gemini API key:
#   GEMINI_TOKEN=your_key_here
```

---

## Setup: Chrome profile

The tool connects to a Chrome instance running with remote debugging enabled. This lets it reuse your existing Facebook session.

**Start Chrome (PowerShell — run once per session):**
```powershell
.\start_chrome.ps1
```

Or manually:
```powershell
& 'C:\Program Files\Google\Chrome\Application\chrome.exe' `
  --remote-debugging-port=9222 `
  --user-data-dir="C:\ChromeAutomation"
```

The first time, log into Facebook manually in this window. Subsequent runs reuse the saved session automatically.

---

## Product data format

Place your data in `server_data/items.json`. Supports two schemas:

**Server format** (what this project uses):
```json
[
  {
    "id": 1,
    "name_en": "Multi-Layer Desktop Organizer with Drawers",
    "price": 5,
    "price_text_en": "$5",
    "description_en": "A multi-layer desktop organizer in beige and clear plastic...",
    "images": ["images/item_01.png"],
    "sold": false
  }
]
```

**Standard format** (also supported):
```json
{
  "products": [
    {
      "id": "001",
      "title": "Product Title",
      "price": 29.99,
      "category": "Home & Kitchen",
      "condition": "used_like_new",
      "description": "...",
      "images": ["./images/product-001.jpg"],
      "location": "Los Angeles, CA"
    }
  ]
}
```

Images are resolved relative to the data file's directory. CSV is also supported (images separated by `;`).

---

## Usage

```bash
# Dry-run a single item (fills form, skips Publish)
uv run python main.py --ids 1 --dry-run

# Publish with manual confirmation before each item
uv run python main.py --ids 1 --confirm

# Batch publish (up to daily limit)
uv run python main.py --limit 5

# Check progress
uv run python main.py --status

# Retry previously failed items
uv run python main.py --retry-failed
```

### All CLI options

| Flag | Default | Description |
|------|---------|-------------|
| `--data PATH` | `server_data/items.json` | Product data file (JSON or CSV) |
| `--limit N` | config `daily_limit` | Max listings this run |
| `--dry-run` | off | Fill forms but skip Publish |
| `--ids 1,5,12` | all | Process specific IDs only |
| `--retry-failed` | off | Retry previously failed items |
| `--confirm` | off | Pause for ENTER before each publish |
| `--cdp-port N` | 9222 | Chrome remote debugging port |
| `--status` | — | Print progress summary and exit |

---

## Configuration

Edit `fb_lister/config.py` to tune behaviour:

```python
TIMING = {
    "between_listings_min": 5,    # seconds between listings (min)
    "between_listings_max": 30,   # seconds between listings (max)
    "daily_limit": 100,           # max listings per day
    "session_break_after": 11,    # take a break every N listings
    "session_break_min": 80,      # break duration (seconds, min)
    "session_break_max": 300,     # break duration (seconds, max)
}

DEFAULT_CONDITION = "used_like_new"   # new | used_like_new | used_good | used_fair
DEFAULT_LOCATION  = "Westwood"        # first autocomplete suggestion is selected
```

After editing `config.py`, clear the Python cache before running:
```bash
find . -type d -name "__pycache__" | xargs rm -rf
```

### Selector maintenance

All CSS/text selectors are in `SELECTORS` inside `config.py`. When Facebook updates its UI, check `logs/screenshots/` to identify the issue and update the relevant selector — no other files need changing.

---

## Project structure

```
facebook-auto-listing/
├── main.py                    # CLI entry point
├── start_chrome.ps1           # Launch Chrome with CDP
├── .env.example               # API key template
├── pyproject.toml             # Dependencies (uv)
│
├── fb_lister/                 # Core package
│   ├── config.py              # All constants: selectors, timing, defaults
│   ├── data_loader.py         # Load JSON/CSV → internal product schema
│   ├── category_mapper.py     # Keyword rules → FB top-level category
│   ├── gemini_helper.py       # Gemini 2.5 Flash: pick subcategory chip
│   ├── browser_connector.py   # Playwright CDP connection
│   ├── marketplace_lister.py  # 3-step form automation
│   ├── anti_detection.py      # Random delays, human-like behaviour
│   ├── progress_tracker.py    # progress.json resume + daily limits
│   ├── logger.py              # File/console logging + screenshots
│   └── categories.json        # 22 FB Marketplace category names
│
├── server_data/               # Product data — gitignored
│   ├── items.json
│   └── images/
│
└── logs/                      # Auto-generated — gitignored
    ├── YYYY-MM-DD.log
    └── screenshots/
```

---

## Category selection

| Stage | Method | Reason |
|-------|--------|--------|
| Top-level category (22 fixed options) | Keyword rules (`category_mapper.py`) | Fast, deterministic, no API call needed |
| Subcategory chip (runtime options from FB) | Gemini 2.5 Flash (`gemini_helper.py`) | Options only known at runtime; LLM semantic matching works better |

---

## Progress & resume

`progress.json` is created automatically and tracks every item:

```json
{
  "completed": 12,
  "failed": 1,
  "daily_count": { "2026-03-17": 8, "2026-03-18": 4 },
  "items": {
    "1": { "status": "success", "fb_url": "https://...", "timestamp": "..." },
    "2": { "status": "failed",  "error": "...",          "timestamp": "..." }
  }
}
```

Re-running skips `success` items automatically. Use `--retry-failed` to re-attempt `failed` ones.

---

## Responsible use

- Start slow: 3–5 listings on day one, increase gradually
- Keep `daily_limit` at a reasonable level (default: 100)
- Don't run other Facebook automation tools simultaneously
- Maintain normal manual activity on the account
- If Facebook shows a verification prompt, stop the script and handle it manually

---

## Development

```bash
# Run tests / dry-run first item
uv run python main.py --ids 1 --dry-run

# Check what categories are assigned to your products
uv run python -c "
from fb_lister.data_loader import load_products
from collections import Counter
products = load_products('server_data/items.json')
for cat, n in Counter(p['category'] for p in products).most_common():
    print(f'{n:>3}  {cat}')
"
```

### Fixing broken selectors

1. Run with `--dry-run` — screenshots saved to `logs/screenshots/`
2. Open the failing screenshot to see the page state
3. Update the selector in `fb_lister/config.py` → `SELECTORS`
4. Clear cache and re-run: `find . -type d -name "__pycache__" | xargs rm -rf`

---

## License

MIT
