"""
Why does the reader bring nothing beside Argus? Looked at after his second test, decides nothing. Results: docs/27, section 14.

Usage: python scripts/why_reader.py FOLDER
"""
import sys
from pathlib import Path
import numpy as np
from new_clue import clue
from surprise import auc
from sklearn.linear_model import LogisticRegression
F=Path(sys.argv[1])
c=clue("reader",F)
for m in ("2025-09","2025-11"):
    d=np.load(F/f"team_{m}.npz"); u=np.isin(d["learned month"],[k for k in c if k!=m])
    x=np.array([c[k].get(a,[np.nan])[0] for k,a in zip(d["learned month"][u],d["learned who"][u])]); v=d["learned v"][u]; y=d["learned y"][u].astype(bool)
    z=np.array([c[m].get(a,[np.nan])[0] for a in d["tested who"]]); tv=d["tested v"]; ty=d["tested y"].astype(bool)
    e=np.load(F/f"exam_next_1_{m}.npz"); s=dict(zip(e["who"],e["scores"][-1])); dk=np.array([s[a] for a in d["tested who"]])
    A=lambda q:auc(q,ty)
    b=LogisticRegression().fit(np.c_[v,x/x.std()],y)
    print(m,"answers reach learned/tested",np.isfinite(x).mean(),np.isfinite(z).mean(),"| weights Argus, reader",b.coef_.round(2),"| corr with Argus, among banned / random",np.corrcoef(z[ty],tv[ty])[0,1].round(2),np.corrcoef(z[~ty],tv[~ty])[0,1].round(2),
      "| AUC Argus",round(A(tv),4),"reader",round(A(z),4),"Deckard",round(A(dk),4),"both",round(A(b.decision_function(np.c_[tv,z/x.std()])),4))
    cut=lambda q,p:q>np.quantile(q[~ty],1-p)
    print("  banned found at 3%%: Argus %.3f reader %.3f either-only-reader %.3f | at 10%%: Argus %.3f both %.3f"%(cut(tv,.03)[ty].mean(),cut(z,.03)[ty].mean(),(cut(z,.03)&~cut(tv,.03))[ty].mean(),cut(tv,.1)[ty].mean(),cut(b.decision_function(np.c_[tv,z/x.std()]),.1)[ty].mean()))
