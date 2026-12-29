"""Frozen Deckard on any accounts, with and without times and places. Used by survey.py, simulator_bots.py and the lab of all times."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]


def deckard_on(folder: str, name: str, accounts: dict[str, list[dict]]) -> dict[str, np.ndarray]:
    """{account: comments, newest first} -> scores "no times" and "with times", and the frozen limit for BOT of each account. Every account needs readable habits"""
    import joblib
    from book_on_lab import numbers
    from build_next import ask_book, closeness, groups
    from outside_bots import UNKNOWN
    from src.features.habits import habits
    from stack_book import words
    from writing_style import styles
    d, c = joblib.load(Path(folder) / f"{name}.joblib"), list(accounts.values())
    m = np.array([[np.nan if (v := h.get(k)) is None else float(v) for k in d["names"]] for h in map(habits, c)])
    m[:, d["names"].index("account age")] = np.nan
    g = groups(m, d["names"])
    said = ask_book(d["book"], words(np.stack([numbers(x) for x in c])))
    said[g >= 2] = np.nan
    ask = styles(str(ROOT / "data" / "external" / "deckard" / "luar_mud"))
    near = closeness(ask([[x["body"] for x in v][:48] for v in c])[:, :512], np.array([f"asked {a}" for a in accounts]), d["known"])
    blind = m.copy()
    blind[:, [d["names"].index(k) for k in UNKNOWN if k in d["names"]]] = np.nan
    run = lambda x: np.mean([q.decision_function(np.column_stack([x, near, said])) for q in d["models"]["book"]], axis=0)
    return {"no times": run(blind), "with times": run(m), "limit": np.array(d["limits"]["book"][.03])[g]}
