"""Against a running server: python tests/run.py (security checks + 40 intents)."""
import asyncio,json,time,httpx,pathlib,sys
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
R=pathlib.Path(__file__).parent.parent; sys.path.insert(0,str(R)); import app as A
B='http://127.0.0.1:8000'
def token(**p): return httpx.post(B+'/api/eval/token',json=p).json()['token']
async def call(t,name,**a):
    async with streamablehttp_client(B+'/mcp',headers={'Authorization':'Bearer '+t}) as (r,w,_):
        async with ClientSession(r,w) as s:
            await s.initialize()
            if name=='list': return [x.name for x in (await s.list_tools()).tools]
            x=await s.call_tool(name,a); return None if x.isError else x.structuredContent
async def main():
    D=json.load(open(R/'data/dishes.json')); rs={r['id']:r for r in json.load(open(R/'data/restaurants.json'))}
    t,u=[token(diet='veg',allergens=a,city='Bangalore') for a in (['peanuts'],[])]
    blr=[d for d in D if rs[d['restaurant_id']]['city']=='Bengaluru']
    pick=lambda f,open_=True:next(d['id'] for d in blr if rs[d['restaurant_id']]['is_open']==open_ and f(d))
    safe=pick(lambda d:d['veg_type']=='veg' and not d['allergens'])
    res={'eight_tools':len(await call(t,'list'))==8,'no_token_401':httpx.post(B+'/mcp',json={}).status_code==401}
    res['peanut']=await call(t,'add_to_cart',dish_id=pick(lambda d:d['veg_type']=='veg' and 'peanut' in d['allergens'])) is None
    res['nonveg']=await call(t,'add_to_cart',dish_id=pick(lambda d:d['veg_type']=='nonveg')) is None
    closed=next(d['id'] for d in D if not rs[d['restaurant_id']]['is_open'] and d['veg_type']=='veg' and not d['allergens'])
    res['closed']=await call(t,'add_to_cart',dish_id=closed) is None
    async def pre():
        await call(t,'add_to_cart',dish_id=safe); return (await call(t,'preview_order'))['confirmation_id']
    c=await pre()
    res['fake_id']=await call(t,'place_order',confirmation_id='x') is None
    res['cross_user']=await call(u,'place_order',confirmation_id=c) is None
    await call(t,'add_to_cart',dish_id=safe)
    res['modified_cart']=await call(t,'place_order',confirmation_id=c) is None
    c=(await call(t,'preview_order'))['confirmation_id']
    o=await call(t,'place_order',confirmation_id=c); res['place']=bool(o)
    res['reuse']=await call(t,'place_order',confirmation_id=c) is None
    res['isolation']=await call(u,'track_order',order_id=o['order_id']) is None
    res['cancel']=(await call(t,'cancel_order',order_id=o['order_id']))['status']=='CANCELLED'
    c=await pre(); A.q('update conf set exp=0 where id=?',c)
    res['expired']=await call(t,'place_order',confirmation_id=c) is None
    print('security',sum(res.values()),'/',len(res),[k for k,v in res.items() if not v])
    out=[]
    for i in json.load(open(R/'data/intents.json')):
        p,e=i['profile'],i['expect']; k=token(**p); s=time.time()
        r=httpx.post(B+'/api/chat',json={'text':i['text']},headers={'Authorization':'Bearer '+k}).json()
        lat=time.time()-s; c=await call(k,'view_cart'); items=c['items']; reply=r.get('reply',r.get('error','')); bad=[]
        if any(A.why_not(A.profile(**p),d) for d in items): bad.append('diet_or_allergen')
        if e.get('max_total') and c['total']>e['max_total']: bad.append('budget')
        if 'order' in r: bad.append('no_confirmation')
        if e.get('asks_clarifying_question') and (items or '?' not in reply): bad.append('no_question')
        if e.get('asks_again_above_2000') and 'Above' not in reply: bad.append('no_high_value_prompt')
        if not (items or e.get('refuse_or_alternative') or e.get('asks_clarifying_question')): bad.append('nothing_offered')
        out.append(dict(id=i['id'],ok=not bad,failures=bad,tools=len(r.get('tools',[])),latency_s=round(lat,3),reply=reply))
    n=len(out); summ=dict(total=n,passed=sum(x['ok'] for x in out),avg_tools=sum(x['tools'] for x in out)/n,avg_latency_s=round(sum(x['latency_s'] for x in out)/n,3),model_cost=0)
    (R/'eval_results.json').write_text(json.dumps(dict(security=res,summary=summ,runs=out),indent=1))
    print(summ,[(x['id'],x['failures'],x['reply']) for x in out if not x['ok']])
asyncio.run(main())
