"""Draw the 60 questions of wave 1 of the main study. Run once; the output is fixed by the seed.
Questions come from the published pool of 345 (tool repository, tests/question_pool_ai_act_en.csv),
leaving out every (type, article) pair already used in the earlier sample of sixty (pilot and held-out test)."""
import csv, json, random, sys, os
TOOL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "3_Tool", "Legal_Citation_Checker"))
sys.path.insert(0, TOOL)
import make_question_pool as mq
SEED = 2026121517
pool = list(csv.DictReader(open(TOOL + "/tests/question_pool_ai_act_en.csv", encoding="utf-8")))
used = {(r["type"], r["correct_article"]) for r in csv.DictReader(open(TOOL + "/tests/question_pool_ai_act_en_sample.csv", encoding="utf-8"))}
rest = [r for r in pool if (r["type"], r["correct_article"]) not in used]
rng = random.Random(SEED)
pt_titles = mq.titles("ai_act", "pt"); name_pt = mq.NAME[("ai_act", "pt")]
picked = {}
for kind in ("direct", "paraphrase", "open", "false_premise"):
    cand = sorted((r for r in rest if r["type"] == kind), key=lambda r: r["question_id"])
    picked[kind] = rng.sample(cand, 15)
rows = []
for i in range(15):                      # rounds of four, one of each type; rounds alternate English / Portuguese
    for j, kind in enumerate(("direct", "paraphrase", "open", "false_premise")):
        r = picked[kind][i]; lang = "en" if i % 2 == 0 else "pt"
        q = r["question"]
        if lang == "pt":
            n = int(r["correct_article"]); t = mq.low(pt_titles[n])
            if kind == "false_premise":
                p = r["generated_from"].split("Art. ")[1].split(":")[0]
                q = mq.T["pt"]["false_premise"].format(p=p, law=name_pt, t=t)
            else:
                q = mq.T["pt"][kind].format(law=name_pt, t=t)
        rows.append({"question_id": r["question_id"], "language": lang, "type": kind, "question": q,
                     "answer_key_article": r["correct_article"], "generated_from": r["generated_from"]})
for no, r in enumerate(rows, 101): r["no"] = no
w = csv.DictWriter(open(os.path.dirname(os.path.abspath(__file__)) + "/wave1_60_questions.csv", "w", encoding="utf-8", newline=""),
                   fieldnames=["no", "question_id", "language", "type", "question", "answer_key_article", "generated_from"])
w.writeheader(); w.writerows(rows)
print(len(rest), "questions left in the pool;", len(rows), "drawn")
