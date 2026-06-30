#!/usr/bin/env python3
"""
Facebook Page Auditor --- Local Playwright script
==================================================
Checks a list of Facebook business pages and flags ones that have:
  - More than 100 followers
  - No posts in the last 6+ months

Usage:
  1. Populate customer-tools/data/facebook_pages.csv with page URLs
  2. python facebook_auditor.py          # First run (needs Facebook login)
  3. python facebook_auditor.py          # Subsequent runs reuse saved login

Input:  data/facebook_pages.csv  (columns: url, business_name, notes)
Output: data/facebook_audit_report.csv

Strategy:
  Load page -> wait for JS render -> extract followers + latest post timestamp.
  Login state is saved locally so you only authenticate once.

Delays:
  - 5-12s random between pages, 2-5s between clicks within a page
  - Navigate timeout: 60s per page
"""

import csv
import json
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PwTimeout

# --- Paths ----------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
STATE_FILE = DATA_DIR / "facebook_state.json"
PAGES_LIST = DATA_DIR / "facebook_pages.csv"
REPORT_FILE = DATA_DIR / "facebook_audit_report.csv"

# --- Timing (seconds) -----------------------------------------------------
DELAY_PAGE_LOAD = (5, 12)       # between navigating to different pages
DELAY_CLICK = (2, 5)            # between UI interactions on one page
NAV_TIMEOUT_MS = 60_000         # per-page navigation timeout


# ---- Helpers --------------------------------------------------------------

def jitter(min_s: float, max_s: float):
    """Sleep a random number of seconds in [min_s, max_s)."""
    time.sleep(random.uniform(min_s, max_s))


def safe_text(page, selector: str, default: str = "") -> str:
    try:
        el = page.query_selector(selector)
        return el.inner_text().strip() if el else default
    except Exception:
        return default


def relative_to_date(text: str):
    """
    Parse Facebook-style timestamps into a datetime.
    Handles: "2h", "3d", "1w", "2 months ago", "June 15, 2025",
             "Yesterday", "Just now", "1m", "2 hrs ago",
             "1 year ago", "10 hrs", "3 yrs"
    Returns datetime or None.
    """
    t = text.strip()
    now = datetime.now()

    # Absolute dates
    for fmt in ("%B %d, %Y", "%B %d %Y", "%b %d, %Y", "%b %d %Y",
                "%d %B %Y", "%d %b %Y"):
        try:
            return datetime.strptime(t, fmt)
        except ValueError:
            continue

    # "Yesterday"
    if re.search(r"yesterday", t, re.IGNORECASE):
        return now - timedelta(days=1)

    # Numeric relative patterns
    patterns = [
        (r"(\d+)\s*(?:min|m)(?:s|\.)?(?:\s+ago)?",     "minutes"),
        (r"(\d+)\s*(?:hr|h|hour)(?:s|\.)?(?:\s+ago)?",  "hours"),
        (r"(\d+)\s*(?:d|day)(?:s|\.)?(?:\s+ago)?",      "days"),
        (r"(\d+)\s*(?:w|wk|week)(?:s|\.)?(?:\s+ago)?",  "weeks"),
        (r"(\d+)\s*(?:month)(?:s|\.)?(?:\s+ago)?",       "months"),
        (r"(\d+)\s*(?:y|yr|year)(?:s|\.)?(?:\s+ago)?",   "years"),
    ]
    for pattern, unit in patterns:
        m = re.search(pattern, t, re.IGNORECASE)
        if m:
            n = max(int(m.group(1)), 1)
            deltas = {
                "minutes": timedelta(minutes=n),
                "hours":   timedelta(hours=n),
                "days":    timedelta(days=n),
                "weeks":   timedelta(weeks=n),
                "months":  timedelta(days=n * 30),
                "years":   timedelta(days=n * 365),
            }
            return now - deltas[unit]

    # "Just now"
    if re.search(r"just now", t, re.IGNORECASE):
        return now

    return None


