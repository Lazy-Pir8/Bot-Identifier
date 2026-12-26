"""
Factories: all accounts of one creation hour that sit in batches of 5 or more. Did they wait before they wrote, or come at once like
people who sign up to ask something? Without names. Results: docs/18. Usage: python scripts/factories.py FOLDER
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from batches import build

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    con = build(folder)
    files = [str(f) for f in sorted(folder.glob("crowd_[0-9]*.parquet"))][:-1]
    con.execute("CREATE TABLE listed AS SELECT hash(unnest(?)) AS who", [[a for a, s in bouncer_list.names().items() if s == "banned"]])
    con.execute("CREATE TABLE m AS SELECT subreddit, born, who FROM seat JOIN cell USING (subreddit, born) WHERE n >= 5 AND n >= 10 * expected")
    con.execute("CREATE TABLE act AS SELECT who, sum(comments) AS c, sum(characters) / sum(comments) AS len, count(DISTINCT subreddit) AS places, min(first) / 3600.0 AS f FROM read_parquet(?) WHERE who IN (SELECT who FROM m) GROUP BY 1", [files])
    con.execute("""CREATE TABLE b AS SELECT subreddit, born, count(*) AS n, median(f - born) AS wait, avg((who IN (SELECT who FROM listed))::INT) AS listed FROM m JOIN act USING (who) GROUP BY 1, 2""")
    print("batches of 5 or more, by the median time from creation to the first comment we see. batches | accounts | on the list | batches with nobody on the list")
    for name, rule in (("under 6 hours", "wait < 6"), ("6 to 48 hours", "wait >= 6 AND wait < 48"), ("2 to 14 days", "wait >= 48 AND wait < 336"), ("longer", "wait >= 336")):
        print(f"  {name:14s}", *con.execute(f"""SELECT (SELECT count(*) FROM b WHERE {rule}), count(DISTINCT who), round(count(DISTINCT who) FILTER (who IN (SELECT who FROM listed)) / count(DISTINCT who), 3),
            (SELECT count(*) FROM b WHERE {rule} AND listed = 0) FROM m JOIN b USING (subreddit, born) WHERE {rule}""").fetchone(), sep=" | ")
    print("largest creation hours, waves of under 6 hours left out: made (UTC) | accounts | on the list | places with a batch | comments each | characters: median, middle half | places each | largest batches")
    for r in con.execute("""SELECT strftime(make_timestamp(m.born::BIGINT * 3600000000), '%Y-%m-%d %H'), count(DISTINCT who) AS k, round(count(DISTINCT who) FILTER (who IN (SELECT who FROM listed)) / count(DISTINCT who), 2), count(DISTINCT m.subreddit),
            median(c), round(median(len)), round(quantile_cont(len, .25)) || '-' || round(quantile_cont(len, .75)), median(places), (SELECT string_agg(subreddit, ', ' ORDER BY n DESC) FROM (SELECT * FROM b x WHERE x.born = m.born ORDER BY n DESC LIMIT 4))
            FROM m JOIN b USING (subreddit, born) JOIN act USING (who) WHERE wait >= 6 GROUP BY m.born ORDER BY k DESC LIMIT 30""").fetchall():
        print("  ", " | ".join(map(str, r)))
    cats = "SELECT DISTINCT who FROM m JOIN b USING (subreddit, born) WHERE subreddit = 'cats' AND wait >= 48 AND born > (SELECT max(born) FROM seat) - 24 * 30"
    print("r/cats, batches made in the last 30 days that waited 2 days or more: accounts, on the list:", con.execute(f"SELECT count(*), sum((who IN (SELECT who FROM listed))::INT) FROM ({cats})").fetchone())
