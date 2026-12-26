"""
What does the age of an account add to the learned model? Numbers come from the pieces of November read so far.
Results: docs/18. Usage: python scripts/account_age_test.py
"""
import sys;sys.path[:0]=['.','scripts']
import duckdb,numpy as np,glob
import train_months as T, best_model as B
from src.features.account_number import created
from word_analysis import auc
from concurrent.futures import ProcessPoolExecutor
fs=sorted(glob.glob('data/external/stream_2025-11/own_*.parquet'))[:-1]
idm=dict(duckdb.execute("select author,any_value(author_fullname) from read_parquet(?) where author_fullname is not null group by 1",[fs]).fetchall())
end={"2025-10":1761955200,"2025-12":1767225600}
c=np.array([created(idm.get(a)) or np.nan if m in end else np.nan for a,m in zip(T.AUTHOR,T.MONTH)])
age=np.array([(end.get(m,np.nan)-x)/86400 for m,x in zip(T.MONTH,c)])
ok=~np.isnan(age);print(len(fs),"pieces; with a number: banned %.0f%% random %.0f%%"%(100*ok[T.BAN].mean(),100*ok[T.RND].mean()))
for h,n in((T.A,"A"),(T.B,"B")):print("half",n,"AUC of a young account",auc(-age[h&T.BAN&ok],-age[h&T.RND&ok]))
for lo,hi in((-99,0),(0,30),(30,90),(90,180),(180,365),(365,730),(730,1500),(1500,9999)):
    s=ok&(age>=lo)&(age<hi);print(f"{lo:5d} to {hi:5d} days: banned {s[T.BAN&ok].mean():6.1%} random {s[T.RND&ok].mean():6.1%}")
def ev(x):
    name,sel,add=x
    M,TR=T.M,T.TRAIN
    if add:
        T2=np.column_stack([TR,age]);M2=np.column_stack([M,age])
    else:T2,M2=TR,M
    B.TRAIN,B.M=T2,M2; B.USE=T.A&(T.BAN|T.RND)&sel
    s=B.scores({},seeds=1)
    return B.line(name,s)
if __name__=='__main__':
    with ProcessPoolExecutor(2) as p:
        for r in p.map(ev,[("without age, accounts with a number",ok,False),("with age",ok,True)]):print(r)
