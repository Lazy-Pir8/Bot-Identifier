"""
Writes data/batches.json for the detector: every alike batch (the rule of batch_alike.py) as subreddit and hours of creation.
No accounts, no names. Subreddits named like a known account are left out. Results: docs/18.

Usage: python scripts/batch_table.py     from all finished months with batches_alike.parquet
"""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from batch_alike import RULE
from labelled_sets import load

if __name__ == "__main__":
    known = {a.lower() for s in load().values() for g in s.values() for a in g} | {a.lower() for a in bouncer_list.names()}
    files = [str(f) for f in sorted((ROOT / "data" / "external").glob("stream_*/batches_alike.parquet"))]
    rows = duckdb.connect().execute(f"SELECT subreddit, list_sort(list(DISTINCT born)) FROM read_parquet(?) WHERE {RULE} GROUP BY 1 ORDER BY 1", [files]).fetchall()
    places = {s: h for s, h in rows if s.lower() not in known}
    (ROOT / "data" / "batches.json").write_text(json.dumps({"months": [Path(f).parent.name[-7:] for f in files], "places": places}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(len(places), "places,", sum(map(len, places.values())), "batches;", len(rows) - len(places), "places left out")
