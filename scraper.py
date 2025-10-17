#!/usr/bin/env python3
"""
olx_car_cover_scraper / scraper.py
---------------------------------
Usage:
    python scraper.py --url "https://www.olx.in/items/q-car-cover" --output results.csv

What it does:
 - Fetches the OLX search results page for the provided URL (defaults to the example in the README).
 - Parses listing cards and extracts: title, price, location, posted (if available), url, image_url
 - Writes results into CSV (or JSON if you change output extension).
 
Notes & caveats:
 - OLX uses dynamic loading and various markup variants. This script contains fallback selectors but may need
   adjustments depending on the current OLX markup. If listings are loaded via JavaScript after page load,
   consider using Selenium or Playwright instead.
 - Be polite: do not hammer the site. Respect robots.txt and OLX terms of service.
"""
import argparse
import csv
import json
import logging
import re
import time
from typing import List, Dict, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

# basic logger
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("olx_scraper")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}


def fetch_html(url: str, timeout: int = 15) -> Optional[str]:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        resp.raise_for_status()
        return resp.text
    except Exception as e:
        logger.error("Failed to fetch %s: %s", url, e)
        return None


def parse_listings(html: str, base_url: str) -> List[Dict]:
    soup = BeautifulSoup(html, "html.parser")
    results = []

    # Common OLX card patterns (tries several fallbacks)
    selectors = [
        'li[data-testid="listing-grid-item"]',  # hypothetical modern testid
        'div[data-testid="ad-card"]',
        "li.offer",  # older markup
        "div.ad",  # generic fallback
        "div[itemtype='http://schema.org/Product']",
        "a.link"  # very generic last resort
    ]

    cards = []
    for sel in selectors:
        cards = soup.select(sel)
        if cards:
            logger.info("Found %d cards using selector: %s", len(cards), sel)
            break
    if not cards:
        # fallback: find anchors that look like item links
        anchors = soup.find_all("a", href=True)
        candidate = []
        for a in anchors:
            href = a["href"]
            # OLX item links often contain '/item/' or end with a numeric id; heuristic only
            if re.search(r"/item/|/\\d{6,}|/itm/", href):
                candidate.append(a)
        cards = candidate
        logger.info("Fallback found %d candidate anchors", len(cards))

    for card in cards:
        try:
            # card may be an <a> or container. normalize to container soup
            container = card if card.name != "a" else card.parent

            # title
            title_elem = card.select_one("a > h3") or card.select_one("h3") or card.select_one("[data-testid='ad-title']") or card.select_one(".ad__title") or card.select_one("a")
            title = title_elem.get_text(strip=True) if title_elem else None

            # url - get nearest anchor with href
            link = None
            if card.name == "a" and card.get("href"):
                link = card.get("href")
            else:
                a = card.find("a", href=True)
                link = a["href"] if a else None
            if link and not link.startswith("http"):
                link = urljoin(base_url, link)

            # price
            price_elem = card.select_one("[data-testid='ad-price']") or card.select_one(".price") or card.select_one(".ad__price") or card.find(text=re.compile(r"₹|\bINR\b|\d+,\d{3}"))
            price = price_elem.get_text(strip=True) if hasattr(price_elem, "get_text") else (price_elem.strip() if isinstance(price_elem, str) else None)

            # location
            loc_elem = card.select_one(".ad__location") or card.select_one("[data-testid='ad-location']") or card.select_one(".location") or card.find(class_=re.compile("loc|location|city"))
            location = loc_elem.get_text(strip=True) if loc_elem else None

            # image
            img = card.select_one("img")
            image_url = img.get("src") or img.get("data-src") if img else None
            if image_url and image_url.startswith("//"):
                image_url = "https:" + image_url

            # posted / date
            date_elem = card.select_one(".ad__date") or card.select_one("[data-testid='ad-posted']") or card.find(string=re.compile(r"\bago\b|\bhour|\bday|\bmonth", re.I))
            posted = date_elem.get_text(strip=True) if hasattr(date_elem, "get_text") else (date_elem.strip() if isinstance(date_elem, str) else None)

            results.append({
                "title": title,
                "price": price,
                "location": location,
                "posted": posted,
                "url": link,
                "image_url": image_url
            })
        except Exception as e:
            logger.debug("Skipping a card due to parse error: %s", e)
            continue

    return results


def save_csv(items: List[Dict], out_path: str):
    keys = ["title", "price", "location", "posted", "url", "image_url"]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for it in items:
            writer.writerow({k: (it.get(k) or "") for k in keys})
    logger.info("Saved %d rows to %s", len(items), out_path)


def save_json(items: List[Dict], out_path: str):
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    logger.info("Saved %d rows to %s", len(items), out_path)


def main():
    parser = argparse.ArgumentParser(description="OLX search scraper for 'car cover' results (example)")
    parser.add_argument("--url", "-u", default="https://www.olx.in/items/q-car-cover", help="OLX search URL (example: https://www.olx.in/items/q-car-cover)")
    parser.add_argument("--output", "-o", default="results.csv", help="Output filename (csv or json)")
    parser.add_argument("--delay", "-d", default=1.0, type=float, help="Delay (seconds) between requests")
    args = parser.parse_args()

    html = fetch_html(args.url)
    if html is None:
        logger.error("No HTML fetched, exiting.")
        return

    items = parse_listings(html, base_url=args.url)
    logger.info("Parsed %d items", len(items))

    # If there may be pagination JS-based, the user can later extend to request subsequent pages.
    out = args.output.lower()
    if out.endswith(".csv"):
        save_csv(items, args.output)
    else:
        save_json(items, args.output)


if __name__ == "__main__":
    main()
