"""
Text rules and places as support: they count only when the learned model is suspicious too. Results: docs/18.
Each choice is made on half A (honest scores) and shown on half B. The detector is not changed by this script.

Usage: python scripts/support_study.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_months as T
from train_months import A, B, BAN, FEW, OTHER, RND, SHORT, SUB, col, pad, places


def main() -> None:
    inside, final = T.scores()
    s = np.where(A, inside, final)
    lim = {q: T.over(s, T.limits(inside, q)) for q in T.LIMITS}
    r, chars = T.rules(), pad(np.nan_to_num(col("rule: characters")))
    res, even, agree, plain, never = r.values()
    old = pad(np.asarray(T.t["label"]).astype(str) == "BOT")
    weak = even | agree | plain | never

    def show(name, f):
        parts = [("half A", A), ("half B", B), ("B other language", B & OTHER), ("B few words", B & FEW), ("B short", B & SHORT)]
        print(f"  {name:58s} " + "   ".join(f"{n}: {f[BAN & u].mean():5.1%} / {f[RND & u].mean():5.2%}" for n, u in parts))

    print("banned / random called BOT")
    show("the detector until now", old)
    for q in (0.02, 0.03, 0.04):
        m = lim[q]
        print(f"\nModel at {q:.0%}")
        show("model alone", m)
        show("+ all text rules alone (as until now)", m | res | weak)
        show("+ resemblance rule alone", m | res)
        for least in (150, 300, 600):
            show(f"+ resemblance rule with {least}+ characters", m | res & (chars >= least))
        for z in (0.05, 0.08, 0.10):
            show(f"+ all text rules, model over {z:.0%}", m | (res | weak) & lim[z])
        show("+ resemblance alone 300+, weak rules with model over 10%", m | res & (chars >= 300) | (res | weak) & lim[0.10])
    print("\nText rules decide alone only in English with 60+ words, elsewhere the model must be over 8%. Places always need the model")
    english, hot = ~OTHER & ~FEW, np.isin(SUB, list(places(A, 5, 5)))
    for q in (0.02, 0.03, 0.04):
        base = lim[q] | (hot | ~english & (res | weak)) & lim[0.08]
        show(f"model {q:.0%}, all rules", base | english & (res | weak))
        for name, x in (("without even length", res | agree | plain | never), ("without agreeable", res | even | plain | never), ("without plain", res | even | agree | never), ("without never answers", res | even | agree | plain)):
            show(f"model {q:.0%}, {name}", base | english & x)
    print("\nNot English: nearly copied comments decide alone, if there is enough text (model 3%)")
    base, share = lim[0.03] | (hot | ~english & (res | weak)) & lim[0.08] | english & (res | weak), pad(np.nan_to_num(col("rule: resemblance")))
    for level in (0.70, 0.75, 0.80, 0.85):
        for least in (300, 600, 1000):
            x = res & ~english & (share >= level) & (chars >= least)
            show(f"resemblance {level}, {least}+ characters: {(x & RND & ~base).sum()} random more", base | x)
    m = lim[0.03]
    print("\nPlaces, list from half A of both months. On half A this looks too good, because the list was made there")
    for times, least in ((3, 10), (5, 5), (10, 5)):
        hot = np.isin(SUB, list(places(A, times, least)))
        for z in (0.05, 0.08, 0.10):
            show(f"{times}x, {least}+, model over {z:.0%}, {len(places(A, times, least))} places", m | hot & lim[z])
    hot = np.isin(SUB, list(places(A, 5, 5)))
    show("weak rules, resemblance and places, model over 10%", m | (res | weak | hot) & lim[0.10])
    show("weak rules, resemblance and places, model over 8%", m | (res | weak | hot) & lim[0.08])


if __name__ == "__main__":
    main()
