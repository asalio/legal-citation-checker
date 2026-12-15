"""Released tool (2.1) on the held-out answers in its two matching modes, plus a breakdown of its false alarms.
Run: python3 evaluate_modes.py   (the meaning-based mode needs sentence-transformers)"""
import sys, json, csv, os, math, collections
H=os.path.dirname(os.path.abspath(__file__))+"/"
TOOL=os.path.abspath(H+"../../3_Tool/Legal_Citation_Checker"); sys.path.insert(0,TOOL)
from semantic import load_corpus, Matcher
import checker
def wilson(k,n,z=1.96):
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return max(0,c-h),min(1,c+h)
pc=lambda k,m: f"{k}/{m} = {100*k/m:.1f}% (95% CI {100*wilson(k,m)[0]:.1f} to {100*wilson(k,m)[1]:.1f})"
L={r["cid"]:r for r in csv.DictReader(open(H+"labels_citations_for_confirmation.csv",encoding="utf-8"))}
pos={(r["assistant"],int(r["no"]),int(r["article"]),int(r["start"])):r["cid"] for r in csv.DictReader(open(H+"labelling_sheet_blind.csv",encoding="utf-8"))}
FLAG=("MISMATCH","OUTDATED","NON_EXISTENT")
def run(backend):
    M={l:{"ai_act":Matcher(load_corpus("ai_act",l),backend=backend)} for l in ("en","pt")}
    assert M["en"]["ai_act"].backend==backend, M["en"]["ai_act"].backend
    out={}
    for a in ("chatgpt","gemini"):
        for line in open(H+f"answers_{a}.jsonl",encoding="utf-8"):
            r=json.loads(line)
            for x in checker.check_text(r["answer"], M[r["language"]], default_law="ai_act"):
                cid=pos[(a,r["no"],x.article,x.start)]
                out[cid]=dict(cid=cid,verdict=x.verdict,suggestion=x.suggestion or "",flag=x.verdict in FLAG,type=r["type"],lang=r["language"],assistant=a,context=x.context[:200].replace("\n"," "))
    assert set(out)==set(L); return out
R={}
for b in ("tfidf","embeddings"):
    o=R[b]=run(b); err=[c for c in L if L[c]["label"]=="error"]; ok=[c for c in L if L[c]["label"]=="ok"]
    fl=[c for c in o if o[c]["flag"]]; tp=[c for c in fl if L[c]["label"]=="error"]
    print(f"\n== version 2.1, {b} ==", dict(collections.Counter(v['verdict'] for v in o.values())))
    print(" flags",len(fl),"| recall",pc(len(tp),len(err)),"| right article",sum(str(o[c]['suggestion'])==L[c]['right_article'] for c in tp),"of",len(tp))
    print(" false alarms",pc(len(fl)-len(tp),len(ok)),"| precision",pc(len(tp),len(fl)))
    print(" caught:",sorted(tp)," missed:",sorted(set(err)-set(tp)))
    for key in ("type","lang","assistant"):
        d=collections.Counter(o[c][key] for c in ok); f=collections.Counter(o[c][key] for c in fl if L[c]["label"]=="ok")
        print("  false alarms by",key,{k:f"{f[k]}/{d[k]}" for k in d})
A,B=R["tfidf"],R["embeddings"]
print("\nflagged by either mode: wrong",sum(A[c]["flag"] or B[c]["flag"] for c in L if L[c]["label"]=="error"),"of 12 | correct",sum(A[c]["flag"] or B[c]["flag"] for c in L if L[c]["label"]=="ok"))
print("flagged by both modes: wrong",sum(A[c]["flag"] and B[c]["flag"] for c in L if L[c]["label"]=="error"),"| correct",sum(A[c]["flag"] and B[c]["flag"] for c in L if L[c]["label"]=="ok"))
w=csv.writer(open(H+"false_alarms_released_2.1.csv","w",newline="",encoding="utf-8")); w.writerow(["cid","type","lang","article","verdict","suggestion","line"])
for c in sorted(A, key=lambda c:(A[c]["assistant"],int(L[c]["no"]))):
    if A[c]["flag"] and L[c]["label"]=="ok": w.writerow([c,A[c]["type"],A[c]["lang"],L[c]["article_cited"],A[c]["verdict"],A[c]["suggestion"],L[c]["line"].strip()[:260]])
