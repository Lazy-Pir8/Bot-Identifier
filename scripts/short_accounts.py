"""
Accounts whose typical comment is under 40 characters: how do banned ones differ from random ones?
Behaviour that needs no long text: speed, reaction time to posts, repetition, the same threads as
other banned accounts. Results: docs/17.

Usage: python scripts/short_accounts.py build FOLDER    a stream_month.py folder. Writes short.parquet
       python scripts/short_accounts.py look            each measurement alone, on two halves
"""
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import bouncer_list
from word_analysis import auc, half

OUT = ROOT / "data" / "external" / "bot_lab" / "short.parquet"
LEAST = 15
EMOJI = "[\\x{1F300}-\\x{1FAFF}\\x{2600}-\\x{27BF}\\x{2764}]"


def build(folder: Path) -> None:
    con = duckdb.connect()
    con.execute("SET threads = 6; SET memory_limit = '5GB'; SET preserve_insertion_order = false")
    con.execute(f"SET temp_directory = '{folder / 'temporary'}'; SET max_temp_directory_size = '1GB'")
    files = [str(f) for f in sorted(folder.glob("own_*.parquet"))][:-1]
    names = bouncer_list.names()
    con.execute("CREATE TABLE names AS SELECT unnest(?) AS author, unnest(?) AS outcome", [list(names), list(names.values())])
    con.create_function("half", half, ["VARCHAR"], "INTEGER")
    con.execute(f"""CREATE TABLE acc AS SELECT author, CASE WHEN any_value(outcome) = 'banned' THEN 'banned' ELSE 'random' END AS kind, count(DISTINCT id) AS n
        FROM read_parquet(?) LEFT JOIN names USING (author) GROUP BY 1
        HAVING n BETWEEN {LEAST} AND 1500 AND (any_value(outcome) = 'banned' OR (any_value(outcome) IS NULL AND NOT bool_or(labelled)))""", [files])
    con.execute("CREATE TABLE own AS SELECT DISTINCT ON (id) id, author, body, subreddit, created_utc AS t, parent_id, link_id, score, is_submitter, coalesce(edited, false) AS edited "
                "FROM read_parquet(?) SEMI JOIN acc USING (author) WHERE body NOT IN ('[deleted]', '[removed]')", [files])
    print(con.sql("SELECT kind, count(*) AS accounts, sum(n) AS comments FROM acc GROUP BY 1"))
    # Post numbers grow with time, so a post's number tells when it was made. The clock: earliest comment per block of numbers.
    con.create_function("number", lambda s: int(s, 36), ["VARCHAR"], "BIGINT")
    con.execute("CREATE TABLE posts AS SELECT link_id, number(link_id[4:]) AS k, min(t) AS first FROM own GROUP BY 1")
    k, first = (np.array(x) for x in zip(*con.execute("SELECT k, first FROM posts ORDER BY k").fetchall()))
    block = 400
    edge = [(int(k[i]), int(np.quantile(first[i:i + block], 0.02))) for i in range(0, len(k) - block, block)]
    kk, tt = np.array([e[0] for e in edge]), np.maximum.accumulate(np.array([e[1] for e in edge]))
    born = np.interp(k, kk, tt)
    con.execute("CREATE TABLE born AS SELECT unnest(?) AS k, unnest(?) AS made", [k.tolist(), born.tolist()])
    con.execute("CREATE TABLE posted AS SELECT link_id, made FROM posts JOIN born USING (k)")
    con.execute("CREATE TABLE halves AS SELECT author, kind, half(author) AS h FROM acc")
    # Posts visited by banned accounts of each half
    con.execute("CREATE TABLE visits AS SELECT link_id, count(DISTINCT author) FILTER (kind = 'banned' AND h = 0) AS a, count(DISTINCT author) FILTER (kind = 'banned' AND h = 1) AS b FROM own JOIN halves USING (author) GROUP BY 1")
    con.execute(f"""CREATE TABLE steps AS SELECT *, lower(trim(body)) AS text, t - lag(t) OVER w AS gap,
        lag(link_id) OVER w = link_id AS same_post FROM own WINDOW w AS (PARTITION BY author ORDER BY t, id)""")
    con.execute(f"""CREATE TABLE f AS SELECT author, any_value(kind) AS kind, any_value(h) AS h, count(*) AS n, median(length(body)) AS "text: median length",
        avg((length(body) < 40)::INT) AS "text: under 40", stddev_pop(length(body)) / avg(length(body)) AS "text: length spread",
        count(DISTINCT text) / count(*) AS "text: different", max_by_count AS "text: most used comment",
        avg(regexp_matches(body, '{EMOJI}')::INT) AS "text: emoji", avg(regexp_matches(body, '(?i)\\b(dm|dms|pm|message me|my profile|check (my )?(bio|profile)|telegram|snap|add me|hit me up|inbox)\\b')::INT) AS "text: asks for contact",
        avg(regexp_matches(body, 'https?://')::INT) AS "text: link", avg(regexp_matches(body, '^\\s')::INT) AS "text: starts with a space",
        avg(regexp_matches(body, '\\?')::INT) AS "text: question", avg(regexp_matches(body, '\\d')::INT) AS "text: number",
        avg(regexp_matches(body, '^[a-z]')::INT) AS "text: starts small", avg(regexp_matches(trim(body), '[.!?]$')::INT) AS "text: ends with a mark",
        avg(regexp_matches(body, '(?i)\\b(i|my|me|i''m)\\b')::INT) AS "text: speaks of itself", avg(edited::INT) AS "text: edited later",
        median(gap) FILTER (gap < 3600) AS "time: usual gap in a session", avg((gap < 20)::INT) AS "time: gaps under 20 s", avg((gap < 60)::INT) AS "time: gaps under 60 s",
        avg((gap BETWEEN 60 AND 300)::INT) AS "time: gaps 1 to 5 min", stddev_pop(ln(gap + 1)) FILTER (gap < 3600) AS "time: variety of gaps",
        count(DISTINCT (t // 3600) % 24) / least(count(*), 24) AS "time: hours of the day used", count(*) / greatest((max(t) - min(t)) / 86400.0, 1) AS "time: comments a day",
        avg(same_post::INT) AS "place: stays in the same post", avg((parent_id LIKE 't3_%')::INT) AS "place: answers posts", avg(is_submitter::INT) AS "place: own posts",
        count(DISTINCT subreddit) / count(*) AS "place: subreddits per comment", count(DISTINCT link_id) / count(*) AS "place: posts per comment",
        median(greatest(t - made, 0)) FILTER (parent_id LIKE 't3_%') / 60 AS "time: minutes after the post", avg((t - made < 600)::INT) FILTER (parent_id LIKE 't3_%') AS "time: within 10 min of the post",
        avg((t - made < 7200)::INT) FILTER (parent_id LIKE 't3_%') AS "time: within 2 h of the post", avg((t - made > 86400 * 2)::INT) FILTER (parent_id LIKE 't3_%') AS "time: post older than 2 days",
        avg(score) AS "score: mean", avg((score = 1)::INT) AS "score: exactly 1", avg((score < 1)::INT) AS "score: under 1", max(score) AS "score: best",
        avg((CASE WHEN h = 0 THEN b ELSE a END)) AS "ring: known banned per post", avg(((CASE WHEN h = 0 THEN b ELSE a END) >= 2)::INT) AS "ring: posts with 2+ known banned"
        FROM steps JOIN halves USING (author) JOIN posted USING (link_id) JOIN visits USING (link_id)
        JOIN (SELECT author, max(c) / sum(c) AS max_by_count FROM (SELECT author, text, count(*) AS c FROM steps GROUP BY 1, 2) GROUP BY 1) USING (author) GROUP BY author, max_by_count""")
    con.execute("""CREATE TABLE main AS SELECT author, mode(subreddit) AS sub FROM own GROUP BY 1""")
    con.execute(f"COPY (SELECT * FROM f JOIN main USING (author)) TO '{OUT}' (FORMAT parquet)")
    print(con.sql("""SELECT kind, count(*) AS accounts, avg(("text: median length" < 40)::INT) AS short FROM f GROUP BY 1"""))


