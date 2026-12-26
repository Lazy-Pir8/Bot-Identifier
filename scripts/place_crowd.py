"""
Which places are full of young accounts and of short writers? Counted over everybody in the newest month read with crowd data,
without names. Writes data/place_crowd.json {subreddit: [share of accounts under about half a year, share of short writers]},
for places with 40 accounts or more. Profile pages are left out: they are names of people. Results: docs/18.

Usage: python scripts/place_crowd.py FOLDER YOUNG_SINCE       YOUNG_SINCE is a month of src/features/account_number.py, such as 2025-04
"""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.features.account_number import _SEEN

LEAST = 40

if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    folder, limit = Path(sys.argv[1]), dict(_SEEN)[sys.argv[2]]
    files = [str(f) for f in sorted(folder.glob("crowd_[0-9]*.parquet"))]
    files = files if (folder / "complete").exists() else files[:-1]
    con = duckdb.connect()
    con.execute(f"SET temp_directory = '{folder.resolve().parent / 'temporary_place_crowd'}'")      # beside the data, where there is space
    con.execute("SET threads = 3; SET memory_limit = '2500MB'; SET preserve_insertion_order = false")
    # base 36 numbers without leading zeros: the longer one is larger, equal lengths compare like text
    rows = con.execute("""
        SELECT subreddit, count(*) AS n, avg(young::INT), avg((short >= comments / 2)::INT) FROM
        (SELECT subreddit, who, bool_or(length(number) > length('t2_' || $1) OR (length(number) = length('t2_' || $1) AND number > 't2_' || $1)) AS young, sum(short) AS short, sum(comments) AS comments
         FROM read_parquet($2) WHERE number IS NOT NULL AND subreddit NOT ILIKE 'u!_%' ESCAPE '!' GROUP BY 1, 2) GROUP BY 1 HAVING count(*) >= $3 ORDER BY 1""", [limit, files, LEAST]).fetchall()
    (ROOT / "data" / "place_crowd.json").write_text(json.dumps({"month": folder.name[-7:], "young since": sys.argv[2], "places": {s: [round(y, 3), round(k, 3)] for s, _, y, k in rows}}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(len(files), "pieces,", len(rows), "places,", (ROOT / "data" / "place_crowd.json").stat().st_size // 1000, "kB")
