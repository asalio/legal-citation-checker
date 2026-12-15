"""Append one held-out answer. usage: save_both.py ASSISTANT NO < JSON {"url":..,"text":..,"links":n}"""
import json, sys, csv, os
H = os.path.dirname(os.path.abspath(__file__))
asst, no = sys.argv[1], int(sys.argv[2])
d = json.loads(sys.stdin.read())
q = {int(r["no"]): r for r in csv.DictReader(open(H + "/heldout_40_questions.csv", encoding="utf-8"))}[no]
name = {"chatgpt": "ChatGPT (chatgpt.com, logged out, free web app)",
        "gemini": "Gemini (gemini.google.com, logged out, model setting 'Auto')"}[asst]
ans = d["text"].replace("ChatGPT is AI and can make mistakes.", "").strip()
rec = {"no": no, "question_id": q["question_id"], "language": q["language"], "type": q["type"], "assistant": name,
       "date": "2026-12-15", "url": d.get("url", ""), "source_links_shown": d.get("links", ""),
       "question_as_sent": q["question"], "answer": ans}
f = f"{H}/answers_{asst}.jsonl"
done = {json.loads(l)["no"] for l in open(f, encoding="utf-8")} if os.path.exists(f) else set()
assert no not in done, "already saved"
open(f, "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n")
print("saved", asst, no, len(ans))
