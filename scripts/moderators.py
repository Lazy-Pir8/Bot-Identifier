"""
Can a moderator's comments in other subreddits show that they are human?
Finds accounts that often paste removal messages, then looks at everything else they wrote.
Results are in docs/12, section 7.

Usage: python scripts/moderators.py FOLDER [--show]   (folder made by identical_comments.py build)
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))
from fit_sleep_rule import load_labels
from src.benchmark import account_key

REMOVAL = (r"(your|this) (post|submission|comment|thread|link)[^.]{0,40} (has been|was|have been|is being) "
           r"(automatically )?removed|removed (your|this) (post|submission|comment)")


def main(folder: str, show: bool) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '4GB'")
    con.execute(f"CREATE VIEW f AS SELECT * FROM read_parquet('{folder}/*.parquet')")
    con.execute(f"""CREATE TEMP TABLE m AS SELECT author FROM f GROUP BY 1
        HAVING count(*) >= 20 AND avg(regexp_matches(lower(body), '{REMOVAL}')::INT) >= 0.3""")
    con.execute(f"""CREATE TEMP TABLE c AS
        SELECT author, subreddit, body, regexp_matches(lower(body), '{REMOVAL}') AS removal,
               lower(left(regexp_replace(body, '[^A-Za-z ]', '', 'g'), 25)) AS opening
        FROM f WHERE author IN (SELECT author FROM m)""")
    rows = con.execute("""
        WITH home AS (SELECT DISTINCT author, subreddit FROM c WHERE removal)
        SELECT c.author, count(*), count(*) FILTER (removal),
               count(*) FILTER (h.author IS NULL), count(DISTINCT opening) FILTER (h.author IS NULL),
               list(left(replace(body, chr(10), ' '), 60) ORDER BY hash(body)) FILTER (h.author IS NULL)[1:3],
               list(left(replace(body, chr(10), ' '), 60) ORDER BY hash(body)) FILTER (NOT removal)[1:3],
               count(DISTINCT opening) FILTER (NOT removal)
        FROM c LEFT JOIN home h USING (author, subreddit) GROUP BY 1 ORDER BY 4 DESC""").fetchall()
    label, _ = load_labels()
    print(len(rows), "accounts paste removal messages in at least 30% of their comments")
    bots = {r[0] for r in rows if label.get(account_key(r[0])) == "bot"}
    print("already labelled bots:", len(bots))
    for name, i in (("in subreddits where they remove nothing", 4), ("that are not removal messages, anywhere", 7)):
        passed = {r[0] for r in rows if r[i] >= 5}
        print(f"5+ different comments {name}: {len(passed - bots)} of {len(rows) - len(bots)} others, "
              f"{len(passed & bots)} of {len(bots)} bots {sorted(passed & bots)}")
    if show:
        for r in rows:
            print(label.get(account_key(r[0]), "-"), r[0], *r[1:5], r[5], "||", r[6])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], "--show" in sys.argv)
