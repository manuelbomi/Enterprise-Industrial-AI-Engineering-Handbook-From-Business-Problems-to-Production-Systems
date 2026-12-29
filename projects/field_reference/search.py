"""Search locally curated troubleshooting records; no retrieval model needed."""
import argparse
import json
import re
from pathlib import Path

CATALOG = Path(__file__).with_name("catalog.json")


def tokens(text):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def search(query="", *, volume=None):
    """Rank exact token matches; all query tokens must match.

    Explicit zero matches is safer than guessing a high-impact remedy. This is
    an index, not a diagnostic inference engine. Use the source guide next.
    """
    rows = json.loads(CATALOG.read_text())
    wanted = tokens(query)
    result = []
    for row in rows:
        if volume is not None and row["volume"] != volume:
            continue
        if wanted <= tokens(" ".join([row["symptom"], row["technologies"], row["first_check"]])):
            result.append(row)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--volume", type=int, choices=range(1,16))
    args = parser.parse_args()
    rows = search(args.query, volume=args.volume)
    print(json.dumps(rows, indent=2) if rows else "No matching entry; consult the index or escalate.")


if __name__ == "__main__":
    main()
