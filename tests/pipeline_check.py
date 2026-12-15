"""Pipeline check on constructed citations (reported in Section VI.1 and Annex X of the Report).

Builds one-sentence claims from the article titles and checks that the tool behaves as designed:
  A. every adopted article cited correctly                -> expected OK
  B. every renumbered article cited with its 2021 number  -> expected OUTDATED (+ right suggestion)
  C. each article's subject attributed to another article -> expected MISMATCH
This is NOT an accuracy estimate on real answers: the sentences use the same titles the tool uses.
Run:  python tests/pipeline_check.py             (official text + titles, as the app does)
      python tests/pipeline_check.py --keyword   (old keyword method, no official text)
"""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import checker as c
import semantic

MATCHERS = None

def run(n, subject):
    f = c.check_text(f"Under Article {n} of the AI Act, the rules on {subject.lower()} apply.", MATCHERS)
    f = [x for x in f if x.article == n]
    return f[0] if f else None

def main():
    global MATCHERS
    if "--keyword" not in sys.argv:
        MATCHERS = {"ai_act": semantic.Matcher(semantic.load_corpus("ai_act", "en"), backend="tfidf")}
    print("Method:", "keyword (no official text)" if MATCHERS is None else "official text + titles (TF-IDF)")
    N = len(c.FINAL)
    A = collections.Counter(getattr(run(n, t), "verdict", "NONE") for n, t in c.FINAL.items())
    B, b_ok, b_n = collections.Counter(), 0, 0
    for p, e in c.CONCORDANCE.items():
        if e.get("final") and e["final"] != p and e["relation"] != "same number":
            b_n += 1
            r = run(p, e["proposal_title"])
            B[getattr(r, "verdict", "NONE")] += 1
            b_ok += bool(r and r.verdict == "OUTDATED" and r.suggestion == e["final"])
    C, c_s = collections.Counter(), 0
    for n, t in c.FINAL.items():
        r = run((n + 36) % N + 1, t)
        C[getattr(r, "verdict", "NONE")] += 1
        c_s += bool(r and r.suggestion == n)
    print(f"A. correct citations      n={N:3}  {dict(A)}")
    print(f"B. 2021 numbers           n={b_n:3}  {dict(B)}  right article suggested: {b_ok}")
    print(f"C. wrong article          n={N:3}  {dict(C)}  right article suggested: {c_s}")
    return {"A": A, "B": B, "C": C, "b_ok": b_ok, "c_suggested": c_s}

if __name__ == "__main__":
    main()
