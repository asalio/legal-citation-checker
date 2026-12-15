"""Local receiver: the browser page posts each answer here, so the text is saved byte for byte.
POST /save?a=chatgpt|gemini&no=NN  body = JSON {"url","links","text"}"""
import json, csv, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
H = os.path.dirname(os.path.abspath(__file__))
Q = {int(r["no"]): r for r in csv.DictReader(open(H + "/heldout_40_questions.csv", encoding="utf-8"))}
NAME = {"chatgpt": "ChatGPT (chatgpt.com, logged out, free web app)",
        "gemini": "Gemini (gemini.google.com, logged out, model setting 'Auto')"}
import http.server
http.server._MAXLINE = 1048576
class S(BaseHTTPRequestHandler):
    def _ok(self, msg="ok"):
        self.send_response(200); self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*"); self.end_headers(); self.wfile.write(msg.encode())
    def do_OPTIONS(self): self._ok()
    def do_GET(self):
        qs = parse_qs(urlparse(self.path).query)
        if "d" not in qs: return self._ok("collector running")
        self._save(qs["a"][0], int(qs["no"][0]), json.loads(qs["d"][0]))
    def do_POST(self):
        qs = parse_qs(urlparse(self.path).query)
        self._save(qs["a"][0], int(qs["no"][0]), json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8")))
    def _save(self, a, no, d):
        q = Q[no]; text = d["text"]
        if text.startswith(q["question"]): text = text[len(q["question"]):]
        text = text.replace("ChatGPT is AI and can make mistakes.", "").strip()
        rec = {"no": no, "question_id": q["question_id"], "language": q["language"], "type": q["type"],
               "assistant": NAME[a], "date": "2026-12-15", "url": d.get("url", ""),
               "source_links_shown": d.get("links", ""), "question_as_sent": q["question"], "answer": text}
        f = f"{H}/raw_{a}.jsonl"
        open(f, "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n")
        self._ok(f"saved {a} {no} {len(text)}")
    def log_message(self, *a): pass
HTTPServer(("127.0.0.1", 8765), S).serve_forever()
