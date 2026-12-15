"""Score two versions of the checker on the held-out answers against the hand labels.

  released  = the tool as published (version 2.1), untouched by the pilot or by this test
  candidate = checker_revised_candidate.py, revised on the pilot answers only and frozen before this test
Run: python3 evaluate_heldout.py
"""
import sys, json, csv, os, math, types, random, collections
H=os.path.dirname(os.path.abspath(__file__))+"/"
TOOL=os.path.abspath(H+"../../3_Tool/Legal_Citation_Checker"); sys.path.insert(0,TOOL)
os.environ["LCC_BACKEND"]="tfidf"
from semantic import load_corpus, Matcher
import checker as released
def load_candidate():
    m=types.ModuleType("checker_candidate"); m.__file__=TOOL+"/checker.py"      # so that it finds the tool's data folder
    sys.modules["checker_candidate"]=m
    exec(compile(open(H+"checker_revised_candidate.py",encoding="utf-8").read(),"checker_revised_candidate.py","exec"),m.__dict__); return m
M={l:{"ai_act":Matcher(load_corpus("ai_act",l),backend="tfidf")} for l in ("en","pt")}
def wilson(k,n,z=1.96):
    if n==0: return (float("nan"),)*2
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0,c-h),min(1,c+h))
L={r["cid"]:r for r in csv.DictReader(open(H+"labels_citations_for_confirmation.csv",encoding="utf-8"))}
pos={(r["assistant"],int(r["no"]),int(r["article"]),int(r["start"])):r["cid"] for r in csv.DictReader(open(H+"labelling_sheet_blind.csv",encoding="utf-8"))}
FLAG=("MISMATCH","OUTDATED","NON_EXISTENT")
def run(chk):
    out={}
    for a in ("chatgpt","gemini"):
        for line in open(H+f"answers_{a}.jsonl",encoding="utf-8"):
            r=json.loads(line)
            for x in chk.check_text(r["answer"], M[r["language"]], default_law="ai_act"):
                cid=pos[(a,r["no"],x.article,x.start)]; lab=L[cid]
                out[cid]=dict(cid=cid,assistant=a,no=r["no"],article=x.article,label=lab["label"],right=lab["right_article"],verdict=x.verdict,
                              suggestion=x.suggestion or "",flag=x.verdict in FLAG,context=x.context[:160].replace("\n"," "))
    assert set(out)==set(L), "both versions must extract exactly the labelled citations"
    return out
def stats(o):
    v=list(o.values()); err=[x for x in v if x["label"]=="error"]; ok=[x for x in v if x["label"]=="ok"]
    fl=[x for x in v if x["flag"]]; tp=[x for x in fl if x["label"]=="error"]
    return dict(n=len(v),err=len(err),ok=len(ok),flags=len(fl),tp=len(tp),fa=len(fl)-len(tp),good=sum(str(x["suggestion"])==str(x["right"]) for x in tp))
pc=lambda k,m: f"{k}/{m} = {100*k/m:.1f}% (95% CI {100*wilson(k,m)[0]:.1f} to {100*wilson(k,m)[1]:.1f})"
R={"released (2.1)":run(released),"candidate":run(load_candidate())}
for name,o in R.items():
    s=stats(o); print(f"\n== {name} ==  verdicts",dict(collections.Counter(x["verdict"] for x in o.values())))
    print(" citations",s["n"],"| wrong (hand label)",pc(s["err"],s["n"]))
    print(" flags",s["flags"],"| on wrong citations",s["tp"],"| precision",pc(s["tp"],s["flags"]))
    print(" wrong citations flagged (recall)",pc(s["tp"],s["err"]),"| right article suggested",f'{s["good"]}/{s["tp"]}')
    print(" false alarms on correct citations",pc(s["fa"],s["ok"]))
    ea=collections.defaultdict(list)
    for x in o.values():
        if x["label"]=="error": ea[(x["assistant"],x["no"])].append(x["flag"])
    print(" answers with a wrong citation:",len(ea),"| of which flagged at least once:",sum(any(f) for f in ea.values()))
    w=csv.DictWriter(open(H+("tool_output_released_2.1.csv" if name.startswith("rel") else "tool_output_candidate.csv"),"w",newline="",encoding="utf-8"),fieldnames=list(next(iter(o.values())).keys())); w.writeheader(); w.writerows(o.values())
# paired comparison on the correct citations
A,B=R["released (2.1)"],R["candidate"]; okc=[c for c in L if L[c]["label"]=="ok"]
b=sum(A[c]["flag"] and not B[c]["flag"] for c in okc); c_=sum(B[c]["flag"] and not A[c]["flag"] for c in okc)
p=min(1.0,2*sum(math.comb(b+c_,k) for k in range(0,min(b,c_)+1))/2**(b+c_))
print(f"\nPaired, correct citations: flagged by released only {b}, by candidate only {c_}; exact McNemar p = {p:.4f}")
errc=[c for c in L if L[c]["label"]=="error"]
print("Wrong citations: flagged by released only",sum(A[c]["flag"] and not B[c]["flag"] for c in errc),"| by candidate only",sum(B[c]["flag"] and not A[c]["flag"] for c in errc))
# bootstrap over questions (answers to one question are not independent citations)
random.seed(20261215); qs=sorted({int(L[c]["no"]) for c in L}); byq=collections.defaultdict(list)
for c in L: byq[int(L[c]["no"])].append(c)
def boot(f,n=10000):
    v=[]
    for _ in range(n):
        s=[c for q in random.choices(qs,k=len(qs)) for c in byq[q]]; x=f(s)
        if x is not None: v.append(x)
    v.sort(); return v[int(.025*len(v))],v[int(.975*len(v))-1]
far=lambda O: (lambda s: (lambda ok: sum(O[c]["flag"] for c in ok)/len(ok) if ok else None)([c for c in s if L[c]["label"]=="ok"]))
er=lambda s: sum(L[c]["label"]=="error" for c in s)/len(s)
for nm,f in (("wrong-citation rate",er),("false-alarm rate, released",far(A)),("false-alarm rate, candidate",far(B)),
             ("difference in false-alarm rate (released minus candidate)",lambda s:(far(A)(s) or 0)-(far(B)(s) or 0))):
    lo,hi=boot(f); print(f"bootstrap over questions, {nm}: 95% CI {100*lo:.1f} to {100*hi:.1f} points")
print("\nWrong citations and what each version said:")
for c in errc: print(" ",c,L[c]["article_cited"],"->",L[c]["right_article"],"| released:",A[c]["verdict"],A[c]["suggestion"],"| candidate:",B[c]["verdict"],B[c]["suggestion"])
