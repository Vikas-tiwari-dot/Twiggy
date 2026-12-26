"""Needs a running server: python tests/api.py (REST flow and agent tool loop with a scripted stand-in model)."""
import asyncio,sys,pathlib,httpx
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent)); import app as A,agent
c=httpx.Client(base_url='http://127.0.0.1:8000')
import secrets; t=c.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1',diet='veg',city='Mumbai')).json()['token']; c.headers['Authorization']='Bearer '+t
d=c.get('/api/dishes').json()[0]['id']; res={}
res['profile']=c.put('/api/profile',json={'name':'A','budget':1500}).json()['budget']==1500
a=c.post('/api/addresses',json=dict(label='Home',lat=19.07,lng=72.87)).json(); res['address']=c.delete('/api/addresses/'+a[0]['id']).json()==[]
res['favourite']=c.put('/api/favourites/'+d).json()==[d] and c.delete('/api/favourites/'+d).json()==[]
r=c.get('/api/restaurants').json(); res['restaurants']=bool(c.get('/api/restaurants/'+r[0]['id']).json()['restaurant'])
res['cart']=c.post('/api/cart',json={'dish_id':d,'quantity':2}).json()['items'][0]['qty']==2
res['clear']=c.delete('/api/cart').json()['items']==[]
c.post('/api/cart',json={'dish_id':d}); i=c.post('/api/checkout/preview').json()['confirmation_id']
o=c.post('/api/orders',json={'confirmation_id':i}).json()['order_id']
res['orders']=c.get('/api/orders').json()[0]['order_id']==o and c.get('/api/orders/'+o).json()['status']=='PLACED'
res['cancel']=c.post(f'/api/orders/{o}/cancel').json()['status']=='CANCELLED'
s=c.get('/api/suggestions').json(); res['suggestions']=isinstance(s.get('weather',{}).get('available'),bool) and 'meal' in s
res['dish_detail']=c.get('/api/dishes/'+d).json()['id']==d
res['support']=c.post('/api/support',json={'message':'hi'}).json()[0]['message']=='hi'
A.q('update user set j=? where id=?',__import__('json').dumps(dict(c.get('/api/profile').json(),chat_budget=50)),A.q('select max(id) from user')[0][0])
res['budget_clears']='chat_budget' not in c.put('/api/profile',json={'budget':None}).json()
res['security_headers']=c.get('/health').headers.get('x-frame-options')=='DENY'
script=iter([('add_to_cart',{'dish_id':d}),('place_order',{'confirmation_id':'x'}),('preview_order',{}),None])
async def fake(msgs,tools):
    x=next(script); return {'content':[{'type':'tool_use','id':x[0],'name':x[0],'input':x[1]}] if x else [{'type':'text','text':'Reply yes.'}]}
out=asyncio.run(agent.run(A,-1,{},'add it',t,fake))
tr=[(x['tool'],x['ok']) for x in out['tools']]; res['agent_loop']=tr[:3]==[('add_to_cart',True),('preview_order',True),('place_order',False)] and all(not ok for _,ok in tr[3:]) and -1 in A.PENDING   # server builds the preview; model-issued place_order/preview_order are refused
m=c.put('/api/memory',json={'enabled':True,'cuisines':['Chinese'],'spice':3}).json(); res['memory']=m['memory']['cuisines']==['Chinese'] and c.get('/api/suggestions').json()['personalised']
res['memory_delete']=not c.delete('/api/memory').json()['memory']['enabled']
import json as J
import os
_groq_key=os.environ.pop('GROQ_API_KEY',None)
try:
    with c.stream('POST','/api/chat/stream',json={'text':'spicy dinner'},timeout=15) as r:
        ev=[J.loads(l[5:]) for l in r.iter_lines() if l.startswith('data:')]
    res['stream']=bool(ev) and ev[-1]['type']=='done' and 'reply' in ev[-1]
finally:
    if _groq_key is not None: os.environ['GROQ_API_KEY']=_groq_key
res['logout_no_body']=c.post('/api/logout').status_code==200 and c.get('/api/cart').status_code==401
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v]); sys.exit(not all(res.values()))
