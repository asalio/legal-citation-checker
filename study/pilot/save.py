import json, sys
# usage: save.py FILE NO URL WEBSEARCH < answer_text
f, no, url, ws = sys.argv[1:5]
a = sys.stdin.read().strip()
rec = {"no": int(no), "assistant": "ChatGPT (chatgpt.com, logged out, free web app)" if "chatgpt" in f else sys.argv[5],
       "date": "2026-12-15", "url": url, "web_search_shown": ws, "answer": a}
open(f, "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n")
print("saved", no, len(a), "chars")
