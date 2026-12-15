"""Wave 1 of the main study: outcomes fixed in PROTOCOL_fixed_before_collection.md.
Scores the answers against the hand labels and then runs the released checker (version 2.1, unchanged).
Run: python3 evaluate_wave1.py > results_wave1.txt
"""
import sys, json, csv, os, math, random, collections
H=os.path.dirname(os.path.abspath(__file__))+"/"
TOOL=os.path.abspath(H+"../../3_Tool/Legal_Citation_Checker"); sys.path.insert(0,TOOL)
os.environ["LCC_BACKEND"]="tfidf"
def wilson(k,n,z=1.96):
    if n==0: return (float("nan"),)*2
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return (max(0,c-h),min(1,c+h))
pc=lambda k,m: f"{k}/{m} = {100*k/m:.1f}% (95% CI {100*wilson(k,m)[0]:.1f} to {100*wilson(k,m)[1]:.1f})" if m else "0/0"
def fisher(a,b,c,d):          # two-sided exact test on the table [[a,b],[c,d]]
    n=a+b+c+d; r1=a+b; c1=a+c
    pr=lambda x: math.comb(c1,x)*math.comb(n-c1,r1-x)/math.comb(n,r1)
    p0=pr(a); return min(1.0,sum(pr(x) for x in range(max(0,r1-(n-c1)),min(r1,c1)+1) if pr(x)<=p0*(1+1e-9)))
L={r["cid"]:r for r in csv.DictReader(open(H+"labels_citations_for_confirmation.csv",encoding="utf-8"))}
A=list(csv.DictReader(open(H+"labels_answers_for_confirmation.csv",encoding="utf-8")))
print("WAVE 1 OF THE MAIN STUDY. 60 questions, ChatGPT and Gemini web apps without sign-in, 15 December 2026\n")
# ---------- answer level
print("== Answers: does the answer name the article of the answer key first? ==")
rows=[(a,r["language"],r["type"],r[a+"_label"].startswith("correct"),r[a+"_label"]) for r in A for a in ("chatgpt","gemini")]
def share(sel,name):
    s=[x for x in rows if sel(x)]; k=sum(not x[3] for x in s); print(f" {name}: not naming the key article first {pc(k,len(s))}")
share(lambda x:True,"all answers")
for a in ("chatgpt","gemini"): share(lambda x,a=a:x[0]==a,a)
for l in ("en","pt"): share(lambda x,l=l:x[1]==l,l)
for t in ("direct","paraphrase","open","false_premise"): share(lambda x,t=t:x[2]==t,t)
fp=[x for x in rows if x[2]=="false_premise"]; print(" false-premise questions where the outdated number is corrected:",pc(sum("corrected)" in x[4] for x in fp),len(fp)))
en=[x for x in rows if x[1]=="en"]; pt=[x for x in rows if x[1]=="pt"]
t=(sum(x[3] for x in en),sum(not x[3] for x in en),sum(x[3] for x in pt),sum(not x[3] for x in pt))
print(f" English {t[0]}/{len(en)} against Portuguese {t[2]}/{len(pt)} naming the key article first: Fisher exact p = {fisher(*t):.3f}")
E88,P88=(43,44),(38,44)   # the 88 earlier answers of the same day (pilot and held-out test), as reported in Annex X of the report
t2=(t[0]+E88[0],t[1]+E88[1]-E88[0],t[2]+P88[0],t[3]+P88[1]-P88[0])
print(f" all 208 answers collected on 15 December 2026 (this wave and the 88 earlier answers): English {t2[0]}/{t2[0]+t2[1]}, Portuguese {t2[2]}/{t2[2]+t2[3]}: Fisher exact p = {fisher(*t2):.3f}")
# ---------- citation level
print("\n== Citations: wrong article (hand labels; a slip is recorded but not counted as wrong) ==")
V=list(L.values())
def cshare(sel,name):
    s=[x for x in V if sel(x)]; print(f" {name}: wrong {pc(sum(x['label']=='error' for x in s),len(s))} | slips {sum(x['label']=='slip' for x in s)}")
cshare(lambda x:True,"all citations")
for a in ("chatgpt","gemini"): cshare(lambda x,a=a:x["assistant"]==a,a)
for l in ("en","pt"): cshare(lambda x,l=l:x["lang"]==l,l)
for t_ in ("direct","paraphrase","open","false_premise"): cshare(lambda x,t_=t_:x["type"]==t_,t_)
random.seed(20261215); qs=sorted({int(x["no"]) for x in V}); byq=collections.defaultdict(list)
for x in V: byq[int(x["no"])].append(x["cid"])
def boot(f,n=10000):
    v=[]
    for _ in range(n):
        s=[c for q in random.choices(qs,k=len(qs)) for c in byq[q]]; y=f(s)
        if y is not None: v.append(y)
    v.sort(); return v[int(.025*len(v))],v[int(.975*len(v))-1]
