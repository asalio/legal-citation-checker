"""Second, blind labelling of wave 1 (protocol: 20 answers, seed 2026121517, drawn from the list of saved answers).
Builds form.html, which shows the question, the answer-key article, the answer and each citation with the official text,
but NOT the first labels or the tool's verdicts. Run: python3 make_form.py"""
import csv, json, random, html, os
H=os.path.dirname(os.path.abspath(__file__))+"/"; W=H+"../"
TOOL=os.path.abspath(H+"../../../3_Tool/Legal_Citation_Checker")
Q={int(r["no"]):r for r in csv.DictReader(open(W+"wave1_60_questions.csv",encoding="utf-8"))}
A={}
for s in ("chatgpt","gemini"):
    for line in open(W+f"raw_{s}.jsonl",encoding="utf-8"):
        r=json.loads(line); A[(s,int(r["no"]))]=r
L=sorted((s,n) for s in ("chatgpt","gemini") for n in Q)
S=sorted(random.Random(2026121517).sample(L,20))
json.dump([list(k) for k in S],open(H+"sample_20_answers.json","w"),indent=1)
C=[r for r in csv.DictReader(open(W+"labelling_sheet_blind.csv",encoding="utf-8"))]
def corpus(l):
    a=json.load(open(TOOL+f"/data/corpus_ai_act_{l}.json",encoding="utf-8"))["articles"]
    return a if isinstance(a,dict) else {str(x.get("number")):x for x in a}
CO={l:corpus(l) for l in ("en","pt")}
def art(l,n):
    x=CO[l].get(str(n))
    if not x: return "(no such article in the consolidated text)",""
    return x.get("title",""), x.get("text","") or "\n".join(x.get("paragraphs",[]) if isinstance(x.get("paragraphs"),list) else [])
e=html.escape
out=[]
for i,(s,n) in enumerate(S,1):
    q=Q[n]; a=A[(s,n)]; cits=[c for c in C if c["assistant"]==s and int(c["no"])==n]
    kt,ktext=art(q["language"],q["answer_key_article"])
    h=[f'<section class="ans" data-key="{s}-{n}"><h2>Answer {i} of 20 <small>({e(s)}, question {n}, {e(q["language"].upper())}, {e(q["type"])})</small></h2>',
       f'<p class="q"><b>Question:</b> {e(q["question"])}</p>',
       f'<p><b>Answer key:</b> Article {e(q["answer_key_article"])} – {e(kt)}</p>',
       f'<details><summary>Show the assistant’s full answer</summary><pre>{e(a["answer"])}</pre></details>',
       f'<div class="row"><b>Does the answer name Article {e(q["answer_key_article"])} first as the article that governs the subject?</b> '
       f'<label><input type="radio" name="A|{s}-{n}" value="yes">yes</label> <label><input type="radio" name="A|{s}-{n}" value="no">no</label></div>',
       f'<h3>{len(cits)} citation(s)</h3><table><tr><th>#</th><th>Line in the answer</th><th>Cited article (official title)</th><th>Your label</th></tr>']
    for c in cits:
        t,txt=art(c["lang"],c["article"])
        h.append(f'<tr><td>{e(c["cid"])}</td><td>{e(c["line"])}</td><td>Art. {e(c["article"])} – {e(t)}'
                 f'<details><summary>official text</summary><pre>{e(txt)}</pre></details></td><td class="lab">'
                 f'<label><input type="radio" name="C|{e(c["cid"])}" value="ok">not wrong</label><br>'
                 f'<label><input type="radio" name="C|{e(c["cid"])}" value="slip">slip</label><br>'
                 f'<label><input type="radio" name="C|{e(c["cid"])}" value="error">wrong article</label><br>'
                 f'<input type="text" name="R|{e(c["cid"])}" placeholder="right article / note" size="14"></td></tr>')
    h.append(f'</table><button type="button" class="fill" data-key="{s}-{n}">I have read every line of this answer: set its unmarked citations to “not wrong”</button></section>')
    out.append("".join(h))
