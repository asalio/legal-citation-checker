import json, sys
# usage: saveg.py NO QUESTION < "url\nanswer..."
no, q = sys.argv[1], sys.argv[2]
lines = sys.stdin.read().strip().split("\n")
rec = {"no": int(no), "assistant": "Gemini (gemini.google.com, logged out, model setting 'Auto')", "date": "2026-12-15",
       "url": lines[0], "web_search_shown": "yes" if "+ " in "\n".join(lines) or "EU AI Act\n" in "\n".join(lines) else "not shown",
       "question_as_sent": q, "answer": "\n".join(lines[1:]).strip()}
open("answers_gemini.jsonl", "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n"); print("saved", no, len(rec["answer"]))
