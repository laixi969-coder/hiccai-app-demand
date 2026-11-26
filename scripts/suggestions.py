#!/usr/bin/env python3
"""Read observed Chinese autocomplete terms from Bilibili's public suggestion feed."""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from public_data import Reader, write_json


def collect(reader, term):
    url = "https://s.search.bilibili.com/main/suggest?" + urlencode({"term": term, "main_ver": "v1", "highlight": 0})
    record = {"term": term, "url": url, "suggestions": []}
    try:
        data = reader.get(url)
        if not isinstance(data, dict) or data.get("code") != 0:
            raise ValueError("suggestions unavailable from this source")
        result = data.get("result")
        if isinstance(result, dict):
            entries = result.get("tag", [])
        elif result == []:
            entries = []
        else:
            raise ValueError("unrecognized suggestions response")
        if not isinstance(entries, list):
            raise ValueError("unrecognized suggestions list")
        for item in entries:
            value = (item.get("value") or item.get("term")) if isinstance(item, dict) else None
            if isinstance(value, str) and value.strip() and value not in record["suggestions"]:
                record["suggestions"].append(value)
        record["status"] = "ok"
    except (OSError, ValueError) as exc:
        record.update(status="unavailable", error=str(exc))
    record["observed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--term", action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    terms = list(dict.fromkeys(s.strip() for s in args.term))
    if any(not term for term in terms):
        parser.error("empty keyword")
    reader = Reader()
    records = [collect(reader, t) for t in terms]
    write_json(args.out, {"source": "Bilibili search suggestions", "queries": records})
    for row in records:
        print(f"{row['term']}\t{row['status']}\t{len(row['suggestions'])}")
    return int(any(row["status"] != "ok" for row in records))


if __name__ == "__main__":
    sys.exit(main())
