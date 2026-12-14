"""
Evaluation harness (reproducible benchmark)
===========================================

1. Freeze.   Generate and review the question pool (make_question_pool.py), build the official-text
             corpus (build_corpus.py, note the legal version and date), and do NOT change the tool
             after this point. Every annotation row records the tool version and data fingerprint.

2. Collect.  For each assistant, run each question (EN and PT, repeated runs if feasible) under each
             CONDITION and paste answers into a CSV like tests/answers_template.csv:
                 answer_id, question_id, assistant, model_version, settings, language, date,
                 run, condition, minutes, answer
             run: 1 or 2 (each question is asked twice, in a new conversation each time).
             condition: baseline (chatbot alone) | grounded (chatbot given the official text) |
                        routine (ground + quote + check). minutes: time a reviewer spent (optional).

   (or automatically through the APIs: python collect.py ...)

3. Annotate. python evaluate.py annotate answers.csv annotation.csv [--verify] [--keywords]
             python evaluate.py blind annotation.csv      -> annotation_blind.csv for the human annotators
             (no checker/verifier columns; merge the labels back with: python evaluate.py merge annotation.csv
              annotation_blind.csv)
             One row per citation, plus one row for answers that cite nothing. Fill gold_label and
             gold_article from the official text, hiding the checker_* and verifier_* columns.
             Citation labels:  CORRECT | OUTDATED | WRONG_ARTICLE | NON_EXISTENT |
                               RIGHT_ARTICLE_WRONG_CLAIM | NO_CLAIM
             Answer labels (row with no article): MISSING_CITATION | REFUSAL | NO_CITATION_NEEDED
             A second annotator labels a sample in a copy (column gold_label); then:
             python evaluate.py agree annotation_A.csv annotation_B.csv

4. Hold out. python evaluate.py split annotation.csv --dev 0.3 --seed 1
             Use only the dev file to look at errors; report results on the test file.

5. Score.    python evaluate.py score annotation_test.csv results.md
             Primary outcome (fixed in advance): the share of checkable citations that are wrong, per assistant
             and language, in the baseline condition. Everything else is secondary.
             CIs: Wilson per cell; the overall rates also get a 95% bootstrap CI that resamples whole questions,
             because citations from the same question are not independent.

6. Stability. python evaluate.py stability annotation.csv
             For questions asked twice: how often the two runs cite the same set of articles.

Demo on synthetic data (pipeline test, NOT findings): python evaluate.py demo
"""

from __future__ import annotations

import csv
import hashlib
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from checker import check_text

HERE = Path(__file__).parent
from record import VERSION as CHECKER_VERSION  # same version as the app and the record
CIT_ERRORS = {"OUTDATED", "WRONG_ARTICLE", "NON_EXISTENT", "RIGHT_ARTICLE_WRONG_CLAIM"}
ANSWER_LABELS = {"MISSING_CITATION", "REFUSAL", "NO_CITATION_NEEDED"}
FLAGGED = {"OUTDATED", "MISMATCH", "NON_EXISTENT"}
FIELDS = ["answer_id", "question_id", "assistant", "model_version", "settings", "language", "date",
          "run", "condition", "minutes", "law", "article", "citation", "context", "checker_method", "checker_verdict",
          "checker_suggestion", "checker_explanation", "verifier_verdict", "verifier_quote_verified",
          "verifier_quote", "tool_version", "gold_label", "gold_article", "annotator_note"]


def tool_fingerprint(backend_info: str) -> str:
    h = hashlib.sha256()
    for p in sorted((HERE / "data").glob("*.json")) + [HERE / "checker.py", HERE / "semantic.py"]:
        h.update(p.read_bytes())
    return f"v{CHECKER_VERSION}/{backend_info}/{h.hexdigest()[:10]}"


def load_matchers(use_keywords: bool) -> tuple[dict, str]:
    """{lang: {law: Matcher}}. Each answer is checked against the official text in its own language
    when that corpus exists, otherwise against the English one."""
    if use_keywords:
        return {}, "keywords"
    from semantic import available, load_corpus, Matcher
    ms: dict = {}
    for law, lang in available():
        ms.setdefault(lang, {})[law] = Matcher(load_corpus(law, lang))
    info = "+".join(f"{law}-{lang}:{m.backend}" for lang, d in sorted(ms.items()) for law, m in sorted(d.items())) or "keywords"
    return ms, info


