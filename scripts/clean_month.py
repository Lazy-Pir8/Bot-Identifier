"""
The clean exam: only bots that Reddit banned too, and people with a checked author tag (docs/13, "BotBouncer 2026"). Makes a folder that the usual chain of an exam can read. Plan and results: docs/27, section 16.

Usage: python scripts/clean_month.py MONTH OUT      OUT: new folder, with a link in data/external
"""
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from word_analysis import half          # noqa: E402


def main(month: str, out: Path) -> None:
    d, con = ROOT / "data" / "external" / f"stream_{month}", duckdb.connect()
    out.mkdir()                         # stops if it exists already
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    con.create_function("half", lambda a: int(half(a)), ["VARCHAR"], "INTEGER")
    # half A stays in the list of names (not among the judged ones), because Argus compares titles with known accounts of half A
    con.execute(f"""CREATE TABLE s AS SELECT * REPLACE (CASE "group" WHEN 'BotBouncer 2026, BOT' THEN 'BotBouncer list, banned' WHEN 'BotBouncer 2026, HUMAN' THEN 'random' ELSE "group" END AS "group"), "group" LIKE 'BotBouncer 2026%' AS judged
        FROM read_parquet('{d}/signals.parquet') WHERE "group" LIKE 'BotBouncer 2026%' OR "group" IN ('random', 'BotBouncer list, banned') AND half(author) = 0""")
    con.execute(f"COPY (SELECT * EXCLUDE (judged) FROM s) TO '{out}/signals.parquet' (FORMAT parquet, COMPRESSION zstd)")
    con.execute(f"COPY (SELECT author FROM s WHERE judged) TO '{out}/only.parquet' (FORMAT parquet)")
    con.execute(f"COPY (SELECT * FROM read_parquet('{d}/own_kept.parquet') WHERE author IN (SELECT author FROM s WHERE judged)) TO '{out}/own_kept.parquet' (FORMAT parquet, COMPRESSION zstd)")
    con.execute(f"COPY (SELECT * FROM read_parquet('{d}/parents_kept.parquet') WHERE id IN (SELECT substr(parent_id, 4) FROM read_parquet('{out}/own_kept.parquet'))) TO '{out}/parents_kept.parquet' (FORMAT parquet, COMPRESSION zstd)")
    con.execute(f"COPY (SELECT * FROM read_parquet('{d}/replies_kept.parquet') WHERE substr(parent_id, 4) IN (SELECT id FROM read_parquet('{out}/own_kept.parquet'))) TO '{out}/replies_kept.parquet' (FORMAT parquet, COMPRESSION zstd)")
    for f in ("complete", "everything"):
        (out / f).touch()
    print(con.execute(f"""SELECT "group", count(DISTINCT author), count(*) FROM read_parquet('{out}/own_kept.parquet') JOIN s USING (author) GROUP BY 1""").fetchall())


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], Path(sys.argv[2]))