def look() -> None:
    t = duckdb.execute("SELECT * FROM read_parquet(?)", [str(OUT)]).fetchnumpy()
    names = [c for c in t if ":" in c]
    ban, short = t["kind"] == "banned", t["text: median length"] < 40
    main = np.asarray(t["sub"]).astype(str)
    print(f"short: banned {(ban & short).sum()} of {ban.sum()}, random {(~ban & short).sum()} of {(~ban).sum()}")
    print(f"{'AUC, over 0.5: more in banned':38s}  short A  short B   same subs | others A, B | medians short: random, banned")
    rows = []
    for c in names:
        v = np.ma.filled(t[c].astype(float), np.nan)
        ok = ~np.isnan(v)
        g = lambda use: auc(v[ok & use & ban], v[ok & use & ~ban])
        a, b, o, p = (g((short if s else ~short) & (t["h"] == h)) for s in (1, 0) for h in (0, 1))
        # within the same main subreddit, weighted by pairs
        num = den = 0
        for s in SUBS:
            m = ok & short & (main == s)
            x, y = v[m & ban], v[m & ~ban]
            if len(x) >= 5 and len(y) >= 5:
                w = min(len(x), len(y)); num += w * auc(x, y); den += w
        rows.append((abs(min(abs(a - .5), abs(b - .5))) * ((a > .5) == (b > .5)), f"{c:38s}  {a:.2f}     {b:.2f}     {num / max(den, 1):.2f}      | {o:.2f} {p:.2f}   | {np.nanmedian(v[short & ~ban]):.2f}, {np.nanmedian(v[short & ban]):.2f}"))
    print("\n".join(r for _, r in sorted(rows, reverse=True)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"] and len(sys.argv) == 3:
        build(Path(sys.argv[2]))
    elif sys.argv[1:] == ["look"]:
        t = duckdb.execute("SELECT sub FROM read_parquet(?) WHERE \"text: median length\" < 40 GROUP BY 1 HAVING count(*) FILTER (kind = 'banned') >= 5 AND count(*) FILTER (kind = 'random') >= 5", [str(OUT)]).fetchall()
        SUBS = [r[0] for r in t]
        print(len(SUBS), "subreddits with at least 5 short accounts of both kinds")
        look()
    else:
        sys.exit(__doc__)