def matchers_for(ms: dict, lang: str) -> dict:
    out = dict(ms.get("en", {}))
    out.update(ms.get((lang or "en").lower()[:2], {}))
    return out


def annotate(answers_csv: str, out_csv: str, verify: bool = False, use_keywords: bool = False) -> int:
    matchers, info = load_matchers(use_keywords)
    version = tool_fingerprint(info)
    if verify:
        from verifier import verify as run_verify
    rows = []
    for a in csv.DictReader(open(answers_csv, encoding="utf-8")):
        gold = {}
        for item in filter(None, (a.get("gold") or "").split(";")):
            art, lab = item.split(":")
            lab, _, correct = lab.partition(">")
            gold[art] = (lab, correct)
        base = {k: a.get(k, "") for k in ["answer_id", "question_id", "assistant", "model_version", "settings",
                                            "language", "date", "run", "condition", "minutes"]}
        base["language"] = base["language"] or a.get("lang", "")
        m = matchers_for(matchers, base["language"])
        found = check_text(a["answer"], m)
        if not found:
            g = gold.get("-", ("", ""))
            rows.append({**base, "checker_verdict": "NO_CITATION", "tool_version": version,
                         "gold_label": g[0], "gold_article": g[1]})
        for f in found:
            v = {}
            if verify and f.law in m and f.article in m[f.law].corpus["articles"]:
                art = m[f.law].corpus["articles"][f.article]
                v = run_verify(f.context, f.article, art["title"], art["text"])
            g = gold.get(str(f.article), ("", ""))
            rows.append({**base, "law": f.law, "article": f.article, "citation": f.raw, "context": f.context,
                         "checker_method": f.method, "checker_verdict": f.verdict,
                         "checker_suggestion": f.suggestion or "", "checker_explanation": f.explanation,
                         "verifier_verdict": v.get("verdict", ""), "verifier_quote_verified": v.get("quote_verified", ""),
                         "verifier_quote": v.get("quote", ""), "tool_version": version,
                         "gold_label": g[0], "gold_article": g[1]})
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return len(rows)


HIDDEN = [f for f in FIELDS if f.startswith(("checker_", "verifier_"))]


