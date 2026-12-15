"""List every AI Act article citation in the wave-1 answers for labelling by hand.
Uses only the tool's citation finder (where a citation is, which article); the tool's verdicts are not computed into the sheet.
Run: python3 make_blind_sheet.py"""
import sys, json, csv, os, re
H=os.path.dirname(os.path.abspath(__file__))+"/"
TOOL=os.path.abspath(H+"../../3_Tool/Legal_Citation_Checker"); sys.path.insert(0,TOOL)
os.environ["LCC_BACKEND"]="tfidf"
from semantic import load_corpus, Matcher
import checker
C={l:load_corpus("ai_act",l) for l in ("en","pt")}
M={l:{"ai_act":Matcher(C[l],backend="tfidf")} for l in ("en","pt")}
def title(l,a):
    arts=json.load(open(TOOL+f"/data/corpus_ai_act_{l}.json",encoding="utf-8"))["articles"]
    if isinstance(arts,dict): x=arts.get(str(a))
    else: x=next((y for y in arts if str(y.get("number"))==str(a)),None)
    return (x or {}).get("title","(no such article)") if x else "(no such article)"
T={}
rows=[]
for a,p in (("chatgpt","c"),("gemini","g")):
    for line in open(H+f"raw_{a}.jsonl",encoding="utf-8"):
        r=json.loads(line); txt=r["answer"]; k=0
        for x in sorted(checker.check_text(txt, M[r["language"]], default_law="ai_act"), key=lambda x:x.start):
            k+=1; s=txt.rfind("\n",0,x.start)+1; e=txt.find("\n",x.start); e=len(txt) if e<0 else e
            key=(r["language"],x.article)
            if key not in T: T[key]=title(*key)
            rows.append(dict(cid=f"{p}{r['no']}-{k}",assistant=a,no=r["no"],lang=r["language"],type=r["type"],article=x.article,law=getattr(x,"law","ai_act"),
                             official_title=T[key],line=txt[s:e].strip(),start=x.start))
w=csv.DictWriter(open(H+"labelling_sheet_blind.csv","w",newline="",encoding="utf-8"),fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(rows),"citations in",len({(r['assistant'],r['no']) for r in rows}),"answers")
