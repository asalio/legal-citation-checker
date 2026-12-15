"""Compare the author's blind second labels with the first labels (AI-prepared, author-confirmed).
Input: second_labels_wave1.csv (downloaded from form.html). Output: results_agreement.txt.
Run: python3 compare.py [path/to/second_labels_wave1.csv]"""
import csv, json, sys, os, collections
H=os.path.dirname(os.path.abspath(__file__))+"/"; W=H+"../"
src=sys.argv[1] if len(sys.argv)>1 else H+"second_labels_wave1.csv"
S=[tuple(x) for x in json.load(open(H+"sample_20_answers.json"))]
first_c={r["cid"]:r["label"] for r in csv.DictReader(open(W+"labels_citations_for_confirmation.csv",encoding="utf-8"))}
first_a={}
for r in csv.DictReader(open(W+"labels_answers_for_confirmation.csv",encoding="utf-8")):
    for s in ("chatgpt","gemini"):
        first_a[f"{s}-{int(r['no'])}"]="yes" if r[f"{s}_label"].startswith("correct") else "no"
sec=list(csv.DictReader(open(src,encoding="utf-8")))
sc={r["id"]:r["label"] for r in sec if r["kind"]=="citation"}; sa={r["id"]:r["label"] for r in sec if r["kind"]=="answer"}
def kappa(pairs):
    n=len(pairs); 
    if n==0: return float("nan"),float("nan")
    po=sum(a==b for a,b in pairs)/n
    ca=collections.Counter(a for a,_ in pairs); cb=collections.Counter(b for _,b in pairs)
    pe=sum(ca[k]*cb[k] for k in set(ca)|set(cb))/n/n
    return po,(po-pe)/(1-pe) if pe<1 else float("nan")
out=[]
missing=[c for c in first_c if (c[0]=="c" and ("chatgpt",int(c[1:].split("-")[0])) in S) or (c[0]=="g" and ("gemini",int(c[1:].split("-")[0])) in S)]
missing=[c for c in missing if not sc.get(c)]
out.append(f"Second labelling, wave 1: {len(S)} answers (seed 2026121517). Unlabelled citations: {len(missing)}; unlabelled answers: {sum(1 for s,n in S if not sa.get(f'{s}-{n}'))}")
cp=[(first_c[c],sc[c]) for c in sc if c in first_c and sc[c]]
po,k=kappa(cp); out.append(f"Citations, three classes (not wrong / slip / wrong article): n={len(cp)}, raw agreement {po:.1%}, Cohen's kappa {k:.2f}")
bp=[(a=="error",b=="error") for a,b in cp]; po,k=kappa(bp); out.append(f"Citations, wrong article or not: raw agreement {po:.1%}, Cohen's kappa {k:.2f}")
out.append("  first labels: "+str(dict(collections.Counter(a for a,_ in cp)))+" | second labels: "+str(dict(collections.Counter(b for _,b in cp))))
ap=[(first_a[k2],v) for k2,v in sa.items() if v]; po,k=kappa(ap); out.append(f"Answers, key article named first: n={len(ap)}, raw agreement {po:.1%}, Cohen's kappa {k:.2f}")
out.append("Disagreements:")
for c in sorted(sc):
    if c in first_c and sc[c] and sc[c]!=first_c[c]: out.append(f"  citation {c}: first {first_c[c]}, second {sc[c]}")
for k2,v in sorted(sa.items()):
    if v and v!=first_a[k2]: out.append(f"  answer {k2}: first {first_a[k2]}, second {v}")
open(H+"results_agreement.txt","w").write("\n".join(out)+"\n"); print("\n".join(out))
