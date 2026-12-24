"""
How fast do people and bots post? Fits and checks the burst gradient, June 2014.
Results are in docs/12, section 5.

Usage: python scripts/fast_posters.py FOLDER   (folder made by identical_comments.py build)
"""
import csv
import sys
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from fit_sleep_rule import load_labels
from src.benchmark import account_key
from src.features.temporal_analyzer import BURST_FULL, BURST_WINDOWS_HOURS, normal_busy_count


def main(folder: str) -> None:
    label, _ = load_labels()
    fast = {r["key"]: r["label"] for r in csv.DictReader(open(ROOT / "data" / "review_fast_posters.csv", encoding="utf-8"))}
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"CREATE VIEW f AS SELECT * FROM read_parquet('{folder}/*.parquet')")
    # Own text only: quoted lines and links are not typed
    con.execute(r"""CREATE TEMP TABLE w AS SELECT author, created_utc AS t, length(regexp_replace(regexp_replace(
            body, '(?m)^\s*(>|&gt;).*$', '', 'g'), 'https?://\S+', '', 'g')) AS chars
        FROM f WHERE author IN (SELECT author FROM f GROUP BY 1 HAVING count(*) >= 20)""")
    inner = ", ".join(f"count(*) OVER (PARTITION BY author ORDER BY t RANGE BETWEEN CURRENT ROW AND {round(h * 3600)} FOLLOWING) AS c{i}"
                      for i, h in enumerate(BURST_WINDOWS_HOURS))
    outer = ", ".join(f"max(c{i})" for i in range(len(BURST_WINDOWS_HOURS)))
    rows = con.execute(f"""SELECT author, max(typed), {outer} FROM (SELECT author, {inner},
        sum(chars) OVER (PARTITION BY author ORDER BY t RANGE BETWEEN CURRENT ROW AND 3600 FOLLOWING) AS typed
        FROM w) GROUP BY 1""").fetchall()
    who = np.array([label.get(account_key(r[0])) or fast.get(account_key(r[0]), "other") for r in rows])
    typed = np.array([r[1] for r in rows], float) / 60
    counts = np.array([r[2:] for r in rows], float)
    normal = np.array([normal_busy_count(h) for h in BURST_WINDOWS_HOURS])
    print("window (h)   99% of accounts   formula   most by a likely person")
    for i, h in enumerate(BURST_WINDOWS_HOURS):
        print(f"{h:>9.2f} {np.percentile(counts[:, i], 99):>15.0f} {normal[i]:>11.0f} {counts[who == 'looks_human', i].max():>14.0f}")
    score = np.clip(np.log(np.maximum((counts / normal).max(axis=1), 1)) / np.log(BURST_FULL), 0, 1)
    for low in (0.5, 0.8, 1.0):
        print(f"burst score >= {low}: {(score >= low).sum()} accounts,", dict(Counter(who[score >= low])))
    print("300+ characters a minute for an hour:", dict(Counter(who[typed >= 300])))
    print("fast accounts reviewed:", dict(Counter(fast.values())))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
