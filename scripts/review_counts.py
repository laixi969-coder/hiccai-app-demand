#!/usr/bin/env python3
"""Compute exact star and reviewed-theme denominators from Apple JSON or normalized CSV."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from public_data import write_json


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"{path.name} requires columns {', '.join(sorted(required))}")
        yield from reader


def read_reviews(path):
    if path.suffix.lower() == ".csv":
        records = list(read_csv(path, {"app_id", "review_id", "rating"}))
        apps = {str(row["app_id"]).strip() for row in records}
    else:
        data = json.loads(path.read_text(encoding="utf8"))
        if not isinstance(data, dict) or data.get("kind") != "reviews":
            raise ValueError("expected a review collection from app_store.py")
        apps = {str(app["app_id"]) for app in data["apps"]}
        records = [dict(row, app_id=app["app_id"]) for app in data["apps"] for row in app["reviews"]]
    ratings = {}
    for row in records:
        key = (str(row.get("app_id") or "").strip(), str(row.get("review_id") or "").strip())
        if not all(key):
            raise ValueError("every row needs an app_id and review_id")
        raw = str(row.get("rating") or "").strip()
        if raw not in ("", "1", "2", "3", "4", "5"):
            raise ValueError(f"invalid rating for {key}: {raw}")
        rating = int(raw) if raw else None
        if key in ratings and ratings[key] != rating:
            raise ValueError(f"conflicting ratings for {key}; resolve the versions before counting")
        ratings[key] = rating
    return ratings, apps


def read_labels(path, ratings):
    if path is None:
        return {}
    coded = {}
    for row in read_csv(path, {"app_id", "review_id", "labels"}):
        key = (row["app_id"].strip(), row["review_id"].strip())
        if key not in ratings:
            raise ValueError(f"label refers to unknown review {key}")
        labels = {word.strip() for word in (row["labels"] or "").split("|") if word.strip()}
        if key in coded and coded[key] != labels:
            raise ValueError(f"conflicting label rows for {key}; put all labels on one row")
        coded[key] = labels
    return coded


def summarize(ratings, coded, app_id=None):
    stars, theme_all, theme_low = Counter(), Counter(), Counter()
    total = coded_total = coded_low = 0
    for key, rating in ratings.items():
        if app_id is not None and key[0] != app_id:
            continue
        total += 1
        if rating is not None:
            stars[rating] += 1
        if key not in coded:
            continue
        coded_total += 1
        theme_all.update(coded[key])
        if rating in (1, 2):
            coded_low += 1
            theme_low.update(coded[key])
    rated = sum(stars.values())
    low = stars[1] + stars[2]
    return {
        "unique_reviews": total, "rated_reviews": rated, "missing_rating": total - rated,
        "stars": {str(k): stars[k] for k in range(1, 6)},
        "one_two_star": low, "one_two_star_share_of_rated": round(low / rated, 4) if rated else None,
        "coded_reviews": coded_total, "coded_one_two_star": coded_low,
        "themes": {k: {"in_coded": count, "in_coded_one_two_star": theme_low[k]}
                   for k, count in theme_all.most_common()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviews", required=True, type=Path)
    parser.add_argument("--labels", type=Path, help="CSV of app_id,review_id,labels; separate multiple labels with |")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        ratings, apps = read_reviews(args.reviews)
        labels = read_labels(args.labels, ratings)
        result = {"overall": summarize(ratings, labels),
                  "by_app": {app: summarize(ratings, labels, app) for app in sorted(apps)}}
        if args.out:
            write_json(args.out, result)
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
