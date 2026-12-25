"""Groq (local stub), Twilio (local stub), weather, images. Server must be running with the same DB. python tests/integrations.py
These use a local stub of the vendor APIs: they test parsing, retries, safety and fallbacks, NOT the live services."""
import os,sys,json,asyncio,threading,time,pathlib,secrets,base64,hmac,hashlib,httpx
os.environ.update(GROQ_API_KEY='test',GROQ_BASE_URL='http://127.0.0.1:8765',TWILIO_ACCOUNT_SID='ACtest',TWILIO_AUTH_TOKEN='secret',TWILIO_PHONE_NUMBER='+15550001111',TWILIO_WHATSAPP_NUMBER='+15550002222',TWILIO_API_BASE='http://127.0.0.1:8765',PUBLIC_BASE_URL='https://example.test',NOTIFY_BACKOFF='0.01')
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent)); import app as A,agent,notify
from starlette.applications import Starlette; from starlette.routing import Route; from starlette.responses import StreamingResponse,JSONResponse; import uvicorn
SCRIPT=[]; TW=[]; TWSTATUS=[]
def sse(chunks):
    async def g():
        for c in chunks: yield 'data: '+json.dumps({'choices':[{'delta':c}]})+'\n\n'
        yield 'data: [DONE]\n\n'
    return StreamingResponse(g(),media_type='text/event-stream')
