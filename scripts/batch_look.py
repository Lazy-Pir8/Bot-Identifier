"""
A closer look at large batches, without names: when they were made, when they first wrote, how much, how long, where else.
Factories and harmless waves of new people should look different. Results: docs/18. Usage: python scripts/batch_look.py FOLDER [PLACE ...]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from batches import build

if __name__ == "__main__":
    folder, only = Path(sys.argv[1]), sys.argv[2:]
    con = build(folder)
    files = [str(f) for f in sorted(folder.glob("crowd_[0-9]*.parquet"))][:-1]
    con.execute("CREATE TABLE listed AS SELECT hash(unnest(?)) AS who", [[a for a, s in bouncer_list.names().items() if s == "banned"]])
    con.execute("CREATE TABLE big AS SELECT * FROM cell WHERE n >= 12 AND n >= 10 * expected")
    con.execute("CREATE TABLE m AS SELECT subreddit AS place, born, who FROM seat JOIN big USING (subreddit, born)")
    con.execute("""CREATE TABLE act AS SELECT who, subreddit, sum(comments) AS c, sum(characters) AS ch, sum(short) AS sh, sum(answers_posts) AS ap, min(first) AS first, count(*) AS pieces
                   FROM read_parquet(?) WHERE who IN (SELECT who FROM m) GROUP BY 1, 2""", [files])
    rows = con.execute("""SELECT place, strftime(make_timestamp(born::BIGINT * 3600000000), '%Y-%m-%d %H') AS made, count(*) AS n, round(avg((who IN (SELECT who FROM listed))::INT), 2) AS listed,
        round(median(total), 1), round(avg((total = 1)::INT), 2), round(median(len)), round(median(spots), 1), round(median(wait), 1), round(quantile_cont(first / 3600, .75) - quantile_cont(first / 3600, .25), 1), round(avg(ap), 2)
        FROM m JOIN (SELECT who, sum(c) AS total, sum(ch) / sum(c) AS len, count(*) AS spots, sum(ap) / sum(c) AS ap FROM act GROUP BY 1) t USING (who)
        JOIN (SELECT who, subreddit AS place, first, first / 3600.0 AS f FROM act) h USING (who, place), LATERAL (SELECT f - born AS wait) GROUP BY place, born ORDER BY n DESC""").fetchall()
    rows = [r for r in rows if not only or r[0] in only]
    print(len(rows), "batches of 12 or more. place | made (UTC) | accounts | on the list | comments each | only one comment | characters | places each | hours from creation to first comment there | spread of these first comments in hours (middle half) | answers posts")
    for r in rows[:45]:
        print("  ", " | ".join(map(str, r)))
