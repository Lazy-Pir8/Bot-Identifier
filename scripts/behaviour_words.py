"""
Two clues of docs/27, section 14: behaviour written as words (idea: BLOC and arXiv 2603.03128), and flair and controversial marks compared with the place.

Usage: python scripts/behaviour_words.py FOLDER      writes FOLDER/words_MONTH.npz and FOLDER/places_MONTH.npz
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
from scipy.sparse import vstack
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from next_detector import half

DATA, MOST, STRETCH = ROOT / "data" / "external", 5000, 10
TEACH, ASK, MARKED = ("2025-06", "2025-07", "2025-08"), ("2025-09", "2025-10", "2025-11", "2025-12"), ("2025-07", "2025-08", "2025-09", "2025-11")
BOOK = HashingVectorizer(ngram_range=(1, 3), n_features=2 ** 18, alternate_sign=False, token_pattern=r"\S+", lowercase=False)
ONE = HashingVectorizer(n_features=2 ** 12, alternate_sign=False, token_pattern=r"\S+", lowercase=False)


def db():
    con = duckdb.connect()
    con.execute("SET threads = 3; SET memory_limit = '2500MB'")
    return con


def as_words(rows: list) -> list:
    """comments of one account, oldest first: (time, parent, length, subreddit) -> one word each"""
    seen, last, before, out = set(), None, None, []
    for t, parent, n, sub in rows:
        gap = "-" if last is None else "abcdef"[int(np.searchsorted([60, 600, 3600, 28800, 86400], t - last, side="right"))]
        out.append(("P" if (parent or "").startswith("t3_") else "C") + gap + "12345"[int(np.searchsorted([15, 60, 200, 600], n, side="right"))] + ("s" if sub == before else "o" if sub in seen else "n"))
        seen.add(sub)
        last = t
        before = sub
    return out


def change(words: list) -> list:
    """how much neighbouring stretches differ (0 same, 1 nothing in common): mean, smallest, largest, spread"""
    if len(words) < 3 * STRETCH:
        return [np.nan] * 4
    x = ONE.transform([" ".join(p for w in words[i:i + STRETCH] for p in (w, "k" + w[0], "g" + w[1], "l" + w[2], "p" + w[3])) for i in range(0, len(words) - STRETCH + 1, STRETCH)])
    d = 1 - np.asarray(x[1:].multiply(x[:-1]).sum(1)).ravel()
    return [d.mean(), d.min(), d.max(), d.std()]


def lives(month: str, who: list) -> dict:
    return {a: as_words(r[::-1]) for a, r in db().execute("""SELECT author, list((created_utc::BIGINT, parent_id, length(body), subreddit) ORDER BY created_utc DESC, id)[:200] FROM read_parquet(?)
        WHERE author IN (SELECT unnest(?)) GROUP BY 1""", [str(DATA / f"stream_{month}" / "own_kept.parquet"), who]).fetchall()}


def words(folder: Path) -> None:
    from word_analysis import auc
    X, Y = [], []
    for m in TEACH:
        kind = db().execute("""SELECT author, "group" <> 'random' FROM read_parquet(?) s JOIN read_parquet(?) t USING (author) WHERE "group" IN ('random', 'BotBouncer list, banned') AND "new: comments" >= 10 ORDER BY hash(author || 'reader')""",
                            [str(DATA / f"stream_{m}" / f"{f}.parquet") for f in ("signals", "table")]).fetchall()
        kind = {a: b for g in (0, 1) for a, b in [(a, b) for a, b in kind if b == g and half(a) == 0][:MOST]}
        w = lives(m, list(kind))
        X.append(BOOK.transform(" ".join(w[a]) for a in sorted(w)))
        Y += [kind[a] for a in sorted(w)]
    book = SGDClassifier(loss="log_loss", alpha=1e-5, random_state=0, class_weight="balanced").fit(vstack(X), Y)
    print(len(Y), "teachers", flush=True)
    for m in ASK:
        d = np.load(folder / f"team_{m}.npz")
        who, y = [str(a) for a in d["tested who"]], d["tested y"].astype(bool)
        w = lives(m, who)
        x = np.column_stack([book.decision_function(BOOK.transform(" ".join(w.get(a, [])) for a in who)), [change(w.get(a, [])) for a in who]])
        np.savez(folder / f"words_{m}.npz", who=who, v=x)
        print(m, "AUC alone: " + ", ".join(f"{t} {auc(v[y & np.isfinite(v)], v[~y & np.isfinite(v)]):.3f}" for t, v in zip(("book", "mean change", "smallest", "largest", "spread"), x.T)), flush=True)


def places(folder: Path) -> None:
    for m in MARKED:
        con, f = db(), str(DATA / f"stream_{m}" / "own_kept.parquet")
        teach = [a for a, in con.execute("""SELECT author FROM read_parquet(?) WHERE "group" = 'random'""", [str(DATA / f"stream_{m}" / "signals.parquet")]).fetchall() if half(a) == 0]
        con.execute("CREATE TABLE c AS SELECT author, subreddit, coalesce(flair, false)::INT AS f, (controversiality > 0)::INT AS k FROM read_parquet(?)", [f])
        con.execute("CREATE TABLE usual AS SELECT subreddit, avg(f) AS f, avg(k) AS k FROM c WHERE author IN (SELECT unnest(?)) GROUP BY 1 HAVING count(*) >= 20", [teach])
        a, b = con.execute("SELECT avg(f), avg(k) FROM c WHERE author IN (SELECT unnest(?))", [teach]).fetchone()
        r = con.execute("SELECT c.author, avg(c.f), avg(c.f - coalesce(u.f, ?)), avg(c.k), avg(c.k - coalesce(u.k, ?)) FROM c LEFT JOIN usual u USING (subreddit) GROUP BY 1 ORDER BY 1", [a, b]).fetchall()
        np.savez(folder / f"places_{m}.npz", who=np.array([q[0] for q in r]), v=np.array([q[1:] for q in r], float))
        print(m, len(r), f"accounts, usual flair {a:.1%}, controversial {b:.2%}", flush=True)


if __name__ == "__main__":
    assert as_words([(0, "t3_a", 5, "x"), (30, "t1_b", 100, "x"), (90000, "t1_c", 700, "y"), (90700, "t3_d", 20, "x")]) == ["P-1n", "Ca3s", "Cf5n", "Pc2o"]
    assert np.allclose(change(["Ca3s"] * 40), [0, 0, 0, 0], atol=1e-6) and np.isnan(change(["Ca3s"] * 20)).all()
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    places(Path(sys.argv[1]))
    words(Path(sys.argv[1]))
