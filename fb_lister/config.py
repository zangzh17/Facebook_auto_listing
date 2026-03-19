"""Configuration for Facebook Marketplace auto-lister."""

# Chrome DevTools Protocol
CDP_PORT = 9222
CDP_URL = f"http://localhost:{CDP_PORT}"

# Facebook URLs
CREATE_LISTING_URL = "https://www.facebook.com/marketplace/create/item"
FB_HOME_URL = "https://www.facebook.com/"

# Timing / Anti-detection
TIMING = {
    "between_listings_min": 5,
    "between_listings_max": 30,
    "between_actions_min": 1.0,
    "between_actions_max": 3.0,
    "typing_delay_min": 0.05,
    "typing_delay_max": 0.15,
    "daily_limit": 100,
    "session_break_after": 11,
    "session_break_min": 80,
    "session_break_max": 300,
}

# Selectors — centralised so they're easy to update when Facebook changes its UI
SELECTORS = {
    "photo_upload_input": 'input[type="file"]',
    "add_photos_area": ':text("Add photos"), :text("Add Photos")',
    # Facebook wraps fields in <label><span>FieldName</span><input></label>
    "title_input": 'label:has-text("Title") input[type="text"]',
    "price_input": 'label:has-text("Price") input[type="text"]',
    "category_label": 'label:has-text("Category")',
    "category_search": '[aria-label="Category"]',
    "condition_label": 'label:has-text("Condition")',
    "description_input": 'label:has-text("Description") textarea',
    "location_input": '[aria-label="Location"], label:has-text("Location") input',
    "next_button": ':text("Next")',
    "publish_button": '[aria-label="Publish"], :text("Publish")',
    "success_indicator": ':text("Your listing is now published"), :text("Listed on Marketplace"), :text("Your item is listed")',
}

# Retry / Timeout
MAX_RETRIES = 3
IMAGE_UPLOAD_TIMEOUT = 30_000  # ms
PAGE_LOAD_TIMEOUT = 30_000

# Paths (relative to project root, where main.py runs)
PROGRESS_FILE = "progress.json"
LOG_DIR = "logs"
SCREENSHOT_DIR = "logs/screenshots"

# Default product field values (applied when source data omits these fields)
DEFAULT_CONDITION = "used_like_new"   # new | used_like_new | used_good | used_fair
DEFAULT_LOCATION = "Westwood"         # typed into location field; first autocomplete is selected
