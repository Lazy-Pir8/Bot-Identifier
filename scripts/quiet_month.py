"""
Accounts that write little, several months put together as if they were one: a folder that the usual chain of an exam can read. Plan and results: docs/27, sections 12 and 13.

Usage: python scripts/quiet_month.py OUT [RANDOM ACCOUNTS]      OUT: new folder, for example .../months/stream_quiet, with a link in data/external
"""
import sys
from pathlib import Path

import duckdb

DATA = Path(__file__).resolve().parents[1] / "data" / "external"
sys.path[:0] = [str(DATA.parents[1]), str(DATA.parents[1] / "scripts")]
import bouncer_list                     # noqa: E402
from word_analysis import half          # noqa: E402

LAST, BEFORE = "11", ("06", "07", "08", "09")


def main(out: Path, most: int) -> None:
    out.mkdir()                         # stops if it exists already
    con = duckdb.connect()
    con.execute(f"SET threads = 3; SET memory_limit = '3500MB'; SET temp_directory = '{out}/temporary'")
    con.create_function("half", lambda a: int(half(a)), ["VARCHAR"], "INTEGER")
    f = lambda kind, months: str([str(DATA / f"stream_2025-{m}" / f"{kind}_kept.parquet") for m in months])
    con.execute("CREATE TABLE ban AS SELECT DISTINCT unnest(?) AS author", [[a for a, o in bouncer_list.names().items() if o == "banned"]])
    con.execute("CREATE TABLE known AS SELECT DISTINCT unnest(?) AS author", [list(bouncer_list.names())])
    con.execute(f"CREATE TABLE last AS SELECT author, count(*) AS n FROM read_parquet({f('own', [LAST])}) WHERE author NOT IN ('[deleted]', 'AutoModerator') GROUP BY 1 HAVING count(*) < 10")
    con.execute(f"CREATE TABLE past AS SELECT author, count(*) AS n FROM read_parquet({f('own', BEFORE)}) WHERE author IN (SELECT author FROM last) GROUP BY 1")
    con.execute(f"""CREATE TABLE take AS SELECT author, author IN (SELECT author FROM ban) AS labelled FROM last JOIN past USING (author) WHERE last.n + past.n >= 10 AND half(author) = 1
        AND (author IN (SELECT author FROM ban) OR hash(author) % 100 = 0 AND author NOT IN (SELECT author FROM known))
        QUALIFY labelled OR row_number() OVER (PARTITION BY labelled ORDER BY hash(author || 'quiet')) <= {most}""")
    every = [*BEFORE, LAST]
    con.execute(f"COPY (SELECT DISTINCT ON (id) o.* EXCLUDE (labelled), t.labelled FROM read_parquet({f('own', every)}, union_by_name = true) o JOIN take t USING (author)) TO '{out}/own_00000.parquet' (FORMAT parquet, COMPRESSION zstd)")
    con.execute(f"CREATE TABLE ids AS SELECT id, substr(parent_id, 4) AS parent FROM read_parquet('{out}/own_00000.parquet')")
    con.execute(f"COPY (SELECT DISTINCT ON (id) * FROM read_parquet({f('parents', every)}, union_by_name = true) WHERE id IN (SELECT parent FROM ids)) TO '{out}/parents_00000.parquet' (FORMAT parquet, COMPRESSION zstd)")
    con.execute(f"COPY (SELECT DISTINCT ON (id) * FROM read_parquet({f('replies', every)}, union_by_name = true) WHERE substr(parent_id, 4) IN (SELECT id FROM ids)) TO '{out}/replies_00000.parquet' (FORMAT parquet, COMPRESSION zstd)")
    (out / "complete").touch()
    print(con.execute(f"SELECT labelled, count(DISTINCT author), count(*), count(*) / count(DISTINCT author), min(to_timestamp(created_utc))::DATE, max(to_timestamp(created_utc))::DATE FROM read_parquet('{out}/own_00000.parquet') GROUP BY 1").fetchall())


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) == 3 else 4000)
