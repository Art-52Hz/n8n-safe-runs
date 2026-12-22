"""End-to-end test on the local n8n (127.0.0.1:5678): real runs, a local SMTP inbox and a local fake API."""
import json,time,email,sys,threading
from pathlib import Path
from datetime import date,timedelta
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import requests
from email.header import decode_header,make_header
from aiosmtpd.controller import Controller
A=json.loads(Path(r'C:\Allie\n8n\tai-khoan-n8n.json').read_text()); API=A['url'].replace('localhost','127.0.0.1')+'/api/v1'; H={'X-N8N-API-KEY':A['apiKey']}
P=Path(__file__).resolve().parents[1]/'workflows'; mails=[]; fails=[]
class Box:
    async def handle_DATA(self,s,ses,env):
        m=email.message_from_bytes(env.content); mails.append((str(make_header(decode_header(m['Subject']))),m.get_payload(decode=True).decode())); return '250 OK'
smtp=Controller(Box(),hostname='127.0.0.1',port=2525); smtp.start()
STATE={'bad':401}
class Fake(BaseHTTPRequestHandler):
    def do_GET(self):
        code={'/ok':200,'/bad':STATE['bad'],'/down':500}.get(self.path,404); self.send_response(code); self.end_headers(); self.wfile.write(b'{}')
    def log_message(self,*a): pass
srv=ThreadingHTTPServer(('127.0.0.1',8766),Fake); threading.Thread(target=srv.serve_forever,daemon=True).start()
def check(cond,what):
    print('PASS' if cond else 'FAIL',what);  (None if cond else fails.append(what))
def call(m,p,ok=(200,201),**k):
    r=requests.request(m,API+p,headers=H,timeout=30,**k)
    if r.status_code not in ok: raise SystemExit(f'{m} {p} {r.status_code} {r.text[:400]}')
    return r.json() if r.text else {}
made=[];creds=[]
def add(wf,active=True):
    r=call('POST','/workflows',json={k:wf[k] for k in('name','nodes','connections','settings')}); made.append(r['id'])
    if active: call('POST',f"/workflows/{r['id']}/activate",json={})
    return r['id']
def cred(name,typ,data):
    r=call('POST','/credentials',json={'name':name,'type':typ,'data':data}); creds.append(r['id']); return {typ:{'id':r['id'],'name':name}}
def load(f,smtpc,edits=(),fast=False):
    w=json.loads((P/f).read_text(encoding='utf-8')); w['name']='sr-test '+w['name']
    for n in w['nodes']:
        if n['type'].endswith('emailSend'): n['credentials']=smtpc
        if n['type'].endswith('.code'):
            c=n['parameters']['jsCode']
            for a,b in edits:
                if a in c: c=c.replace(a,b)
            n['parameters']['jsCode']=c
        if fast and n['type'].endswith('scheduleTrigger'): n['parameters']={'rule':{'interval':[{'field':'seconds','secondsInterval':20}]}}
    return w
def clean():
    for w in call('GET','/workflows?limit=250')['data']:
        if w['name'].startswith('sr-test'):
            requests.post(f"{API}/workflows/{w['id']}/deactivate",headers=H,json={}); requests.delete(f"{API}/workflows/{w['id']}",headers=H)
