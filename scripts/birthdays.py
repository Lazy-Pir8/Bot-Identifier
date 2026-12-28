"""
Were many banned accounts made on the same few days, long before they were banned? Counts of creation days, hours and account numbers,
beside random accounts. Prints dates and numbers, no names. Results: docs/18, section 29.

Usage: python scripts/birthdays.py MONTH ...
"""
import sys
import time
from collections import Counter
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from src.features.account_number import created
from style_pairs import FIRST


def main(month: str) -> None:
    d = ROOT / "data" / "external" / f"stream_{month}"
    rows = duckdb.execute("""SELECT author, any_value(author_fullname), any_value("group") = 'random', max(created_utc) FROM read_parquet(?) AS o JOIN read_parquet(?) AS s USING (author)
        WHERE "group" IN ('random', 'BotBouncer list, banned') GROUP BY 1 HAVING count(*) >= 10""", [str(d / "own_kept.parquet"), str(d / "signals.parquet")]).fetchall()
    born = [(created(n), int(n[3:], 36), r, last) for _, n, r, last in rows if n and created(n)]
    early = [r for t, _, r, _ in born if t <= FIRST]
    print(f"\n{month}: {len(rows)} accounts, {len(born)} with a number; {sum(not r for r in early)} banned and {sum(early)} random ones are too old for a sure date and left out")
    born = [b for b in born if b[0] > FIRST]
    for name, want in (("banned", False), ("random", True)):
        for text, low, high in (("under 180 days", 0, 180), ("180 days to 2 years", 180, 730), ("over 2 years", 730, 1e5)):
            u = [(t, i) for t, i, r, last in born if r == want and low <= (last - t) / 86400 < high]
            days = Counter(int(t // 86400) for t, _ in u).most_common(8)
            hours = Counter(int(t // 3600) for t, _ in u)
            ids = np.sort([i for _, i in u])
            near = np.mean(np.diff(ids) < 1000) if len(ids) > 1 else 0
            print(f"  {name}, {text:20s} {len(u):6d} | in an hour with 5 or more of them {sum(c for c in hours.values() if c >= 5) / max(len(u), 1):6.1%} | next number under 1,000 away {near:6.1%} | "
                  + ", ".join(f"{time.strftime('%Y-%m-%d', time.gmtime(k * 86400))}: {c}" for k, c in days[:6]))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for m in sys.argv[1:]:
        main(m)