def extract_followers(page) -> int | None:
    """Try several strategies to find the follower count."""
    try:
        body = page.inner_text("body")
    except Exception:
        return None

    # Strategy 1: "X followers" / "X people follow this"
    for pat in [
        r"([\d,.]+[KkMmBb]?)\s*(?:people\s+)?follower",
        r"([\d,.]+[KkMmBb]?)\s+follow",
    ]:
        m = re.search(pat, body, re.IGNORECASE)
        if m:
            raw = m.group(1).replace(",", "")
            mult = 1
            suffix = raw[-1].upper()
            if suffix == "K":
                mult = 1000
                raw = raw[:-1]
            elif suffix == "M":
                mult = 1_000_000
                raw = raw[:-1]
            elif suffix == "B":
                mult = 1_000_000_000
                raw = raw[:-1]
            try:
                return int(float(raw) * mult)
            except ValueError:
                pass

    # Strategy 2: click "About" link and re-scrape
    try:
        about = page.query_selector('a[href*="about"]')
        if about:
            about.click()
            jitter(*DELAY_CLICK)
            body2 = page.inner_text("body")
            m = re.search(r"([\d,.]+[KkMmBb]?)\s*follower", body2, re.IGNORECASE)
            if m:
                raw = m.group(1).replace(",", "")
                mult = 1
                suffix = raw[-1].upper()
                if suffix == "K":
                    mult = 1000
                elif suffix == "M":
                    mult = 1_000_000
                return int(float(raw.replace(",", "")) * mult)
    except Exception:
        pass

    return None


def extract_last_post_date(page):
    """Try several strategies to find the most recent post timestamp."""
    candidates = []

    # Strategy A: scan body text for timestamp patterns
    try:
        body = page.inner_text("body")
    except Exception:
        body = ""

    for match in re.finditer(
        r"(?:\d+\s*(?:min|m|hr|h|hour|d|day|w|wk|week|month|year|y|yr)"
        r"(?:s|\.)?(?:\s+ago)?|"
        r"Yesterday|"
        r"Just\s+now|"
        r"(?:January|February|March|April|May|June|July|August|September|"
        r"October|November|December)\s+\d{1,2},?\s+\d{4})",
        body,
        re.IGNORECASE,
    ):
        d = relative_to_date(match.group(0))
        if d:
            candidates.append(d)

    # Strategy B: look in specific FB timestamp elements
    for sel in [
        "a[href*='/posts/'] time",
        "a[href*='/posts/'] span",
        'span[data-testid="post_timestamp"]',
        "abbr[data-tooltip-content]",
        "span.x1rg5ohu span",
        "div[role='article'] span.xi81aca",
        "[data-pagelet='root'] a[href*='story'] time",
    ]:
        try:
            els = page.query_selector_all(sel)
            for el in els:
                text = el.inner_text().strip()
                if text and re.search(r"\d", text):
                    d = relative_to_date(text)
                    if d:
                        candidates.append(d)
        except Exception:
            pass

    if candidates:
        candidates.sort(reverse=True)
        return candidates[0]
    return None


def scrape_page(page, url: str) -> dict:
    """Navigate to a Facebook page and extract metrics."""
    result = {
        "url": url,
        "business_name": "",
        "followers": None,
        "last_post_date": None,
        "status": "ok",
        "error": "",
    }

    try:
        page.goto(url, timeout=NAV_TIMEOUT_MS, wait_until="domcontentloaded")
        jitter(*DELAY_CLICK)

        # Page title
        title = safe_text(page, "title")
        result["business_name"] = re.sub(
            r"\s*[-|]\s*Facebook$", "", title
        ).strip()

        # Scroll a bit to trigger lazy loads, then scroll back up
        page.evaluate("window.scrollBy(0, 800)")
        jitter(2, 5)
        page.evaluate("window.scrollTo(0, 0)")
        jitter(2, 4)

        # Follower count
        result["followers"] = extract_followers(page)

        # Last post date
        last_dt = extract_last_post_date(page)
        if last_dt:
            result["last_post_date"] = last_dt.isoformat()

    except PwTimeout:
        result["status"] = "timeout"
        result["error"] = "Page load timed out"
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)[:300]

    return result


