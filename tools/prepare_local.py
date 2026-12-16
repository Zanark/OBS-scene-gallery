"""Restore the creator's private values into a locally prepared KardboardCode import.

The public pack blanks browser-widget URLs and replaces the absolute starting-soon image path.
On the creator's own machine this rewrites a prepared JSON (never the published pack) with the
original values, read by source UUID from the original collections. Output stays in output/,
which is git-ignored.
"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "output" / "ready-to-import" / "kardboard-code" / "kardboard-code.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared", type=Path, nargs="?", default=DEFAULT)
    args = parser.parse_args()
    snapshot = json.loads((ROOT / "Streaming" / "legacy" / "kardboard-code.json").read_text(encoding="utf-8"))
    import_legacy = __import__("import_legacy")
    originals = {}
    for name in ("Video", "Stream"):
        data = json.loads((import_legacy.DEFAULT / f"KardboardCode_{name}.json").read_text(encoding="utf-8"))
        for src in data["sources"]:
            originals.setdefault(src["uuid"], src)
    collection = json.loads(args.prepared.read_text(encoding="utf-8"))
    by_uuid = {s["uuid"]: s for s in collection["sources"]}
    restored = 0
    for entry in snapshot["removedPrivateValues"]:
        value = originals[entry["uuid"]]["settings"][entry["key"]]
        if entry["key"] == "file" and not Path(value).exists():
            print(f"Kept packaged stand-in for {entry['name']}: {value} is missing")
            continue
        by_uuid[entry["uuid"]]["settings"][entry["key"]] = value
        restored += 1
    args.prepared.write_text(json.dumps(collection, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Restored {restored} private values into {args.prepared}")


if __name__ == "__main__":
    main()
