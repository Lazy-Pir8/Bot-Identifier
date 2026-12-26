"""
Companions: accounts made in the same hour that also write in the same places, two or more. Counted over everybody, without names.
Compared with BotBouncer's list, and with creation times moved by chance. Groups of companions are the likely factories.
Results: docs/18.

Usage: python scripts/companions.py FOLDER
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from batches import build


def links(folder: Path, shift: int = 0):
    """Table link: a, b, places they share, and how surprising that is: the sum of -ln(share of all accounts that write there)"""
    con = build(folder, shift)
    con.execute("CREATE TABLE weight AS SELECT subreddit, -ln(count(*) / (SELECT count(*) FROM acc)) AS w FROM seat GROUP BY 1")
    con.execute("""CREATE TABLE link AS SELECT x.who AS a, y.who AS b, x.born AS born, count(*) AS places, sum(w) AS w FROM seat x JOIN seat y ON x.born = y.born AND x.subreddit = y.subreddit AND x.who < y.who
        JOIN weight ON weight.subreddit = x.subreddit GROUP BY 1, 2, 3 HAVING count(*) >= 2""")
    con.execute("CREATE TABLE busy AS SELECT who, count(*) AS places FROM seat GROUP BY 1")
    return con


def groups(pairs) -> list[set]:
    up: dict = {}

    def top(x):
        while up.setdefault(x, x) != x:
            up[x] = up[up[x]]
            x = up[x]
        return x
    for a, b in pairs:
        up[top(a)] = top(b)
    out = defaultdict(set)
    for x in list(up):
        out[top(x)].add(x)
    return sorted(out.values(), key=len, reverse=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    RULES = {"2 places": "places >= 2", "3 places": "places >= 3", "4 places": "places >= 4",
             "surprise 14": "w >= 14", "surprise 18": "w >= 18", "surprise 22": "w >= 22",
             "3 places, half of the smaller account's": "places >= 3 AND places >= 0.5 * least", "2 places, half of the smaller account's": "places >= 2 AND places >= 0.5 * least"}
    seen = {}
    for shift in (36, 0):
        con = links(folder, shift)
        con.execute("CREATE TABLE l AS SELECT link.*, least(x.places, y.places) AS least FROM link JOIN busy x ON x.who = a JOIN busy y ON y.who = b")
        seen[shift] = {k: con.execute(f"SELECT count(DISTINCT who) FROM (SELECT a AS who FROM l WHERE {r} UNION ALL SELECT b FROM l WHERE {r})").fetchone()[0] for k, r in RULES.items()}
        if shift:
            con.close()
    con.execute("CREATE TABLE listed AS SELECT hash(unnest(?)) AS who", [[a for a, s in bouncer_list.names().items() if s == "banned"]])
    listed = {w for w, in con.execute("SELECT who FROM acc WHERE who IN (SELECT who FROM listed)").fetchall()}
    print(con.execute("SELECT count(*) FROM acc").fetchone()[0], "accounts,", len(listed), "on the list")
    print("accounts with a companion / with times moved by chance / share chance explains / on the list / groups of 3 or more: groups, accounts, on the list")
    for k, r in RULES.items():
        g = groups(con.execute(f"SELECT a, b FROM l WHERE {r}").fetchall())
        who = set().union(*g) if g else set()
        big = [x for x in g if len(x) >= 3]
        w3 = set().union(*big) if big else set()
        print(f"  {k:42s} {len(who):7,d} / {seen[36][k]:6,d} / {seen[36][k] / max(len(who), 1):4.0%} / {len(who & listed) / max(len(who), 1):6.1%}     {len(big):5d} {len(w3):6,d} {len(w3 & listed) / max(len(w3), 1):6.1%}   largest {[(len(x), round(len(x & listed) / len(x), 2)) for x in big[:8]]}")
