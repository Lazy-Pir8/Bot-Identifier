"""
Does what the posts teach in one month help in the other one? August and September, both ways, all accounts, only new ones, and those seen in both.
Results: docs/22, section 21.

Usage: python scripts/posts_across_months.py FOLDER      after scripts/build_next.py exam FOLDER next_1 MONTH anyway, for both months
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import post_habits as P

if len(sys.argv) != 2:
    sys.exit(__doc__)
F = Path(sys.argv[1])
D={m:P.asked(F,"next_1",m) for m in ("2025-08","2025-09")}
over=lambda v,y,g: v>np.array([np.quantile(v[~y&(g==k)],.97) if (~y&(g==k)).any() else np.inf for k in range(4)])[g]
def show(t,v,s,y,g,m,names,u):
    c=P.crowds(m,names)
    r=[f"{J(q)[y[u]].mean():.1%}" for J in (lambda q:P.fair_share(q[u],y[u],g[u],c[u]), lambda q:over(q[u],y[u],g[u])) for q in (s,v)]
    print(f"{t:52s} {y[u].sum()} / {(~y[u]).sum()}  fair: {r[0]} -> {r[1]}   plain: {r[2]} -> {r[3]}",flush=True)
for a,b in (("2025-08","2025-09"),("2025-09","2025-08")):
    wa,ya,sa,ga,ma,na,_=D[a]; wb,yb,sb,gb,mb,nb,_=D[b]
    mb2=np.column_stack([mb[:,nb.index(k)] for k in na]); both=np.isin(wb,wa)
    for text,keep in (("with everything",na),("without titles of known accounts",[k for k in na if not k.startswith("title of a")]),("only habits that need no votes, answers, titles",[k for k in na if not k.startswith("title of a") and k not in ("median score","score of 1 or less","median answers","no answer")])):
        i=[na.index(k) for k in keep]
        v=P.trees(0).fit(np.column_stack([sa,ga,ma[:,i]]),ya).decision_function(np.column_stack([sb,gb,mb2[:,i]]))
        for t,u in (("all",np.ones(len(yb),bool)),("new accounts",~both),("seen in both months",both)):
            show(f"{a[-2:]}->{b[-2:]} {text[:28]}, {t}",v,sb,yb,gb,mb,nb,u)
