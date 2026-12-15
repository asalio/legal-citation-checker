import json, sys
# usage: save2.py FILE NO ASSISTANT WEBSEARCH < "url\nquestion\n\nanswer...[footer]"
f, no, asst, ws = sys.argv[1:5]
lines = sys.stdin.read().strip().split("\n")
url, q, ans = lines[0], lines[1], "\n".join(lines[2:])
for foot in ["ChatGPT is AI and can make mistakes."]:
    ans = ans.replace(foot, "")
rec = {"no": int(no), "assistant": asst, "date": "2026-12-15", "url": url, "web_search_shown": ws, "question_as_sent": q, "answer": ans.strip()}
open(f, "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n"); print("saved", no, len(ans))
