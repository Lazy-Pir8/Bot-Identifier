"""
Which part of the detector flags random accounts: the learned model alone, or the rules around it? By length of comments.
Uses the answers compare_versions.py saved. Results: docs/18, section 22.

Usage: python scripts/who_flags.py NEW.json MONTH_FOLDER
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]


def _model(part):
    from src.models.learned import learned_score
    return [(a, (s := learned_score(c)) is not None and bool(s.bot)) for a, c in part]


def main(file: str, folder: Path) -> None:
    rows = {r[1]: r for r in json.loads(Path(file).read_text(encoding="utf-8"))}
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2GB'")
    path = str(folder / "own_kept.parquet")
    number = "author_fullname" if any(c == "author_fullname" for c, *_ in con.execute("DESCRIBE SELECT * FROM read_parquet(?)", [path]).fetchall()) else "NULL"
    hist: dict = {}
    for a, b, s, t, p, l, own, full in con.execute(f"""SELECT author, body, subreddit, created_utc, parent_id, link_id, is_submitter, {number} FROM read_parquet(?) WHERE author IN (SELECT unnest(?))
            QUALIFY row_number() OVER (PARTITION BY author ORDER BY created_utc DESC) <= 1000 ORDER BY created_utc DESC""", [path, list(rows)]).fetchall():
        hist.setdefault(a, []).append({"body": b, "subreddit": s, "created_utc": float(t), "parent_id": p, "submission_id": l, "is_submitter": own, "author_fullname": full})
    items = list(hist.items())
    with ProcessPoolExecutor(4) as pool:
        model = {a: m for part in pool.map(_model, [items[k::16] for k in range(16)]) for a, m in part}
    print(f"{folder.name}: share called BOT.  {'':14s} accounts   whole detector   model alone   only the rules   only the model")
    for name, inside in (("all", lambda x: True), ("median under 40", lambda x: x < 40), ("40 to 100", lambda x: 40 <= x < 100), ("100 and more", lambda x: x >= 100)):
        for group in ("banned", "random"):
            got = np.array([(r[2] == "BOT", model[a]) for a, r in rows.items() if a in model and inside(r[4]) and r[0] == (group == "random")])
            d, m = got.T
            print(f"  {name:18s} {group} {'':12s} {len(got):6d}   {d.mean():12.1%}   {m.mean():11.1%}   {(d & ~m).mean():12.1%}   {(m & ~d).mean():12.1%}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]))
