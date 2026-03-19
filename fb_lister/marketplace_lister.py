"""
Core listing logic — drives the browser through the 3-step Facebook Marketplace form.

Step 1: photos, title, price, category (+ subcategory chip), condition, description
Step 2: location, door-pickup checkbox
Step 3: publish confirmation → click Publish
"""

from playwright.sync_api import Page, BrowserContext, TimeoutError as PwTimeout

from .gemini_helper import pick_subcategory
from .config import CREATE_LISTING_URL, SELECTORS, PAGE_LOAD_TIMEOUT
from .anti_detection import random_delay, random_scroll, hover_then_click
from .logger import setup_logger, screenshot

log = setup_logger()


class ListingError(Exception):
    pass


# ── Public entry point ────────────────────────────────────────────────────────

def create_listing(page: Page, product: dict, dry_run: bool = False) -> str:
    """
    Execute the full listing flow for one product.
    Navigates to about:blank when done so the next listing starts clean
    (avoids the "Leave page?" dialog on subsequent navigations).
    Returns the listing URL on success, raises ListingError on failure.
    """
    pid = product["id"]
    log.info(f"[{pid}] Starting: {product['title']}")

    try:
        # Step 1 — Item details
        _navigate(page, pid)
        _upload_images(page, product, pid)
        _fill_form(page, product, pid)
        screenshot(page, pid, "pre_publish")
        _click_next(page, pid)

        # Step 2 — Delivery & meetup
        if product.get("location"):
            _fill_location(page, product["location"], pid)
        _check_door_pickup(page, pid)
        _click_next(page, pid)

        # Step 3 — Publish
        if dry_run:
            log.info(f"[{pid}] DRY-RUN — skipping publish")
            screenshot(page, pid, "dry_run_final")
            return "dry-run"

        return _publish(page, pid)
    finally:
        # Reset to blank so next navigation won't trigger "Leave page?" dialog
        try:
            page.goto("about:blank", wait_until="commit", timeout=5_000)
        except Exception:
            pass


# ── Step 1 helpers ────────────────────────────────────────────────────────────

def _navigate(page: Page, pid: str):
    log.info(f"[{pid}] Navigating to create listing page")
    page.goto(CREATE_LISTING_URL, wait_until="domcontentloaded", timeout=PAGE_LOAD_TIMEOUT)
    random_delay(2, 4)
    try:
        page.locator(SELECTORS["add_photos_area"]).first.wait_for(timeout=PAGE_LOAD_TIMEOUT)
    except PwTimeout:
        try:
            page.locator(SELECTORS["title_input"]).first.wait_for(timeout=10_000)
        except PwTimeout:
            screenshot(page, pid, "nav_timeout")
            raise ListingError(f"[{pid}] Create-listing page did not load")
    random_delay(1, 2)


def _upload_images(page: Page, product: dict, pid: str):
    images = product.get("images", [])
    if not images:
        raise ListingError(f"[{pid}] No images provided")

    log.info(f"[{pid}] Uploading {len(images)} image(s)")
    file_input = page.locator(SELECTORS["photo_upload_input"]).first
    try:
        file_input.wait_for(state="attached", timeout=10_000)
    except PwTimeout:
        log.debug(f"[{pid}] File input not found, clicking 'Add photos'")
        try:
            page.locator(SELECTORS["add_photos_area"]).first.click()
            random_delay(1, 2)
            file_input = page.locator(SELECTORS["photo_upload_input"]).first
            file_input.wait_for(state="attached", timeout=10_000)
        except PwTimeout:
            screenshot(page, pid, "no_file_input")
            raise ListingError(f"[{pid}] Cannot find file upload input")

    for i, img_path in enumerate(images):
        log.debug(f"[{pid}] Image {i+1}: {img_path}")
        file_input.set_input_files(img_path)
        random_delay(2, 4)

    random_delay(2, 3)
    log.info(f"[{pid}] Images uploaded")