def blind(annotation_csv: str) -> str:
    """Copy for annotators without the tool's verdicts, rows shuffled, with a row key to merge back."""
    rows = list(csv.DictReader(open(annotation_csv, encoding="utf-8")))
    for i, r in enumerate(rows):
        r["row_key"] = str(i)
    random.Random(7).shuffle(rows)
    out = str(Path(annotation_csv).with_suffix("")) + "_blind.csv"
    keep = ["row_key"] + [f for f in FIELDS if f not in HIDDEN and f != "tool_version"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keep, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    return out


def merge(annotation_csv: str, blind_csv: str) -> int:
    rows = list(csv.DictReader(open(annotation_csv, encoding="utf-8")))
    labels = {r["row_key"]: r for r in csv.DictReader(open(blind_csv, encoding="utf-8"))}
    for i, r in enumerate(rows):
        b = labels.get(str(i), {})
        for k in ("gold_label", "gold_article", "annotator_note"):
            r[k] = b.get(k, r.get(k, ""))
    with open(annotation_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    return sum(1 for r in rows if r["gold_label"])


def bootstrap_by_question(rows: list[dict], is_error, n_boot: int = 2000, seed: int = 1) -> str:
    """95% CI for an error rate, resampling questions (clusters) with replacement."""
    by_q = defaultdict(list)
    for r in rows:
        by_q[r["question_id"]].append(is_error(r))
    qs = list(by_q)
    if not qs:
        return "n/a"
    rng = random.Random(seed)
    stats = []
    for _ in range(n_boot):
        e = t = 0
        for q in (rng.choice(qs) for _ in qs):
            e += sum(by_q[q]); t += len(by_q[q])
        stats.append(e / t if t else 0)
    stats.sort()
    e = sum(sum(v) for v in by_q.values()); t = sum(len(v) for v in by_q.values())
    return f"{100 * e / t:.0f}% [{100 * stats[int(0.025 * n_boot)]:.0f}–{100 * stats[int(0.975 * n_boot)]:.0f}%]"


def stability(annotation_csv: str) -> str:
    rows = list(csv.DictReader(open(annotation_csv, encoding="utf-8")))
    sets = defaultdict(set)
    for r in rows:
        k = (r["question_id"], r["assistant"], r["language"], r.get("condition", ""), r.get("run", "") or "1")
        if r.get("article"):
            sets[k].add(r["article"])
        else:
            sets.setdefault(k, set())
    pairs = defaultdict(dict)
    for (q, a, l, c, run), arts in sets.items():
        pairs[(q, a, l, c)][run] = arts
    both = {k: v for k, v in pairs.items() if "1" in v and "2" in v}
    if not both:
        return "No questions with two runs."
    same = Counter()
    tot = Counter()
    for (q, a, l, c), v in both.items():
        tot[(a, l, c)] += 1
        same[(a, l, c)] += v["1"] == v["2"]
    out = ["| Assistant | Lang | Condition | Questions asked twice | Same articles cited both times |", "|---|---|---|---|---|"]
    for k in sorted(tot):
        out.append(f"| {k[0]} | {k[1]} | {k[2] or '-'} | {tot[k]} | {same[k]} ({wilson(same[k], tot[k])}) |")
    return "\n".join(out)


def wilson(k: int, n: int, z: float = 1.96) -> str:
    if n == 0:
        return "n/a"
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{100 * p:.0f}% [{100 * max(0, c - h):.0f}–{100 * min(1, c + h):.0f}%]"


def score(annotation_csv: str, out_md: str | None = None, title: str = "Results") -> str:
    allrows = list(csv.DictReader(open(annotation_csv, encoding="utf-8")))
    rows = [r for r in allrows if r["gold_label"]]
    if not rows:
        raise SystemExit("No annotated rows (gold_label is empty everywhere).")
    cits = [r for r in rows if r["gold_label"] not in ANSWER_LABELS]
    versions = sorted({r.get("tool_version", "") for r in rows})
    L = [f"# {title}", "", f"Tool version(s): `{', '.join(versions)}`", "",
         f"Annotated citations: **{len(cits)}** · answers: **{len({r['answer_id'] for r in rows})}**", "",
         "Rates are shown with 95% Wilson intervals. Small, purposive sample: do not generalise beyond it.", ""]

    # A. Per citation, by assistant and language
    L += ["## A. Citation errors (per citation)", "",
          "| Assistant | Lang | Condition | Citations | Correct | Outdated | Wrong art. | Non-existent | Right art., wrong claim | No claim | Error rate |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    g = defaultdict(list)
    for r in cits:
        g[(r["assistant"], r["language"], r.get("condition", "") or "-")].append(r["gold_label"])
    for (a, lang, cond), labs in sorted(g.items()):
        c = Counter(labs)
        checkable = len(labs) - c["NO_CLAIM"]
        e = sum(c[x] for x in CIT_ERRORS)
        L.append(f"| {a} | {lang} | {cond} | {len(labs)} | {c['CORRECT']} | {c['OUTDATED']} | {c['WRONG_ARTICLE']} | "
                 f"{c['NON_EXISTENT']} | {c['RIGHT_ARTICLE_WRONG_CLAIM']} | {c['NO_CLAIM']} | {e}/{checkable} = {wilson(e, checkable)} |")
    L += ["", "**Overall, per condition (95% CI resampling whole questions):**", ""]
    for cond in sorted({r.get("condition", "") or "-" for r in cits}):
        cr = [r for r in cits if (r.get("condition", "") or "-") == cond and r["gold_label"] != "NO_CLAIM"]
        L.append(f"- {cond}: {bootstrap_by_question(cr, lambda r: r['gold_label'] in CIT_ERRORS)} of {len(cr)} checkable citations")
    L.append("")

    # B. Per answer
    ans = defaultdict(list)
    for r in rows:
        ans[r["answer_id"]].append(r)
    ga = defaultdict(lambda: Counter())
    for aid, rs in ans.items():
        r0 = rs[0]
        key = (r0["assistant"], r0["language"], r0.get("condition", "") or "-")
        labs = {r["gold_label"] for r in rs}
        ga[key]["answers"] += 1
        ga[key]["with_error"] += bool(labs & CIT_ERRORS)
        ga[key]["missing"] += "MISSING_CITATION" in labs
        ga[key]["refusal"] += "REFUSAL" in labs
        mins = [float(r["minutes"]) for r in rs if r.get("minutes")]
        if mins:
            ga[key]["min_sum"] += mins[0]; ga[key]["min_n"] += 1
    L += ["## B. Per answer", "",
          "| Assistant | Lang | Condition | Answers | ≥1 wrong citation | Missing citation | Refusal | Mean review time |",
          "|---|---|---|---|---|---|---|---|"]
    for key, c in sorted(ga.items()):
        t = f"{c['min_sum'] / c['min_n']:.1f} min" if c["min_n"] else "-"
        L.append(f"| {key[0]} | {key[1]} | {key[2]} | {c['answers']} | {c['with_error']} ({wilson(c['with_error'], c['answers'])}) | "
                 f"{c['missing']} | {c['refusal']} | {t} |")
    L.append("")

    # C. Checker
    detectable = {"OUTDATED", "WRONG_ARTICLE", "NON_EXISTENT"}
    tp = sum(1 for r in cits if r["gold_label"] in detectable and r["checker_verdict"] in FLAGGED)
    fn = sum(1 for r in cits if r["gold_label"] in detectable and r["checker_verdict"] not in FLAGGED)
    fp = sum(1 for r in cits if r["gold_label"] not in CIT_ERRORS and r["checker_verdict"] in FLAGGED)
    sugg_n = sum(1 for r in cits if r["gold_label"] in detectable and r["checker_verdict"] in FLAGGED and r["gold_article"])
    sugg_ok = sum(1 for r in cits if r["gold_label"] in detectable and r["checker_verdict"] in FLAGGED
                  and r["gold_article"] and str(r["checker_suggestion"]) == str(r["gold_article"]))
    rawc = [r for r in cits if r["gold_label"] == "RIGHT_ARTICLE_WRONG_CLAIM"]
    methods = Counter(r.get("checker_method", "") for r in cits)
    L += ["## C. The checker", "", f"Method(s): {dict(methods)}", "",
          "| Measure | Value |", "|---|---|",
          f"| Errors caught (recall) | {tp}/{tp + fn} = {wilson(tp, tp + fn)} |",
          f"| Flags that were real errors (precision) | {tp}/{tp + fp} = {wilson(tp, tp + fp)} |",
          f"| False alarms | {fp} |",
          f"| Right correction suggested | {sugg_ok}/{sugg_n} = {wilson(sugg_ok, sugg_n)} |",
          f"| 'Right article, wrong claim' (not detectable by the checker) | {len(rawc)} |", ""]

    # D. Grounded AI verifier, if run
    vrows = [r for r in cits if r.get("verifier_verdict")]
    if vrows:
        bad = {"NOT_SUPPORTED", "UNCONFIRMED"}
        v_err = [r for r in vrows if r["gold_label"] in {"WRONG_ARTICLE", "RIGHT_ARTICLE_WRONG_CLAIM", "OUTDATED"}]
        v_ok = [r for r in vrows if r["gold_label"] == "CORRECT"]
        caught = sum(r["verifier_verdict"] in bad for r in v_err)
        falarm = sum(r["verifier_verdict"] in bad for r in v_ok)
        raw_caught = sum(r["verifier_verdict"] in bad for r in vrows if r["gold_label"] == "RIGHT_ARTICLE_WRONG_CLAIM")
        raw_n = sum(1 for r in vrows if r["gold_label"] == "RIGHT_ARTICLE_WRONG_CLAIM")
        qv = sum(str(r["verifier_quote_verified"]) == "True" for r in vrows)
        L += ["## D. Grounded AI verifier (official text + exact quote)", "",
              "| Measure | Value |", "|---|---|",
              f"| Unsupported claims caught | {caught}/{len(v_err)} = {wilson(caught, len(v_err))} |",
              f"| … of which 'right article, wrong claim' | {raw_caught}/{raw_n} |",
              f"| Correct citations wrongly rejected | {falarm}/{len(v_ok)} = {wilson(falarm, len(v_ok))} |",
              f"| Quotes found word for word in the official text | {qv}/{len(vrows)} |", ""]

    # E. Confusion and misses
    golds = ["CORRECT", "OUTDATED", "WRONG_ARTICLE", "NON_EXISTENT", "RIGHT_ARTICLE_WRONG_CLAIM", "NO_CLAIM"]
    verdicts = ["OK", "OUTDATED", "MISMATCH", "NON_EXISTENT", "UNVERIFIED"]
    cm = Counter((r["gold_label"], r["checker_verdict"]) for r in cits)
    L += ["### Confusion table (rows: human annotation, columns: checker)", "",
          "| | " + " | ".join(verdicts) + " |", "|---" * (len(verdicts) + 1) + "|"]
    for gl in golds:
        L.append(f"| **{gl}** | " + " | ".join(str(cm[(gl, v)]) for v in verdicts) + " |")
    L.append("")
    missed = [r for r in cits if r["gold_label"] in detectable and r["checker_verdict"] not in FLAGGED]
    if missed:
        L += ["### Errors the checker missed", ""] + [
            f"- {r['answer_id']}: Art. {r['article']} ({r['gold_label']}) - \"{r['context'][:100]}\" -> {r['checker_verdict']}"
            for r in missed] + [""]
    md = "\n".join(L)
    if out_md:
        Path(out_md).write_text(md, encoding="utf-8")
    return md


def agree(a_csv: str, b_csv: str) -> str:
    key = lambda r: (r["answer_id"], r.get("law", ""), r["article"])
    A = {key(r): r["gold_label"] for r in csv.DictReader(open(a_csv, encoding="utf-8")) if r["gold_label"]}
    B = {key(r): r["gold_label"] for r in csv.DictReader(open(b_csv, encoding="utf-8")) if r["gold_label"]}
    both = sorted(set(A) & set(B))
    if not both:
        return "No rows labelled by both annotators."
    po = sum(A[k] == B[k] for k in both) / len(both)
    ca, cb = Counter(A[k] for k in both), Counter(B[k] for k in both)
    pe = sum(ca[l] * cb[l] for l in set(ca) | set(cb)) / len(both) ** 2
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    dis = [k for k in both if A[k] != B[k]]
    out = [f"Rows labelled by both: {len(both)}", f"Observed agreement: {po:.2f}", f"Cohen's kappa: {kappa:.2f}",
           f"Disagreements to resolve by discussion ({len(dis)}):"]
    out += [f"  {k[0]} Art. {k[2]}: A={A[k]} B={B[k]}" for k in dis]
    return "\n".join(out)


def split(annotation_csv: str, dev: float = 0.3, seed: int = 1) -> tuple[str, str]:
    rows = list(csv.DictReader(open(annotation_csv, encoding="utf-8")))
    qids = sorted({r["question_id"] for r in rows})
    random.Random(seed).shuffle(qids)
    dev_q = set(qids[: max(1, int(len(qids) * dev))])
    stem = Path(annotation_csv).with_suffix("")
    outs = {}
    for name, keep in (("dev", lambda r: r["question_id"] in dev_q), ("test", lambda r: r["question_id"] not in dev_q)):
        p = f"{stem}_{name}.csv"
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys())
            w.writeheader(); w.writerows([r for r in rows if keep(r)])
        outs[name] = p
    return outs["dev"], outs["test"]


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd = args[0] if args else "help"
    if cmd == "annotate" and len(args) >= 3:
        print(f"{annotate(args[1], args[2], verify='--verify' in args, use_keywords='--keywords' in args)} rows written to {args[2]}")
    elif cmd == "score" and len(args) >= 2:
        print(score(args[1], args[2] if len(args) > 2 else None))
    elif cmd == "agree" and len(args) == 3:
        print(agree(args[1], args[2]))
    elif cmd == "blind" and len(args) == 2:
        print("blind copy:", blind(args[1]))
    elif cmd == "merge" and len(args) == 3:
        print(merge(args[1], args[2]), "labelled rows merged into", args[1])
    elif cmd == "stability" and len(args) == 2:
        print(stability(args[1]))
    elif cmd == "split" and len(args) >= 2:
        d = float(args[args.index("--dev") + 1]) if "--dev" in args else 0.3
        s = int(args[args.index("--seed") + 1]) if "--seed" in args else 1
        print("dev: %s\ntest: %s" % split(args[1], d, s))
    elif cmd == "demo":
        out = HERE / "tests" / "demo_annotation.csv"
        annotate(str(HERE / "tests" / "demo_answers.csv"), str(out), use_keywords="--keywords" in args)
        print(score(str(out), str(HERE / "tests" / "demo_results.md"),
                    title="DEMO on synthetic answers (pipeline test, not research findings)"))
    else:
        print(__doc__)
