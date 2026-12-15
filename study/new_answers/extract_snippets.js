// ChatGPT tab
const m=document.querySelector('main'); const d={url:location.href,links:m.querySelectorAll('a[href^="http"]').length,text:m.innerText};
location.href='http://127.0.0.1:8765/save?a=chatgpt&no=NN&d='+encodeURIComponent(JSON.stringify(d));
// Gemini tab (follow-up suggestion chips are not part of the answer and are left out)
const mc=[...document.querySelectorAll('message-content')].pop(); let t=mc.innerText; const el=mc.querySelector('elicitations');
if(el){const et=el.innerText.trim(); const i=t.lastIndexOf(et.slice(0,40)); if(i>0)t=t.slice(0,i)}
const mr=[...document.querySelectorAll('model-response')].pop(); const d={url:location.href,links:mr.querySelectorAll('a[href^="http"]').length,text:t.trim()};
location.href='http://127.0.0.1:8765/save?a=gemini&no=NN&d='+encodeURIComponent(JSON.stringify(d));
