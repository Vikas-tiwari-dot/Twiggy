"""Core reliability: concurrency, duplicates, expiry, validation, lifecycle, server-side totals. Server running, same DB. python tests/core.py"""
import httpx,secrets,sys,threading,time,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent)); import app as A
B='http://127.0.0.1:8000'; res={}
def user(**k):
    c=httpx.Client(base_url=B,timeout=30); c.headers['Authorization']='Bearer '+c.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1',**k)).json()['token']; return c
c=user(diet='nonveg',city='Mumbai'); d=c.get('/api/dishes?max_price=300').json()[0]
r=c.post('/api/cart',json={'dish_id':d['id'],'quantity':1,'price':1,'total':1}).json(); res['server_prices']=r['items'][0]['price']==d['price'] and r['total']==A.money(d['price'])['total']
res['eta_includes_prep']=r['estimated_eta_minutes']>=d['prep_minutes']
c.delete('/api/cart'); out=[]
ts=[threading.Thread(target=lambda:out.append(c.post('/api/cart',json={'dish_id':d['id'],'quantity':1}).status_code)) for _ in range(10)]; [t.start() for t in ts]; [t.join() for t in ts]
res['no_lost_cart_updates']=c.get('/api/cart').json()['items'][0]['qty']==10
cid=c.post('/api/checkout/preview').json()['confirmation_id']; codes=[]
ts=[threading.Thread(target=lambda:codes.append(c.post('/api/orders',json={'confirmation_id':cid}).status_code)) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
res['concurrent_place_once']=codes.count(200)==1 and len(c.get('/api/orders').json())==1
oid=c.get('/api/orders').json()[0]['order_id']; st=[]
for age in(0,40,90,200,400): A.q('update ord set at=? where id=?',time.time()-age,oid); st.append(c.get('/api/orders/'+oid).json()['status'])
res['lifecycle']=st==['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED'] and c.post(f'/api/orders/{oid}/cancel').status_code==400
u=user(diet='veg',city='Pune'); res['isolation']=u.get('/api/orders/'+oid).status_code==400 and u.get('/api/orders').json()==[]
uid=A.q('select max(id) from user')[0][0]; A.q('update user set texp=? where id=?',time.time()-1,uid); res['token_expiry']=u.get('/api/cart').status_code==401
v=user(diet='veg',city='Pune'); v.post('/api/logout'); res['logout_revokes']=v.get('/api/cart').status_code==401
w=user(diet='veg',city='Pune'); w.put('/api/profile',json={'diet':'jain','allergens':['dairy'],'budget':400}); p=w.get('/api/profile').json(); em=w.get('/api/profile').json()['email'] if False else None
res['profile_persists']=p['diet']=='jain' and p['allergens']==['dairy'] and p['budget']==400
bad=[dict(diet='x',city='Pune'),dict(diet='veg',city='Atlantis'),dict(diet='veg',city='Pune',budget=-5),dict(diet='veg',city='Pune',budget='x'),dict(diet='veg',city='Pune',allergens=['sesame']),dict(city='Pune'),dict(diet='veg')]
res['eval_token_validation']=all(httpx.post(B+'/api/eval/token',json=b).status_code==400 for b in bad) and all(httpx.post(B+'/api/eval/token',json=dict(diet=x,city='Bangalore',allergens=['peanuts'],budget=500)).status_code==200 for x in('veg','nonveg','jain','eggetarian'))
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v]); sys.exit(not all(res.values()))
