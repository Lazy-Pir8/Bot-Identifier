"""
Run the detector on the 944 accounts Reddit linked to the Russian Internet
Research Agency (2018). Under the definition in docs/10 they count as BOT, but
Reddit only suspected them, so the labels are not certain.

Data (CC0): https://github.com/ALCC01/reddit-suspicious-accounts
Put users.csv, comments.csv and submissions.csv in data/external/reddit_ira_2018/

Usage: python scripts/influence_accounts.py   (from the repo root)
"""
import csv,sys,asyncio,collections,re,os,tempfile
os.environ["DB_PATH"]=tempfile.mkdtemp()+"/x.sqlite"; sys.path.insert(0,".")
from src.collectors.reddit_collector import RedditorProfile
from src.models.bot_classifier import analyze_user
from src.benchmark import isolated_database
from src.db import database as db
csv.field_size_limit(10**9); D="data/external/reddit_ira_2018/"
rd=lambda f:csv.DictReader(open(D+f,encoding="utf-8"),skipinitialspace=True)
U={r["name"]:r for r in rd("users.csv")}; C=collections.defaultdict(list); P=collections.defaultdict(list)
for r in rd("comments.csv"):
    C[r["author.name"]].append(dict(id=r["id"],body=r["body"],created_utc=float(r["created_utc"]),score=int(r["score"]),subreddit=r["subreddit.display_name_prefixed"][2:],submission_id=r["link_id"],parent_id=r["parent_id"],permalink=""))
for r in rd("submissions.csv"):
    if r["author.name"] in U: P[r["author.name"]].append(dict(id=r["id"],body=(r["title"]+"\n"+r["selftext"]).strip(),created_utc=float(r["created_utc"]),score=int(r["score"]),subreddit=r["subreddit_name_prefixed"][2:],submission_id="t3_"+r["id"],parent_id="",permalink=""))
tot={u:len(C[u])+len(P[u]) for u in U}
print("accounts",len(U),"comments",sum(map(len,C.values())),"posts",sum(map(len,P.values())),"| none",sum(v==0 for v in tot.values()),">=5",sum(v>=5 for v in tot.values()),">=20 comments",sum(len(C[u])>=20 for u in U))
s=collections.Counter(x["subreddit"] for u in U for x in C[u]+P[u]); print(s.most_common(12))
def op(h): 
    c=collections.Counter(tuple(re.findall(r"\w+|[^\w\s]",x["body"])[:3]) for x in h); return c.most_common(1)[0][1]/len(h)
async def main():
  with isolated_database():
    await db.init_db(); o=collections.Counter(); o2=collections.Counter(); r3=[]
    for u in U:
        h=sorted(C[u]+P[u],key=lambda x:-x["created_utc"])[:100]
        r=await analyze_user(u,bypass_watchlist=True,profile=RedditorProfile(username=u,recent_comments=h,history_recovered_via_osint=bool(h),archive_source="ira"))
        o[r.label]+=1
        if len(C[u])>=20: o2[r.label]+=1; r3.append(op(sorted(C[u],key=lambda x:-x["created_utc"])[:100])>=.3)
    print("all",o); print(">=20 comments",o2,"simple rule flags",sum(r3),"of",len(r3))
asyncio.run(main())
