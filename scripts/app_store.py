#!/usr/bin/env python3
"""Collect storefront-specific Apple search results and recent public reviews."""

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from public_data import Reader, write_json


def search(reader, country, term, limit):
    query = urlencode({"term": term, "country": country, "entity": "software", "limit": limit})
    url = "https://itunes.apple.com/search?" + query
    result = {"term": term, "source_url": url, "apps": []}
    try:
        payload = reader.get(url)
        if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
            raise ValueError("unrecognized search response")
        entries = payload["results"]
        result["source_rows"] = len(entries)
        for position, item in enumerate(entries, 1):
            if not isinstance(item, dict) or not item.get("trackId") or not item.get("trackName"):
                continue
            app_id = str(item["trackId"])
            result["apps"].append({
                "position": position, "app_id": app_id, "name": item["trackName"],
                "store_url": item.get("trackViewUrl") or f"https://apps.apple.com/{country}/app/id{app_id}",
                "publisher": item.get("sellerName"), "genre": item.get("primaryGenreName"),
                "rating_count": item.get("userRatingCount"), "average_rating": item.get("averageUserRating") or None,
                "last_update": item.get("currentVersionReleaseDate"), "version": item.get("version"),
                "download_price": item.get("price"), "currency": item.get("currency"),
                "description_excerpt": (item.get("description") or "")[:320],
            })
        result["status"] = "ok" if len(result["apps"]) == len(entries) else "partial"
    except (OSError, ValueError) as exc:
        result.update(status="unavailable", error=str(exc))
    return result


def label(entry, key):
    value = entry.get(key)
    return str(value.get("label") or "") if isinstance(value, dict) else ""


def reviews(reader, country, app_id, limit):
    rows, pages, seen = [], [], set()
    result = {"app_id": app_id, "requested": limit, "pages": pages, "reviews": rows}
    reason, status = "page_limit", "ok"
    for page in range(1, 11):
        url = f"https://itunes.apple.com/{country}/rss/customerreviews/page={page}/id={app_id}/sortBy=mostRecent/json"
        fetched = {"page": page, "url": url}
        pages.append(fetched)
        try:
            data = reader.get(url)
            feed = data.get("feed") if isinstance(data, dict) else None
            if not isinstance(feed, dict) or not any(k in feed for k in ("entry", "id", "link")):
                raise ValueError("unrecognized review feed")
            entries = feed.get("entry", [])
            if isinstance(entries, dict):
                entries = [entries]
            if not isinstance(entries, list):
                raise ValueError("unrecognized review entries")
        except (OSError, ValueError) as exc:
            fetched.update(status="unavailable", error=str(exc))
            status = "partial" if rows else "unavailable"
            reason = "request_failed"
            break
        fetched.update(status="ok", source_rows=len(entries))
        old_count, rated_rows = len(rows), 0
        for entry in entries:
            if not isinstance(entry, dict) or not label(entry, "im:rating"):
                continue  # Some feeds also contain an app description entry.
            rated_rows += 1
            review_id, rating = label(entry, "id"), label(entry, "im:rating")
            if not review_id or rating not in ("1", "2", "3", "4", "5"):
                status = "partial"
                continue
            if review_id in seen:
                continue
            seen.add(review_id)
            rows.append({
                "review_id": review_id, "rating": int(rating), "updated": label(entry, "updated"),
                "version": label(entry, "im:version"), "title": label(entry, "title"),
                "text": label(entry, "content"), "source_page": page,
            })
            if len(rows) == limit:
                break
        fetched["added"] = len(rows) - old_count
        if len(rows) == limit:
            reason = "requested_limit"
            break
        if not entries or not rated_rows:
            reason = "end_of_feed"
            break
        if not fetched["added"]:
            status, reason = "partial", "no_new_ids"
            break
        links = feed.get("link", [])
        if isinstance(links, dict):
            links = [links]
        next_page = any(isinstance(link, dict) and isinstance(link.get("attributes"), dict)
                        and link["attributes"].get("rel") == "next" for link in links)
        if not next_page and len(entries) < 50:
            reason = "end_of_feed"
            break
    result.update(status=status, stop_reason=reason, returned=len(rows))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    s = modes.add_parser("search", help="record the order returned by Apple's search service")
    s.add_argument("--term", action="append", required=True)
    s.add_argument("--limit", type=int, default=10)
    r = modes.add_parser("reviews", help="fetch recent written reviews for selected app IDs")
    r.add_argument("--app-id", action="append", required=True)
    r.add_argument("--limit", type=int, default=500, help="maximum recent reviews per app")
    for sub in (s, r):
        sub.add_argument("--country", required=True, help="two-letter storefront code")
        sub.add_argument("--out", type=Path, required=True, help="destination JSON file")
    args = parser.parse_args()
    country = args.country.lower().strip()
    if not re.fullmatch("[a-z]{2}", country):
        parser.error("use a two-letter storefront code, e.g. cn or us")
    is_search = args.mode == "search"
    upper = 200 if is_search else 500
    if not 1 <= args.limit <= upper:
        parser.error(f"limit must be between 1 and {upper}")
    values = list(dict.fromkeys(x.strip() for x in (args.term if is_search else args.app_id)))
    if any(not x for x in values):
        parser.error("empty keyword or app ID")
    if not is_search and any(not re.fullmatch("[1-9][0-9]*", x) for x in values):
        parser.error("app IDs must be positive numeric IDs")
    reader = Reader()
    section = "queries" if is_search else "apps"
    report = {"kind": args.mode, "country": country, "limit": args.limit,
              "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    fetch = search if is_search else reviews
    report[section] = [fetch(reader, country, value, args.limit) for value in values]
    report["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    write_json(args.out, report)
    for row in report[section]:
        name = row["term"] if is_search else row["app_id"]
        count = len(row["apps"]) if is_search else row["returned"]
        print(f"{name}\t{row['status']}\t{count}")
    return int(any(row["status"] != "ok" for row in report[section]))


if __name__ == "__main__":
    sys.exit(main())
