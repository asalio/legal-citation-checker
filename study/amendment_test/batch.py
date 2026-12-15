import json,subprocess,sys
out=[]
for n in sys.argv[1:]:
  s=json.loads(subprocess.check_output(['python3','gen.py',n]))
  sends=[x for x in s if not (x['name']=='computer' and x['input']['action']=='screenshot') and not (x['name']=='javascript_tool' and 'setTimeout' in x['input']['text'])]
  reads=[x for x in s if x['name']=='javascript_tool' and 'setTimeout' in x['input']['text']]
  out+=sends+[{"name":"computer","input":{"action":"screenshot","tabId":"seed","scale":0.2}},{"name":"computer","input":{"action":"screenshot","tabId":"tab-6","scale":0.2}}]+[reads[0],{"name":"computer","input":{"action":"screenshot","tabId":"tab-6","scale":0.2}},reads[1]]
print(json.dumps(out,ensure_ascii=False))