def _fill_form(page: Page, product: dict, pid: str):
    _fill_field(page, pid, "title_input", product["title"], "Title")

    price = product["price"]
    price_str = str(int(price)) if price == int(price) else f"{price:.2f}"
    _fill_field(page, pid, "price_input", price_str, "Price")

    _select_category(page, product, pid)
    _select_condition(page, product.get("condition", "new"), pid)
    _fill_field(page, pid, "description_input", product["description"], "Description")
    random_scroll(page)


def _fill_field(page: Page, pid: str, selector_key: str, value: str, label: str):
    if not value:
        return
    selector = SELECTORS[selector_key]
    try:
        el = page.locator(selector).first
        el.wait_for(timeout=10_000)
        random_delay(0.3, 0.8)
        el.click()
        random_delay(0.2, 0.5)
        el.fill("")
        random_delay(0.2, 0.4)
        el.type(value, delay=80)
        log.debug(f"[{pid}] {label}: {value[:40]}")
    except PwTimeout:
        log.warning(f"[{pid}] {label} field not found ({selector})")
        screenshot(page, pid, f"missing_{label.lower()}")
    random_delay(0.5, 1.0)


def _select_category(page: Page, product: dict, pid: str):
    category = product.get("category", "")
    if not category:
        return
    log.debug(f"[{pid}] Category: {category}")
    try:
        label = page.locator(SELECTORS["category_label"]).first
        label.wait_for(timeout=8_000)
        hover_then_click(page, label)
        random_delay(1, 2)

        search = page.locator(SELECTORS["category_search"]).first
        if search.is_visible():
            search.fill("")
            search.type(category, delay=80)
            random_delay(1, 2)

        option = page.locator(f'[role="option"]:has-text("{category}")').first
        try:
            option.wait_for(timeout=5_000)
            hover_then_click(page, option)
        except PwTimeout:
            first = page.locator('[role="option"]').first
            if first.is_visible():
                hover_then_click(page, first)
    except (PwTimeout, Exception) as e:
        log.warning(f"[{pid}] Category issue: {e}")
        screenshot(page, pid, "category_issue")
    random_delay(0.5, 1.0)

    _pick_subcategory_chip(page, pid, product.get("title", ""), product.get("description", ""))


def _pick_subcategory_chip(page: Page, pid: str, title: str, description: str):
    """Find subcategory chips via JS, ask Gemini, click the best one."""
    try:
        random_delay(0.5, 1.0)
        chip_data = page.evaluate("""() => {
            const catLabel = Array.from(document.querySelectorAll('label'))
                .find(el => el.textContent.trim().startsWith('Category') && el.offsetParent);
            if (!catLabel) return [];
            const catBottom = catLabel.getBoundingClientRect().bottom;
            const seen = new Set();
            const results = [];
            document.querySelectorAll('span, div').forEach(el => {
                if (!el.offsetParent) return;
                const rect = el.getBoundingClientRect();
                if (rect.top < catBottom + 5 || rect.top > catBottom + 120) return;
                if (rect.left > 360 || rect.height > 36 || rect.height < 10) return;
                if (rect.width > 200 || rect.width < 20) return;
                const text = (el.innerText || '').trim();
                if (!text || text.length > 40 || text.includes('\\n')) return;
                if (el.querySelectorAll('button, a, [role=button]').length > 0) return;
                if (seen.has(text)) return;
                seen.add(text);
                results.push({text, x: rect.left + rect.width/2, y: rect.top + rect.height/2});
            });
            return results;
        }""")

        if not chip_data:
            log.debug(f"[{pid}] No subcategory chips")
            return

        chips = [c["text"] for c in chip_data]
        log.debug(f"[{pid}] Chips: {chips}")

        chosen = pick_subcategory(title, description, chips)
        log.debug(f"[{pid}] Gemini chose: '{chosen}'")

        if chosen:
            best = next((c for c in chip_data if c["text"] == chosen), None)
            if best:
                page.mouse.move(best["x"], best["y"])
                random_delay(0.2, 0.4)
                page.mouse.click(best["x"], best["y"])
                random_delay(0.5, 1.0)
    except Exception as e:
        log.debug(f"[{pid}] Subcategory chip skipped: {e}")