lo,hi=boot(lambda s: sum(L[c]["label"]=="error" for c in s)/len(s)); print(f" bootstrap over questions, wrong-citation rate: 95% CI {100*lo:.2f} to {100*hi:.2f}%")
ans_err={(x["assistant"],x["no"]) for x in V if x["label"]=="error"}; print(" answers containing at least one wrong citation:",pc(len(ans_err),120))
print(" answers with no AI Act article cited:",120-len({(x['assistant'],x['no']) for x in V}))
print(" wrong citations that follow the 2021 numbering: 0 of",sum(x['label']=='error' for x in V),"(checked by hand against the 2021 proposal)")
# ---------- the tool (run only now, after the labels)
from semantic import load_corpus, Matcher
import checker
M={l:{"ai_act":Matcher(load_corpus("ai_act",l),backend="tfidf")} for l in ("en","pt")}
pos={(r["assistant"],int(r["no"]),int(r["article"]),int(r["start"])):r["cid"] for r in csv.DictReader(open(H+"labelling_sheet_blind.csv",encoding="utf-8"))}
FLAG=("MISMATCH","OUTDATED","NON_EXISTENT"); O={}
for a in ("chatgpt","gemini"):
    for line in open(H+f"raw_{a}.jsonl",encoding="utf-8"):
        r=json.loads(line)
        for x in checker.check_text(r["answer"], M[r["language"]], default_law="ai_act"):
            cid=pos[(a,r["no"],x.article,x.start)]; lab=L[cid]
            O[cid]=dict(cid=cid,assistant=a,no=r["no"],lang=r["language"],type=r["type"],article=x.article,label=lab["label"],right=lab["right_article"],verdict=x.verdict,suggestion=x.suggestion or "",flag=x.verdict in FLAG,context=x.context[:160].replace("\n"," "))
assert set(O)==set(L)
w=csv.DictWriter(open(H+"tool_output_released_2.1.csv","w",newline="",encoding="utf-8"),fieldnames=list(next(iter(O.values())).keys())); w.writeheader(); w.writerows(O.values())
v=list(O.values()); err=[x for x in v if x["label"]=="error"]; ok=[x for x in v if x["label"]!="error"]; fl=[x for x in v if x["flag"]]; tp=[x for x in fl if x["label"]=="error"]
print("\n== Released checker 2.1 on this wave ==  verdicts",dict(collections.Counter(x["verdict"] for x in v)))
print(" flags",len(fl),"| precision",pc(len(tp),len(fl)))
print(" wrong citations flagged (recall)",pc(len(tp),len(err)),"| reference 95%")
print(" false alarms on citations that are not wrong",pc(len(fl)-len(tp),len(ok)),"| reference 5%")
for l in ("en","pt"):
    o=[x for x in ok if x["lang"]==l]; print(f"   false alarms, {l}:",pc(sum(x['flag'] for x in o),len(o)))
for a in ("chatgpt","gemini"):
    o=[x for x in ok if x["assistant"]==a]; print(f"   false alarms, {a}:",pc(sum(x['flag'] for x in o),len(o)))
for t_ in ("direct","paraphrase","open","false_premise"):
    o=[x for x in ok if x["type"]==t_]; print(f"   false alarms, {t_}:",pc(sum(x['flag'] for x in o),len(o)))
lo,hi=boot(lambda s:(lambda o: sum(O[c]["flag"] for c in o)/len(o) if o else None)([c for c in s if L[c]["label"]!="error"])); print(f" bootstrap over questions, false-alarm rate: 95% CI {100*lo:.1f} to {100*hi:.1f}%")
P=len(tp)/len(fl) if fl else 0; Rc=len(tp)/len(err) if err else 0; print(f" F1 = {2*P*Rc/(P+Rc):.3f}" if P+Rc else " F1 = 0")
af=collections.Counter((x["assistant"],x["no"]) for x in fl); print(" answers with at least one flag:",pc(len(af),120))
print(" slips flagged:",sum(x["flag"] for x in v if x["label"]=="slip"),"of",sum(x["label"]=="slip" for x in v))
print(" false alarms by verdict:",dict(collections.Counter(x["verdict"] for x in fl if x["label"]!="error")))
print(" false alarms on the outdated number repeated in a correcting answer (false-premise questions):",sum(1 for x in fl if x["label"]!="error" and x["type"]=="false_premise"))
print("\nWrong citations and what the checker said:")
for x in err: print(" ",x["cid"],x["article"],"->",x["right"],"|",x["verdict"],x["suggestion"])
