"""
Facebook Marketplace batch lister — CLI entry point.

Usage:
  uv run python main.py --data server_data/items.json --limit 3
  uv run python main.py --data server_data/items.json --ids 1,2,3 --dry-run
  uv run python main.py --status
  uv run python main.py --retry-failed
"""

import argparse
import sys

from fb_lister.config import TIMING
from fb_lister.data_loader import load_products
from fb_lister.browser_connector import BrowserConnector
from fb_lister.marketplace_lister import create_listing, ListingError
from fb_lister.progress_tracker import ProgressTracker
from fb_lister.anti_detection import listing_delay, session_break
from fb_lister.logger import setup_logger, screenshot

log = setup_logger()


def parse_args():
    p = argparse.ArgumentParser(
        description="Facebook Marketplace batch lister",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  uv run python main.py --data server_data/items.json --limit 3
  uv run python main.py --data server_data/items.json --ids 1 --dry-run
  uv run python main.py --status
  uv run python main.py --retry-failed
        """,
    )
    p.add_argument("--data", default="server_data/items.json",
                   help="Product data file (JSON or CSV)  [default: server_data/items.json]")
    p.add_argument("--limit", type=int, default=None,
                   help="Max listings this run (overrides daily_limit in config)")
    p.add_argument("--dry-run", action="store_true",
                   help="Fill forms but do NOT click Publish")
    p.add_argument("--ids", default=None,
                   help="Comma-separated product IDs to process (e.g. 1,5,12)")
    p.add_argument("--retry-failed", action="store_true",
                   help="Only retry products that previously failed")
    p.add_argument("--confirm", action="store_true",
                   help="Pause and wait for ENTER before each publish")
    p.add_argument("--cdp-port", type=int, default=9222,
                   help="Chrome remote-debugging port  [default: 9222]")
    p.add_argument("--status", action="store_true",
                   help="Print progress summary and exit")
    return p.parse_args()


def main():
    args = parse_args()

    # ── Status mode ──────────────────────────────────────────────────────────
    if args.status:
        ProgressTracker().print_status()
        return

    # ── Load & filter products ───────────────────────────────────────────────
    log.info(f"Loading products from {args.data}")
    products = load_products(args.data)
    log.info(f"Loaded {len(products)} products")

    products = [p for p in products if not p.get("sold", False)]

    if args.ids:
        ids = set(args.ids.split(","))
        products = [p for p in products if p["id"] in ids]
        log.info(f"Filtered to {len(products)} by --ids")

    # ── Progress tracking ────────────────────────────────────────────────────
    tracker = ProgressTracker()
    tracker.set_total(len(products))

    if args.retry_failed:
        failed = set(tracker.get_failed_ids())
        products = [p for p in products if p["id"] in failed]
        log.info(f"Retrying {len(products)} failed products")

    products = [p for p in products if tracker.get_status(p["id"]) != "success"]
    log.info(f"{len(products)} products pending (already completed excluded)")

    if not products:
        log.info("Nothing to do — all products already listed.")
        return

    # ── Daily limit ──────────────────────────────────────────────────────────
    daily_limit = args.limit if args.limit is not None else TIMING["daily_limit"]
    done_today = tracker.today_count()
    remaining = max(0, daily_limit - done_today)
    if remaining == 0:
        log.info(f"Daily limit reached ({daily_limit}). Run again tomorrow.")
        return
    products = products[:remaining]
    log.info(f"Will process {len(products)} products  "
             f"(limit={daily_limit}, done today={done_today})")

    # ── Connect to Chrome ────────────────────────────────────────────────────
    connector = BrowserConnector(cdp_port=args.cdp_port)
    try:
        browser = connector.connect()
        log.info(f"Connected to Chrome on port {args.cdp_port}")
    except ConnectionError as e:
        log.error(str(e))
        sys.exit(1)

    page = browser.contexts[0].new_page()

    # ── Main loop ────────────────────────────────────────────────────────────
    session_count = 0
    for i, product in enumerate(products):
        pid = product["id"]
        log.info(f"=== [{i+1}/{len(products)}] #{pid}: {product['title']} ===")

        if tracker.should_break(session_count, TIMING["session_break_after"]):
            log.info("Session break — pausing a few minutes...")
            session_break()

        if args.confirm and not args.dry_run:
            input(f"\n  [ENTER to publish #{pid}, Ctrl+C to stop]\n")

        try:
            url = create_listing(page, product, dry_run=args.dry_run)
            tracker.mark_success(pid, fb_url=url)
            session_count += 1
            log.info(f"[{pid}] ✓ success")
        except ListingError as e:
            log.error(f"[{pid}] ListingError: {e}")
            tracker.mark_failed(pid, str(e))
            try:
                screenshot(page, pid, "error")
            except Exception:
                pass
        except Exception as e:
            log.error(f"[{pid}] Unexpected: {e}")
            tracker.mark_failed(pid, str(e))
            try:
                screenshot(page, pid, "unexpected_error")
            except Exception:
                pass

        if i < len(products) - 1:
            log.info("Waiting before next listing...")
            listing_delay()

    # ── Finish ───────────────────────────────────────────────────────────────
    connector.close()
    log.info("All done!")
    tracker.print_status()


if __name__ == "__main__":
    main()
