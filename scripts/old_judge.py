"""
Does the judge for GPT-2 bots leave the accounts of 2025 alone? Taught by half of the real GPT-2 bots and random accounts of July 2022, limit 1% of the others. Results: docs/23, section 19.

Usage: python scripts/old_judge.py FOLDER
"""
import sys, numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier as H
f=sys.argv[1]; z=np.load(f+'/surprise_old.npz'); s=np.array([k.split('|')[0] for k in z['key']]); x=z['x']
t=np.isin(s,('GPT-2, taught','random, taught')); y=s=='GPT-2, taught'
w=np.where(y[t],(t&~y).sum()/y.sum(),1)
m=[H(random_state=q,max_depth=3,learning_rate=.05,max_iter=150,min_samples_leaf=10).fit(x[t],y[t],sample_weight=w) for q in range(3)]
g=lambda v: np.mean([k.decision_function(v) for k in m],0)
lim=np.quantile(g(x[s=='random, exam']),.99)
print('check, exam GPT-2',(g(x[s=='GPT-2, exam'])>lim).mean().round(3))
for mo in ('2025-08','2025-09'):
    n=np.load(f'{f}/surprise_{mo}.npz'); e=np.load(f'{f}/exam_next_1_{mo}.npz'); at={a:i for i,a in enumerate(e['who'])}
    k=np.array([at[a.split('|')[-1]] for a in n['key']]); v=g(n['x'])>lim; b=e['y'][k].astype(bool); d=e['scores'][-1]; hi=d[k]>np.quantile(d[~e['y'].astype(bool)],.97)
    print(mo,'accounts',len(k),'| flagged: random %.2f%% (%d), banned %.2f%% (%d), banned ones Deckard misses %.2f%%'%(100*v[~b].mean(),v[~b].sum(),100*v[b].mean(),v[b].sum(),100*v[b&~hi].mean()))
