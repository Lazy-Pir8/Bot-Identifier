"""A rough guess at the language of each account of the points model: share of very common English words."""
import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
COMMON = "the a an and or but if so of to in on at for with from by as is are was be it this that i you he she we they me my your not no do have can will just like what when who how all".split()


def english(folder: str = "stream_2025-10") -> dict[str, str]:
    path = ROOT / "data" / "external" / folder
    kept = path / "own_kept.parquet"       # a finished month
    files = [str(kept)] if kept.exists() else [str(f) for f in sorted(path.glob("own_*.parquet"))][:-1]
    rx = r"\b(" + "|".join(COMMON) + r")\b"
    return dict(duckdb.execute(f"""SELECT author, CASE WHEN w < 60 THEN '' WHEN e / w >= 0.2 THEN 'en' WHEN e / w < 0.1 THEN 'other' ELSE '' END FROM
        (SELECT author, sum(len(regexp_extract_all(lower(body), '{rx}'))) AS e, sum(len(regexp_extract_all(lower(body), '\\pL+'))) AS w
         FROM (SELECT id, any_value(author) AS author, any_value(left(body, 400)) AS body FROM read_parquet(?) WHERE author IN (SELECT author FROM read_parquet(?)) GROUP BY id) GROUP BY 1)""",
        [files, str(ROOT / "data" / "external" / "bot_lab" / "habits.parquet")]).fetchall())