def got(word): return [m for m in mails if word in m[0]]
clean()
try:
    sc=cred('sr smtp','smtp',{'user':'','password':'','host':'127.0.0.1','port':2525,'secure':False,'disableStartTls':True})
    # ---------- 1: key expiry + API check ----------
    d3=(date.today()+timedelta(days=3)).isoformat(); dm1=(date.today()-timedelta(days=1)).isoformat(); d60=(date.today()+timedelta(days=60)).isoformat()
    keys=f"""keys: [
    {{ name: 'Soon key', expires: '{d3}', how: 'renew soon' }},
    {{ name: 'Old key', expires: '{dm1}', how: 'renew now' }},
    {{ name: 'Far key', expires: '{d60}', how: 'later' }},
    {{ name: 'Typo key', expires: '2027-13-45', how: 'x' }},
  ],
}};"""
    import re
    w=load('01-key-expiry-and-api-check.json',sc,fast=True)
    for n in w['nodes']:
        if n['name']=='Keys about to expire': n['parameters']['jsCode']=re.sub(r"keys: \[.*?\n\};",keys,n['parameters']['jsCode'],flags=re.S)
        if n['name']=='List APIs to test': n['parameters']['jsCode']=re.sub(r"const PROBES = \[.*?\];","const PROBES = [{name:'Good API',url:'http://127.0.0.1:8766/ok'},{name:'Bad key API',url:'http://127.0.0.1:8766/bad'},{name:'Broken API',url:'http://127.0.0.1:8766/down'},{name:'Gone API',url:'http://127.0.0.1:1/x'}];",n['parameters']['jsCode'],flags=re.S)
    kid=add(w); time.sleep(50)
    e=got('key(s) to renew'); check(len(e)==1,'one expiry email after 2+ runs'); 
    if e: print(e[0][1]); check('Soon key' in e[0][1] and 'Old key' in e[0][1] and 'Typo key' in e[0][1] and 'Far key' not in e[0][1],'expiry email lists soon/expired/typo, not far')
    a=got('API check'); check(len(a)==1,'one API email after 2+ runs')
    if a: print(a[0][1]); check('BAD KEY API: REJECTED'.lower() in a[0][1].lower() and 'Broken API: DOWN' in a[0][1] and 'Gone API: DOWN' in a[0][1] and 'Good API' not in a[0][1],'API email: rejected/down/unreachable, not the good one')
    STATE['bad']=200; time.sleep(25)
    a=got('API check'); check(len(a)==2 and 'Bad key API: works again' in a[-1][1],'recovery email when key works again')
    call('POST',f'/workflows/{kid}/deactivate',json={})
    # ---------- 2: no duplicates on retry ----------
    w=load('02-no-duplicates-on-retry.json',sc)
    for n in w['nodes']:
        if n['name']=='Create the record (replace me)':
            n.update({'type':'n8n-nodes-base.code','typeVersion':2,'parameters':{'jsCode':"for (const i of $input.all()) if (i.json.fail) throw new Error('create failed'); return $input.all().map(i=>({json:{fromEmail:'a@b.c',to:'x@y.z',subject:'created '+i.json.runKey,text:'ok'}}));"}})
    w['nodes'].append({'parameters':{"resource":"email","operation":"send","fromEmail":"={{ $json.fromEmail }}","toEmail":"={{ $json.to }}","subject":"={{ $json.subject }}","emailFormat":"text","text":"={{ $json.text }}","options":{}},
        'id':'sendc','name':'Send created','type':'n8n-nodes-base.emailSend','typeVersion':2.1,'position':[640,200],'credentials':sc,'webhookId':'sendc'})
    w['connections']['Create the record (replace me)']={'main':[[{'node':'Mark as done','type':'main','index':0},{'node':'Send created','type':'main','index':0}]]}
    add(w); time.sleep(3); url=A['url'].replace('localhost','127.0.0.1')+'/webhook/safe-runs-new-order'
    def post(b): r=requests.post(url,json=b,timeout=20); time.sleep(4); return r.status_code
    print('posts',post({'email':'Ann@x.com','orderId':'A1'}),post({'email':'ann@x.com ','orderId':'A1'}))
    check(len(got('created ann@x.com|a1'))==1,'same order twice (case/space differ) -> created once')
    post({'email':'bob@x.com','orderId':'B1','fail':True}); check(len(got('created bob'))==0,'failed create sends nothing')
    post({'email':'bob@x.com','orderId':'B1'}); check(len(got('created bob@x.com|b1'))==1,'retry after a failed run is NOT blocked')
    post({'email':'bob@x.com','orderId':'B1'}); check(len(got('created bob@x.com|b1'))==1,'third copy skipped')
    post({'email':'cy@x.com'}); check(len(got('created cy'))==0,'missing orderId -> nothing created (error)')
    # ---------- 3: AI JSON check ----------
    w=load('03-ai-json-check.json',sc); keep={'Check AI JSON','Build retry message'}
    nodes=[n for n in w['nodes'] if n['name'] in keep]
    nodes.insert(0,{'parameters':{'path':'sr-ai','httpMethod':'POST','responseMode':'lastNode','responseData':'allEntries','options':{}},'id':'h','name':'Hook','type':'n8n-nodes-base.webhook','typeVersion':2,'position':[0,0],'webhookId':'sr-ai'})
    nodes.insert(1,{'parameters':{'jsCode':'return $input.all().map(i=>({json:i.json.body}));'},'id':'u','name':'Unwrap','type':'n8n-nodes-base.code','typeVersion':2,'position':[100,0]})
    w2={'name':'sr-test ai','nodes':nodes,'settings':{'executionOrder':'v1'},'connections':{'Hook':{'main':[[{'node':'Unwrap','type':'main','index':0}]]},'Unwrap':{'main':[[{'node':'Check AI JSON','type':'main','index':0}]]}}}
    add(w2); time.sleep(3); u=A['url'].replace('localhost','127.0.0.1')+'/webhook/sr-ai'
    S=['{"title":"Desk lamp","price":24.5,"tags":["home"]}','Sure! Here is the JSON:\n```json\n{"title":"Desk lamp","price":24.5,"tags":["home"],}\n```','{"title":"Desk lamp","price":"24.50","tags":"home"}','{"title": "Desk lamp", "price": 24.5',
       '{\u201ctitle\u201d:\u201cLamp\u201d,\u201cprice\u201d:3,\u201ctags\u201d:[]}']
    R=[requests.post(u,json={'output':s},timeout=20).json()[0] for s in S]
    for r in R: print(r['ok'],r['problems'],r['fixes'])
    check(R[0]['ok'] and not R[0]['fixes'],'clean JSON passes untouched')
    check(R[1]['ok'] and len(R[1]['fixes'])>=2,'fenced + chatty + trailing comma is repaired')
    check(not R[2]['ok'] and len(R[2]['problems'])==2,'wrong types are caught (price, tags)')
    check(not R[3]['ok'] and 'cut off' in R[3]['problems'][0],'cut-off JSON is caught')
    check(R[4]['ok'],'curly quotes repaired')
finally:
    clean()
    for i in creds: requests.delete(f'{API}/credentials/{i}',headers=H)
    smtp.stop(); srv.shutdown(); print('mails',len(mails),'FAILS',fails)
