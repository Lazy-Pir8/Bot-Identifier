"""
Which people pay for the found bots? The detector of now against Argus who reads, equally strict, with one limit, fair limits, or as strict as now in each crowd. Results: docs/22, section 42.
The limits are set on the tested month itself, so this compares detectors and is no exam.

Usage: python scripts/who_pays.py FOLDER MONTH [MONTH ...]
"""
import sys; sys.path[:0]=['scripts','.']
if len(sys.argv) < 3: sys.exit(__doc__)
import numpy as np, joblib
from pathlib import Path
from argus_reads import MONTHS,P,judged,learn_books,part,read,table
f=Path(sys.argv[1]); test=sys.argv[2:]
R={m:read(f,'next_1',m,m in MONTHS) for m in (*MONTHS,'2025-06')}
names=[n for n in R[MONTHS[0]][1]['names'] if all(n in r[1]['names'] for r in R.values())]
for m in test:
    rest=[k for k in MONTHS if k!=m]
    x={k:table(R[k][1],learn_books([R[q][0] for q in rest if q!=k]),names) for k in [*rest,m]}
    X=np.concatenate([x[k] for k in rest]); Y=np.concatenate([R[k][1]['y'] for k in rest]).astype(bool); W=np.concatenate([part(R[k][1]['who']) for k in rest]); C=np.concatenate([R[k][1]['cell'] for k in rest])
    J=[[P.trees(r).fit(X[u],Y[u]) for r in range(3) if (u:=(W!=k)&(np.random.default_rng(r).random(len(X))<.8)).any()] for k in range(5)]
    b=R[m][1]; v=judged(J,x[m],part(b['who'])); z=np.load(f/f'hand_rules_{m}.npz'); at=dict(zip(z['who'],z['x'][:,0]==2)); k=np.array([a in at for a in b['who']])
    y,c,v=b['y'].astype(bool)[k],b['cell'][k],v[k]; h=np.array([at[a] for a in b['who'][k]])
    share=h[~y].mean(); one=v>np.quantile(v[~y],1-share)
    fair=np.zeros(len(v),bool)
    line=np.zeros(6)
    for q in (4,5): line[q]=np.quantile(v[~y&(c==q)],.94)
    left=(share*(~y).sum()-(~y&(c>3)&(v>line[c])).sum())/(~y&(c<4)).sum()
    for q in range(4): line[q]=np.quantile(v[~y&(c==q)],1-left)
    fair=v>line[c]
    same=np.zeros(len(v),bool)
    for q in range(6):
        u=c==q
        if (u&~y).any(): same|=u&(v>np.quantile(v[u&~y],1-h[u&~y].mean()))
    print(m,'accounts per crowd, banned',np.bincount(c[y],minlength=6),'random',np.bincount(c[~y],minlength=6))
    for t,w in (('before',h),('Argus, one limit',one),('Argus, fair limits',fair),('Argus, as strict as before in each crowd',same)):
        print('  %-42s banned %.1f%% random %.1f%% | random wrongly flagged by crowd (ordinary, short, foreign, foreign short, 20+ posts, over 18): %s | banned by crowd %s'%(t,100*w[y].mean(),100*w[~y].mean(),' '.join('%.0f%%'%(100*w[~y&(c==q)].mean()) if (~y&(c==q)).any() else '-' for q in range(6)),' '.join('%.0f%%'%(100*w[y&(c==q)].mean()) if (y&(c==q)).any() else '-' for q in range(6))),flush=True)
