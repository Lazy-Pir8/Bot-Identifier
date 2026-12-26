"""
How should the text rules and the learned model be put together? Half B, months with equal weight. Results: docs/18, section 21.
Usage: python scripts/rules_and_model.py      needs the scores kept by train_months.py test
"""
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import numpy as np, train_months as T
from train_months import *
ins,s=T.scores(); L={q:over(s,limits(ins,q)) for q in (.02,.025,.03,.04,.05,.08,.1)}
R=rules(); allr=np.any(list(R.values()),axis=0)
MS=sorted(set(MONTH[:N])); r=lambda f,u:np.mean([f[u&B&(MONTH==m)].mean() for m in MS])
G={"all":B|A,"few":FEW,"short":SHORT,"busy":BUSY,"young":YOUNG,"other":OTHER}
V={f"model {q:.1%}":L[q] for q in L}
eng=~OTHER&~FEW
for q in (.02,.025,.03):
    V[f"{q:.1%} + rules as now"]=L[q]|(allr&(eng|L[.08]))
    V[f"{q:.1%} + rules if 5%"]=L[q]|(allr&L[.05])
    V[f"{q:.1%} + rules if 8%"]=L[q]|(allr&L[.08])
    V[f"{q:.1%} + rules if 10%"]=L[q]|(allr&L[.1])
print("half B, months equal. banned | random: "+", ".join(G))
for n,f in V.items(): print(f"{n:24s}{r(f,BAN):6.1%} |"+"".join(f"{r(f,RND&g):7.1%}" for g in G.values()))
