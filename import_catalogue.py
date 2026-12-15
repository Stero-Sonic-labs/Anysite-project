"""
Load the repo's tool CSVs into the database.

The CSVs ship with different column names than import_csv.py expects, and their
descriptions are too long for the column limits, so this maps them onto the
ingest_tool() contract instead of duplicating it.

Usage:  python import_catalogue.py [--db path] [--quiet]
"""
import argparse
import csv
import os
import re
import sys
import time

SOURCES = [
    "4ktools.csv",
    "futuretools_full_safe_with_tags.csv",
    "student_tools_curated.csv",
    "new tool.csv",
]

_PRICING = {
    "free": "Free",
    "freemium": "Freemium",
    "paid": "Paid",
    "open source": "Free",
    "open_source": "Free",
    "free trial": "Freemium",
    "contact for pricing": "Paid",
}


def _pick(row, *keys):
    for k in keys:
        v = (row.get(k) or "").strip()
        if v:
            return v
    return ""


def _short(text, limit):
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].rstrip()


def _normalise(row):
    """Map a row from any of the CSVs onto ingest_tool's shape."""
    name = _pick(row, "name", "Name")
    website = _pick(row, "website", "external_url", "tool_page_url")
    blurb = _pick(row, "description", "short_description", "Description")
    long_desc = _pick(row, "long_description", "description")
    category = _pick(row, "categories", "category", "Category").split(",")[0].strip()
    pricing = _pick(row, "pricing", "Pricing").lower()
    tags = _pick(row, "tags")

    description = long_desc or blurb
    if len(description) < 10:  # validator floor; give it something to say
        description = f"{blurb}. {description}".strip()

    return {
        "name": _short(name, 100),
        "website": website[:200],
        "short_description": _short(blurb or description, 200),
        "description": description[:5000],
        "category": (category or "Other")[:50],
        "pricing": _PRICING.get(pricing, pricing.title() if pricing else "Unknown")[:20],
        "logo": _pick(row, "logo") or "🔧",
        "tags": [t.strip() for t in re.split(r"[,;]", tags) if t.strip()][:20],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", help="SQLALCHEMY_DATABASE_URI to import into")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    if args.db:
        os.environ["DATABASE_URL"] = args.db
    if not os.environ.get("SECRET_KEY"):
        os.environ["SECRET_KEY"] = "import-only"

    here = os.path.dirname(os.path.abspath(__file__))
    os.chdir(here)

    from app import app  # noqa: E402  (needs env above)
    from models import db, Tool  # noqa: E402
    from ingestion import ingest_tool  # noqa: E402

    started = time.time()
    added = skipped = failed = 0
    reasons = {}

    with app.app_context():
        seen = {t.name.lower() for t in Tool.query.with_entities(Tool.name).all()}
        before = len(seen)

        for path in SOURCES:
            if not os.path.exists(path):
                print(f"missing: {path}")
                continue
            with open(path, encoding="utf-8", errors="replace") as fh:
                for row in csv.DictReader(fh):
                    data = _normalise(row)
                    if not data["name"] or not data["website"]:
                        skipped += 1
                        continue
                    key = data["name"].lower()
                    if key in seen:  # CSV sources overlap heavily
                        skipped += 1
                        continue
                    result, ok = ingest_tool(data)
                    if ok:
                        seen.add(key)
                        added += 1
                    else:
                        failed += 1
                        reasons[result.get("error", "?")] = reasons.get(result.get("error", "?"), 0) + 1
            if not args.quiet:
                print(f"{path}: running total added={added} skipped={skipped} failed={failed}")

        total = Tool.query.count()
        print(f"\nadded {added} (db had {before}) | skipped {skipped} | failed {failed} | db now {total}")
        for r, n in sorted(reasons.items(), key=lambda x: -x[1]):
            print(f"  {n:>5}  {r}")
        print(f"elapsed {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()