def _select_condition(page: Page, condition: str, pid: str):
    CONDITION_MAP = {
        "new": "New",
        "used_like_new": "Used - Like New",
        "used_good": "Used - Good",
        "used_fair": "Used - Fair",
    }
    display = CONDITION_MAP.get(condition, "New")
    log.debug(f"[{pid}] Condition: {display}")
    try:
        label = page.locator(SELECTORS["condition_label"]).first
        label.wait_for(timeout=8_000)
        hover_then_click(page, label)
        random_delay(1, 2)
        option = page.locator(f'[role="option"]:has-text("{display}")').first
        try:
            option.wait_for(timeout=5_000)
            hover_then_click(page, option)
        except PwTimeout:
            page.locator(f':text-is("{display}")').first.click()
    except (PwTimeout, Exception) as e:
        log.warning(f"[{pid}] Condition issue: {e}")
        screenshot(page, pid, "condition_issue")
    random_delay(0.5, 1.0)


# ── Step 2 helpers ────────────────────────────────────────────────────────────

def _fill_location(page: Page, location: str, pid: str):
    try:
        el = page.locator(SELECTORS["location_input"]).first
        el.wait_for(timeout=8_000)
        el.click()
        random_delay(0.3, 0.5)
        el.fill("")
        el.type(location, delay=80)
        random_delay(2, 3)
        suggestion = page.locator('[role="option"]').first
        try:
            suggestion.wait_for(timeout=5_000)
            hover_then_click(page, suggestion)
            log.debug(f"[{pid}] Location: '{location}' (first suggestion)")
        except PwTimeout:
            el.press("Enter")
    except (PwTimeout, Exception) as e:
        log.warning(f"[{pid}] Location issue: {e}")
    random_delay(0.5, 1.0)


def _check_door_pickup(page: Page, pid: str):
    try:
        random_delay(0.5, 1.0)
        cb = page.locator('input[type="checkbox"]:near(:text("Door pickup"))').first
        try:
            cb.wait_for(state="attached", timeout=5_000)
            if not cb.is_checked():
                hover_then_click(page, cb)
                log.debug(f"[{pid}] Door pickup checked")
        except PwTimeout:
            lbl = page.locator(':text("Door pickup")').first
            if lbl.is_visible(timeout=3_000):
                hover_then_click(page, lbl)
    except Exception as e:
        log.debug(f"[{pid}] Door pickup skipped: {e}")
    random_delay(0.3, 0.6)


# ── Navigation & Publish ──────────────────────────────────────────────────────

def _click_next(page: Page, pid: str):
    try:
        btn = page.locator(SELECTORS["next_button"]).first
        if btn.is_visible(timeout=3_000):
            log.debug(f"[{pid}] Next →")
            hover_then_click(page, btn)
            random_delay(2, 4)
    except Exception:
        pass


def _publish(page: Page, pid: str) -> str:
    try:
        btn = page.locator(SELECTORS["publish_button"]).first
        btn.wait_for(timeout=10_000)
        log.info(f"[{pid}] Publishing...")
        hover_then_click(page, btn)
    except PwTimeout:
        screenshot(page, pid, "no_publish_btn")
        raise ListingError(f"[{pid}] Publish button not found")

    random_delay(3, 5)
    try:
        page.locator(SELECTORS["success_indicator"]).first.wait_for(timeout=30_000)
        log.info(f"[{pid}] Published!")
    except PwTimeout:
        log.info(f"[{pid}] Publish clicked (no success text detected — may still be OK)")

    screenshot(page, pid, "post_publish")
    return page.url
