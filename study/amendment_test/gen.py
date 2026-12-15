"""Print the browser steps for the given question numbers (helper for the collection; not part of the analysis)."""
import csv, json, sys, os
H = os.path.dirname(os.path.abspath(__file__))
Q = {int(r["no"]): r["question"] for r in csv.DictReader(open(H + "/amendment_10_questions.csv", encoding="utf-8"))}
C = """const w=ms=>new Promise(r=>setTimeout(r,ms));let l=-1,s=0,t0=Date.now(),x='';while(Date.now()-t0<38000){x=document.querySelector('main').innerText;const b=!!document.querySelector('[data-testid="stop-button"]');if(!b&&x.length>%d&&x.length===l)s++;else s=0;l=x.length;if(s>=4)break;await w(2000)}if(s>=4){location.href='http://127.0.0.1:8766/save?a=chatgpt&no=%d&d='+encodeURIComponent(JSON.stringify({url:location.href,links:document.querySelectorAll('main a[href^="http"]').length,text:x}))}s>=4?'ok '+x.length:(()=>{throw new Error('WAIT '+x.length)})()"""
G = """const w=ms=>new Promise(r=>setTimeout(r,ms));let l=-1,s=0,t0=Date.now(),t='';while(Date.now()-t0<38000){const mc=[...document.querySelectorAll('message-content')].pop();t=mc?mc.innerText:'';const busy=[...document.querySelectorAll('button')].some(b=>/stop|parar/i.test(b.getAttribute('aria-label')||''));if(!busy&&t.length>5&&t.length===l)s++;else s=0;l=t.length;if(s>=6&&t.length>80)break;await w(2000)}if(s>=6&&t.length>80){const mc=[...document.querySelectorAll('message-content')].pop(),el=mc.querySelector('elicitations');if(el){const i=t.lastIndexOf(el.innerText.trim().slice(0,40));if(i>0)t=t.slice(0,i)}const mr=[...document.querySelectorAll('model-response')].pop();location.href='http://127.0.0.1:8766/save?a=gemini&no=%d&d='+encodeURIComponent(JSON.stringify({url:location.href,links:mr.querySelectorAll('a[href^="http"]').length,text:t.trim()}))}s>=6&&t.length>80?'ok '+t.length:(()=>{throw new Error('WAIT '+t.length)})()"""
def steps(no, which="cg"):
    q = Q[no]; a = []
    if "c" in which:
        a += [{"name": "navigate", "input": {"url": "https://chatgpt.com/", "tabId": "seed"}},
              {"name": "javascript_tool", "input": {"action": "javascript_exec", "tabId": "seed", "text": "(document.querySelector('#prompt-textarea')||document.querySelector('textarea[name=prompt]')).focus();'f'"}},
              {"name": "computer", "input": {"action": "type", "text": q, "tabId": "seed", "action_summary": f"Types study question {no} into ChatGPT"}},
              {"name": "javascript_tool", "input": {"action": "javascript_exec", "tabId": "seed", "text": "const b=(document.querySelector('#prompt-textarea')||document.querySelector('textarea[name=prompt]'));const v=(b.innerText||b.value).trim();if(v!==%s)throw new Error('box mismatch: '+v.slice(0,80));'box ok'" % json.dumps(q)}},
              {"name": "computer", "input": {"action": "key", "text": "Return", "tabId": "seed", "action_summary": f"Sends question {no} to ChatGPT"}}]
    if "g" in which:
        a += [{"name": "navigate", "input": {"url": "https://gemini.google.com/app", "tabId": "tab-6"}},
              {"name": "javascript_tool", "input": {"action": "javascript_exec", "tabId": "tab-6", "text": "document.querySelector('rich-textarea .ql-editor').focus();'f'"}},
              {"name": "computer", "input": {"action": "type", "text": q, "tabId": "tab-6", "action_summary": f"Types study question {no} into Gemini"}},
              {"name": "javascript_tool", "input": {"action": "javascript_exec", "tabId": "tab-6", "text": "const v=document.querySelector('rich-textarea .ql-editor').innerText.trim();if(v!==%s)throw new Error('box mismatch: '+v.slice(0,80));'box ok'" % json.dumps(q)}},
              {"name": "computer", "input": {"action": "key", "text": "Return", "tabId": "tab-6", "action_summary": f"Sends question {no} to Gemini"}}]
    a.append({"name": "computer", "input": {"action": "screenshot", "tabId": "seed", "scale": 0.3}})
    if "c" in which:
        a.append({"name": "javascript_tool", "input": {"action": "javascript_exec", "tabId": "seed", "text": C % (len(q) + 45, no)}})
    if "g" in which:
        a.append({"name": "javascript_tool", "input": {"action": "javascript_exec", "tabId": "tab-6", "text": G % no}})
    return a
out = []
for arg in sys.argv[1:]:
    no, _, which = arg.partition(":")
    out += steps(int(no), which or "cg")
print(json.dumps(out, ensure_ascii=False))