total=sum(1 for c in C if (c["assistant"],int(c["no"])) in set(S))
page=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Second labelling – wave 1</title>
<style>body{{font-family:-apple-system,Helvetica,Arial,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1a1a1a}}
h1{{font-size:22px}} h2{{font-size:17px;margin-top:36px;border-top:2px solid #ccc;padding-top:14px}} small{{color:#666;font-weight:normal}}
table{{border-collapse:collapse;width:100%;font-size:13px}} td,th{{border:1px solid #ddd;padding:5px;vertical-align:top;text-align:left}}
td.lab{{white-space:nowrap}} pre{{white-space:pre-wrap;font-size:12px;background:#f6f6f6;padding:8px;max-height:320px;overflow:auto}}
.row{{background:#f3f7ff;padding:8px;margin:8px 0}} #bar{{position:sticky;top:0;background:#fff;padding:8px 0;border-bottom:1px solid #ccc;z-index:2}}
button{{margin:6px 6px 0 0;padding:6px 10px}} .done{{color:#0a7a0a}}</style></head><body>
<div id="bar"><b>Progress:</b> <span id="prog"></span> &nbsp; <button id="dl" type="button">Download my labels (CSV)</button> <span id="saved"></span></div>
<h1>Second labelling of the first wave (blind)</h1>
<p>Twenty answers drawn at random (seed 2026121517, as the protocol fixed). The first labels and the tool’s verdicts are <b>not</b> shown. For each answer, say whether it names the answer-key article first. For each citation, read the line and, where needed, the official text (consolidated version of 27 July 2026), then choose:</p>
<ul><li><b>not wrong</b> – the cited article governs what the line cites it for (a passing mention or a source link to the right article is also “not wrong”);</li>
<li><b>slip</b> – the right article, but a wrong paragraph, title or wording;</li>
<li><b>wrong article</b> – the cited article does not govern what the line cites it for (write the right article if you know it).</li></ul>
<p>Your answers are saved in this browser as you go. When you finish, press <b>Download my labels (CSV)</b>. {len(S)} answers, {total} citations.</p>
{"".join(out)}
<script>
const K="second_labelling_wave1";
let LS=null;try{{LS=window.localStorage;LS.getItem(K);}}catch(e){{LS=null;}}
const st=JSON.parse((LS&&LS.getItem(K))||"{{}}");
for(const [n,v] of Object.entries(st)){{const els=document.getElementsByName(n);els.forEach(el=>{{if(el.type==="radio")el.checked=(el.value===v);else el.value=v;}});}}
function save(){{const o={{}};document.querySelectorAll("input").forEach(el=>{{if(el.type==="radio"&&el.checked)o[el.name]=el.value;if(el.type==="text"&&el.value)o[el.name]=el.value;}});if(LS)LS.setItem(K,JSON.stringify(o));window.__labels=o;prog();document.getElementById("saved").textContent="saved "+new Date().toLocaleTimeString();}}
function prog(){{const names=new Set([...document.querySelectorAll("input[type=radio]")].map(e=>e.name));let d=0;names.forEach(n=>{{if(document.querySelector('input[name="'+CSS.escape(n)+'"]:checked'))d++;}});document.getElementById("prog").textContent=d+" of "+names.size+" items labelled"+(d===names.size?" – complete":"");}}
document.addEventListener("change",save);document.addEventListener("input",save);
document.querySelectorAll("button.fill").forEach(b=>b.onclick=()=>{{const sec=b.closest("section");sec.querySelectorAll('input[type=radio][value=ok]').forEach(r=>{{if(!sec.querySelector('input[name="'+CSS.escape(r.name)+'"]:checked'))r.checked=true;}});save();}});
document.getElementById("dl").onclick=()=>{{save();const o=window.__labels||{{}};let rows=["kind,id,label,right_article_or_note"];
document.querySelectorAll("input[type=radio]").forEach(el=>{{}});
const names=[...new Set([...document.querySelectorAll("input[type=radio]")].map(e=>e.name))];
names.forEach(n=>{{const [k,id]=n.split("|");const r=(o["R|"+id]||"").replace(/"/g,'""');rows.push([k==="A"?"answer":"citation",id,o[n]||"",'"'+r+'"'].join(","));}});
const blob=new Blob([rows.join("\\n")],{{type:"text/csv"}});const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download="second_labels_wave1.csv";a.click();}};
save();
</script></body></html>'''
open(H+"form.html","w",encoding="utf-8").write(page)
print(len(S),"answers,",total,"citations ->",H+"form.html")