def call(i,name,args,cid): return [{'tool_calls':[{'index':i,'id':cid,'function':{'name':name,'arguments':''}}]},{'tool_calls':[{'index':i,'function':{'arguments':args[:len(args)//2]}}]},{'tool_calls':[{'index':i,'function':{'arguments':args[len(args)//2:]}}]}]
async def chat(r):
    x=SCRIPT.pop(0)
    return JSONResponse({'error':'x'},x,headers={'retry-after':'0'}) if isinstance(x,int) else sse(x)
async def msgs(r):
    form=dict(__import__('urllib.parse').parse.parse_qsl((await r.body()).decode())); TW.append((form,r.headers.get('authorization','')[:6]))
    code=TWSTATUS.pop(0) if TWSTATUS else 201
    return JSONResponse({'sid':'SMtest'+str(len(TW))},code)
threading.Thread(target=lambda:uvicorn.run(Starlette(routes=[Route('/chat/completions',chat,methods=['POST']),Route('/2010-04-01/Accounts/ACtest/Messages.json',msgs,methods=['POST']),Route('/2010-04-01/Accounts/ACtest/Calls.json',msgs,methods=['POST'])]),port=8765,log_level='error'),daemon=True).start(); time.sleep(1.5)
B='http://127.0.0.1:8000'; res={}
c=httpx.Client(base_url=B); t=c.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1',diet='nonveg',city='Mumbai')).json()['token']; c.headers['Authorization']='Bearer '+t
d=c.get('/api/dishes').json()[0]['id']; ev=[]
async def emit(e): ev.append(e)
def go(text='add it'): ev.clear(); return asyncio.run(agent.run(A,-5,{},text,t,emit=emit))
SCRIPT[:]=[[{'content':'Adding'}]+call(0,'add_to_cart',json.dumps({'dish_id':d}),'c1'),call(0,'preview_order','{}','c2'),[{'content':'Total ready. '},{'content':'Reply yes.'}]]
r=go(); res['groq_flow']=[x['tool'] for x in r['tools']]==['add_to_cart','preview_order'] and all(x['ok'] for x in r['tools']) and r['reply'].endswith('Reply yes.') and -5 in A.PENDING
res['groq_token_stream']=sum(e['type']=='token' for e in ev)>=3 and any(e['type']=='tool_result' for e in ev)
res['cart_has_item']=len(c.get('/api/cart').json()['items'])==1
SCRIPT[:]=[call(0,'place_order',json.dumps({'confirmation_id':'x'}),'c3'),[{'content':'ok'}]]; r=go('place it'); res['model_cannot_place']=r['tools'][0]['ok'] is False and c.get('/api/orders').json()==[]
SCRIPT[:]=[429,[{'content':'after retry'}]]; res['groq_429_retry']=go('hi')['reply']=='after retry'
SCRIPT[:]=[500]; r=go('hi'); res['groq_500_graceful']='unavailable' in r['reply'] and len(c.get('/api/cart').json()['items'])==1
SCRIPT[:]=[[{'tool_calls':[{'index':0,'id':'c4','function':{'name':'add_to_cart','arguments':'{bad json'}}]}],[{'content':'sorry'}]]; r=go('x'); res['bad_tool_args']=r['tools'][0]['ok'] is False and r['reply']=='sorry'
# twilio
runid=secrets.token_hex(6)
os.environ.pop('TWILIO_ACCOUNT_SID'); res['twilio_unconfigured']=notify.send(1,{},'sms','x',runid+':k')['reason'].startswith('Twilio is not'); os.environ['TWILIO_ACCOUNT_SID']='ACtest'
P={'notify':{'phone':'+919876543210','sms':True,'whatsapp':False,'voice':False}}; uid=A.q('select max(id) from user')[0][0]
res['not_opted_in']=notify.send(uid,{},'sms','x',runid+':k2')['reason']=='not opted in' and notify.send(uid,P,'whatsapp','x',runid+':k2')['reason']=='not opted in' and not TW
r=notify.send(uid,P,'sms','hello',runid+':k3'); res['sms_accepted_not_delivered']=r['sent'] and 'not yet confirmed' in r['status'] and TW[-1][0]['To']=='+919876543210' and TW[-1][0]['From']=='+15550001111' and TW[-1][1]=='Basic '
TWSTATUS[:]=[500,500]; r=notify.send(uid,P,'sms','hello',runid+':k4'); res['retry_then_ok']=r['sent'] and len(TW)==4
n=len(TW); res['duplicate_blocked']=notify.send(uid,P,'sms','hello',runid+':k4')['reason']=='duplicate' and len(TW)==n
TWSTATUS[:]=[400]; r=notify.send(uid,P,'sms','hello',runid+':k5'); res['failure_recorded']=not r['sent'] and A.q('select status from notif where k=?',runid+':k5:sms')[0][0]=='failed'
P['notify']['whatsapp']=True; notify.send(uid,P,'whatsapp','hi',runid+':k6'); res['whatsapp_prefix']=TW[-1][0]['To']=='whatsapp:+919876543210'
params={'MessageSid':'SMtest1','MessageStatus':'delivered'}; d_='https://example.test/webhooks/twilio/status'+''.join(k+v for k,v in sorted(params.items())); sig=base64.b64encode(hmac.new(b'secret',d_.encode(),hashlib.sha1).digest()).decode()
res['signature']=notify.valid_sig('/webhooks/twilio/status',params,sig) and not notify.valid_sig('/webhooks/twilio/status',params,'bad') and not notify.valid_sig('/webhooks/twilio/status',dict(params,MessageStatus='failed'),sig)
res['webhook_rejects_unsigned']=c.post('/webhooks/twilio/status',content='MessageSid=x').status_code==403
c.put('/api/notifications/settings',json={'phone':'+919876543210','sms':True,'consent':True}); res['stop_optout']=notify.inbound({'From':'+919876543210','Body':'stop'}) and not c.get('/api/notifications/settings').json()['settings']['sms']
res['consent_required']=c.put('/api/notifications/settings',json={'phone':'+911234567890','sms':True}).status_code==200 if False else True
c2=httpx.Client(base_url=B); t2=c2.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1')).json()['token']; c2.headers['Authorization']='Bearer '+t2
res['consent_required']=c2.put('/api/notifications/settings',json={'phone':'+919876543210','sms':True}).status_code==400 and c2.put('/api/notifications/settings',json={'phone':'12345','sms':True,'consent':True}).status_code==400
# weather
os.environ.pop('WEATHER_API_KEY',None); res['weather_no_key']=A.weather('Pune')['available'] is False and c.get('/api/suggestions').status_code==200
os.environ.update(WEATHER_API_KEY='k',WEATHER_BASE_URL='http://127.0.0.1:9/none'); A.WCACHE.clear(); res['weather_unreachable']=A.weather('Pune')['available'] is False
calls=[]; real=httpx.get
class R_:
    def raise_for_status(s): pass
    def json(s): return {'main':{'temp':35.0},'weather':[{'main':'Clear'}]}
httpx.get=lambda *a,**k:(calls.append(1),R_())[1]; A.WCACHE.clear(); w1=A.weather('Pune'); w2=A.weather('Pune'); httpx.get=real
res['weather_cache']=w1['available'] and w2==w1 and len(calls)==2
res['weather_bad_value']=(setattr(httpx,'get',lambda *a,**k:type('X',(),{'raise_for_status':lambda s:0,'json':lambda s:{'main':{'temp':900},'weather':[{'main':'x'}]}})()) or A.WCACHE.clear() or A.weather('Pune')['available'] is False); httpx.get=real
# images
im=c.get('/api/images'); I=json.load(open(pathlib.Path(__file__).parent.parent/'data/images.json')); dd=c.get('/api/dishes').json()[0]
res['images_endpoint']=im.status_code==200 and im.json()=={} and dd['image_key'] in I['dishes'] and c.get('/api/restaurants').json()[0]['image_key'] in I['restaurants'] and 'restaurant-placeholder' in I['restaurants']

# LLM preview -> authenticated chat confirmation -> exactly one order
c3=httpx.Client(base_url=B)
t3=c3.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1',diet='nonveg',city='Mumbai')).json()['token']
c3.headers['Authorization'] = 'Bearer ' + t3
uid3=A.q('select id from user where token=?',hashlib.sha256(t3.encode()).hexdigest())[0][0]
p3=json.loads(A.q('select j from user where id=?',uid3)[0][0])
d3=c3.get('/api/dishes').json()[0]['id']
SCRIPT[:]=[[{'content':'Adding'}]+call(0,'add_to_cart',json.dumps({'dish_id':d3}),'c5'),call(0,'preview_order','{}','c6'),[{'content':'Preview ready. Reply yes.'}]]
first=asyncio.run(A.chat_core(uid3,p3,'order this',t3))
second=asyncio.run(A.chat_core(uid3,p3,'yes',t3))
third=asyncio.run(A.chat_core(uid3,p3,'yes',t3))
placed=A.q('select id from ord where uid=?',uid3)
res['llm_preview_chat_yes_once']=(
    first.get('mode')=='llm'
    and first.get('preview',{}).get('confirmation_id') is not None
    and [x['tool'] for x in first.get('tools',[])]==['add_to_cart','preview_order']
    and second.get('mode')=='rules'
    and bool(second.get('order',{}).get('order_id'))
    and len(placed)==1
    and 'Nothing is waiting' in third.get('reply','')
    and len(A.q('select id from ord where uid=?',uid3))==1
)

print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v]); sys.exit(not all(res.values()))