def generate_template():
    """Create a skeleton CSV so the user knows the format."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(PAGES_LIST, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "business_name", "notes"])
        w.writerow(["https://www.facebook.com/YourFirstBusinessPage/", "", ""])
        w.writerow(
            ["https://www.facebook.com/profile.php?id=123456789", "", ""]
        )

    print()
    print(f"  Created template: {PAGES_LIST}")
    print("  Add your Facebook page URLs and re-run.")
    print("  (business_name is optional; url is required)")
    print()
    sys.exit(0)


def main():
    # Force UTF-8 for console output (handles emoji on Windows)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    print("=" * 62)
    print("  [FB] Facebook Page Auditor  -  Golden Path SEO")
    print("=" * 62)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # ---- Load input ---------------------------------------------------
    if not PAGES_LIST.exists():
        generate_template()
        return

    with open(PAGES_LIST, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        pages = [r for r in reader if r.get("url", "").strip()]

    if not pages:
        print()
        print("  [!] No rows with a 'url' column found in the CSV.")
        print("      Make sure your CSV has a 'url' column.")
        generate_template()
        return

    print(f"\n  Pages loaded: {len(pages)}")
    print(f"  Input file:  {PAGES_LIST}")
    print()

    # ---- Launch browser ------------------------------------------------
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=False,       # visible browser needed for Facebook login
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars",
            ],
        )

        ctx_kwargs = {
            "viewport": {"width": 1366, "height": 768},
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/149.0.0.0 Safari/537.36"
            ),
        }
        if STATE_FILE.exists():
            print("  [*] Saved login state found")
            ctx_kwargs["storage_state"] = str(STATE_FILE)

        context = browser.new_context(**ctx_kwargs)
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = context.new_page()

        # ---- Login check ------------------------------------------------
        print("\n  [*] Checking Facebook session...")
        page.goto("https://www.facebook.com/", timeout=30_000)
        jitter(3, 6)

        body_preview = (page.inner_text("body") or "")[:600].lower()
        needs_login = ("login" in page.url.lower()
                       or ("email" in body_preview and "password" in body_preview))

        if needs_login:
            print()
            print("  " + "-" * 56)
            print("  |  Facebook login required!                     |")
            print("  |  The browser is open. Log in manually,        |")
            print("  |  then press Enter here.                       |")
            print("  |  Login state will be saved for next time.     |")
            print("  " + "-" * 56)
            input("  -> Press Enter after logging in: ")
            jitter(2, 4)
            context.storage_state(path=str(STATE_FILE))
            print("  [*] Login state saved!")
        else:
            print("  [*] Session looks good (no login needed)")

        # ---- Audit pages -----------------------------------------------
        results = []
        total = len(pages)

        for i, p in enumerate(pages, 1):
            url = p["url"].strip()
            biz = p.get("business_name", "").strip() or url.split("/")[-1]

            print(f"\n  [{i:3}/{total}] {biz}")
            print(f"          {url}")

            result = scrape_page(page, url)
            results.append(result)

            fw = result["followers"]
            lp = result["last_post_date"]

            if fw is not None:
                print(f"          Followers: {fw:>8,}")
            else:
                print(f"          Followers: ---")

            inactive = False
            if lp:
                lp_dt = datetime.fromisoformat(lp)
                since = datetime.now() - timedelta(days=180)
                inactive = lp_dt < since
                age_days = (datetime.now() - lp_dt).days
                print(f"          Last post: {lp[:10]}  ({age_days} days ago)")
            else:
                age_days = float("inf")
                print(f"          Last post: ---  (could not detect)")

            big_fw = fw is not None and fw >= 100
            if big_fw and inactive:
                print(f"          ** MATCH! >100 followers & inactive >6mo **")
            elif big_fw:
                print(f"          - Followers OK, but active recently")
            elif inactive:
                print(f"          - Inactive, but <100 followers")
            else:
                print(f"          - Not a match")

            if i < total:
                delay = random.uniform(*DELAY_PAGE_LOAD)
                print(f"          Waiting {delay:.0f}s before next page...")
                time.sleep(delay)

        # ---- Save report ------------------------------------------------
        with open(REPORT_FILE, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow([
                "business_name", "url", "followers", "last_post_date",
                "days_since_post", "matched", "status", "error",
            ])
            for r in results:
                days_since = ""
                matched_flag = "NO"
                if r["last_post_date"]:
                    lp_dt = datetime.fromisoformat(r["last_post_date"])
                    days_since = str((datetime.now() - lp_dt).days)
                    big_fw = r["followers"] is not None and r["followers"] >= 100
                    inact = (datetime.now() - lp_dt).days >= 180
                    if big_fw and inact:
                        matched_flag = "YES"
                w.writerow([
                    r["business_name"],
                    r["url"],
                    r["followers"],
                    r["last_post_date"],
                    days_since,
                    matched_flag,
                    r["status"],
                    r["error"],
                ])

        # ---- Summary ----------------------------------------------------
        matched_pages = [
            r for r in results
            if r["followers"] is not None and r["followers"] >= 100
            and r["last_post_date"]
            and (datetime.now() - datetime.fromisoformat(r["last_post_date"])).days >= 180
        ]
        errors = [r for r in results if r["status"] != "ok"]
        no_data = [
            r for r in results
            if r["followers"] is None or not r["last_post_date"]
        ]

        print()
        print("=" * 62)
        print("  AUDIT COMPLETE")
        print(f"  Pages checked:       {len(results)}")
        print(f"  MATCHED (target):   {len(matched_pages)}")
        print(f"  No data found:      {len(no_data)} (check URLs manually)")
        print(f"  Errors / timeouts:  {len(errors)}")
        print(f"\n  Report: {REPORT_FILE}")
        print("=" * 62)

        browser.close()


if __name__ == "__main__":
    main()