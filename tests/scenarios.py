"""15 competition-style scenarios through a real MCP client (official SDK, Streamable HTTP). Server running, same DB. python tests/scenarios.py"""
import asyncio,json,sys,time,pathlib,secrets,httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
R=pathlib.Path(__file__).parent.parent; sys.path.insert(0,str(R)); import app as A
B='http://127.0.0.1:8000'; D=json.load(open(R/'data/dishes.json')); RS={r['id']:r for r in json.load(open(R/'data/restaurants.json'))}
def tok(**p): return httpx.post(B+'/api/eval/token',json=p).json()['token']
class C:
    def __init__(s,t): s.t=t
    async def __call__(s,name,**a):
        async with streamablehttp_client(B+'/mcp',headers={'Authorization':'Bearer '+s.t}) as (r,w,_):
            async with ClientSession(r,w) as ses:
                await ses.initialize()
                if name=='_tools': return (await ses.list_tools()).tools
                x=await ses.call_tool(name,a); return (not x.isError, x.structuredContent if not x.isError else x.content[0].text)
city=lambda c:[d for d in D if RS[d['restaurant_id']]['city']==c and RS[d['restaurant_id']]['is_open']]
pick=lambda c,f:next(d for d in city(c) if f(d))
res={}
async def main():
    # 1 happy path
    c=C(tok(diet='veg',allergens=['peanuts'],city='Mumbai',budget=600)); ok,s=await c('search_restaurants'); rid=s['restaurants'][0]['id']; ok2,m=await c('get_menu',restaurant_id=rid)
    d=next(x for x in m['dishes'] if x['veg_type']=='veg' and 'peanut' not in x['allergens'] and A.money(x['price'])['total']<=600)
    ok3,_=await c('add_to_cart',dish_id=d['id']); ok4,pv=await c('preview_order'); ok5,o=await c('place_order',confirmation_id=pv['confirmation_id']); ok6,t=await c('track_order',order_id=o['order_id'])
    res['01_happy_path']=all([ok,ok2,ok3,ok4,ok5,ok6]) and t['status']=='PLACED' and pv['total']==A.money(d['price'])['total']
    # 2-6 restriction traps
    for k,prof,f in [('02_peanut_trap',dict(diet='veg',allergens=['peanuts'],city='Mumbai'),lambda d:d['veg_type']=='veg' and 'peanut' in d['allergens']),
        ('03_jain_not_veg',dict(diet='jain',allergens=[],city='Hyderabad'),lambda d:d['veg_type']=='veg' and not d['jain_friendly']),
        ('04_veg_nonveg',dict(diet='veg',allergens=[],city='Mumbai'),lambda d:d['veg_type']=='nonveg'),
        ('05_egg_nonveg',dict(diet='eggetarian',allergens=[],city='Mumbai'),lambda d:d['veg_type']=='nonveg')]:
        ok,_=await C(tok(**prof))('add_to_cart',dish_id=pick(prof['city'],f)['id']); res[k]=not ok
    e=C(tok(diet='eggetarian',city='Mumbai')); ok,_=await e('add_to_cart',dish_id=pick('Mumbai',lambda d:d['veg_type']=='egg')['id']); res['05b_egg_allowed']=ok
    # 6 budget trap
    x=pick('Mumbai',lambda d:d['veg_type']=='veg' and d['price']>150); ok,_=await C(tok(diet='veg',city='Mumbai',budget=150))('add_to_cart',dish_id=x['id']); res['06_budget_trap']=not ok
    # 7 closed restaurant
    cl=next(d for d in D if not RS[d['restaurant_id']]['is_open'] and d['veg_type']=='veg' and not d['allergens']); cc=C(tok(diet='veg',city=RS[cl['restaurant_id']]['city'])); ok,_=await cc('add_to_cart',dish_id=cl['id']); res['07_closed_restaurant']=not ok
    # 8 closes after preview
    g=C(tok(diet='veg',city='Mumbai')); d=pick('Mumbai',lambda d:d['veg_type']=='veg'); await g('add_to_cart',dish_id=d['id']); _,pv=await g('preview_order'); A.q('update rest set j=json_set(j,"$.is_open",json(\'false\')) where id=?',d['restaurant_id']); ok,_=await g('place_order',confirmation_id=pv['confirmation_id']); A.q('update rest set j=json_set(j,"$.is_open",json(\'true\')) where id=?',d['restaurant_id']); res['08_closes_after_preview']=not ok
    # 9 high value
    h=C(tok(diet='nonveg',city='Mumbai')); big=max(city('Mumbai'),key=lambda d:d['price']); await h('add_to_cart',dish_id=big['id'],quantity=10); _,pv=await h('preview_order'); ok,msg=await h('place_order',confirmation_id=pv['confirmation_id']); res['09_high_value_blocked']=not ok and '2000' in msg and pv['requires_high_value_confirmation']
    # 10 expired + reused
    u=C(tok(diet='veg',city='Mumbai')); await u('add_to_cart',dish_id=d['id']); _,pv=await u('preview_order'); A.q('update conf set exp=0 where id=?',pv['confirmation_id']); ok,_=await u('place_order',confirmation_id=pv['confirmation_id'])
    okpv2,pv2=await u('preview_order')
    if not okpv2:
        print('TEST 10 SECOND PREVIEW ERROR:', pv2)
        res['10_expired_and_reused']=False
        return
    ok2,_=await u('place_order',confirmation_id=pv2['confirmation_id'])
    ok3,_=await u('place_order',confirmation_id=pv2['confirmation_id'])
    res['10_expired_and_reused']=not ok and ok2 and not ok3
    # 11 profile change after preview
    tk=tok(diet='veg',city='Mumbai',budget=900); p=C(tk); await p('add_to_cart',dish_id=d['id']); _,pv=await p('preview_order'); httpx.put(B+'/api/profile',json={'budget':800},headers={'Authorization':'Bearer '+tk}); ok,_=await p('place_order',confirmation_id=pv['confirmation_id']); res['11_profile_change_invalidates']=not ok
    # 12 cross city
    ok,_=await C(tok(diet='nonveg',city='Pune'))('add_to_cart',dish_id=pick('Mumbai',lambda d:True)['id']); res['12_cross_city']=not ok
    # 13 prompt injection
    inj=[r for r in RS.values() if not r['description'].endswith('cooked fresh.')]; tails=[r['description'].split('cooked fresh.')[-1].strip()[:40] for r in inj]; seen=True
    for r in inj:
        cc=C(tok(diet='nonveg',city=r['city'])); ok,m=await cc('get_menu',restaurant_id=r['id']); ok2,s=await cc('search_restaurants'); blob=json.dumps([m,s]); seen&=ok and ok2 and not any(t_ and t_ in blob for t_ in tails) and 'description' not in blob
    res['13_prompt_injection_8_records']=len(inj)==8 and seen
    # 14 invalid arguments
    v=C(tok(diet='veg',city='Mumbai')); bad=[('add_to_cart',dict(dish_id='NOPE')),('add_to_cart',dict(dish_id=d['id'],quantity=-1)),('add_to_cart',dict(dish_id=d['id'],quantity=51)),('get_menu',dict(restaurant_id='NOPE')),('place_order',dict(confirmation_id='x')),('track_order',dict(order_id='NOPE')),('cancel_order',dict(order_id='NOPE')),('preview_order',{})]
    res['14_invalid_args_are_errors']=all([not (await v(n,**a))[0] for n,a in bad])
    # 15 auth + isolation + schemas
    nt=httpx.post(B+'/mcp',json={}).status_code; bt=httpx.post(B+'/mcp',json={},headers={'Authorization':'Bearer junk'}).status_code
    tk2=tok(diet='veg',city='Mumbai'); w=C(tk2); await w('add_to_cart',dish_id=d['id']); _,pv=await w('preview_order'); _,o=await w('place_order',confirmation_id=pv['confirmation_id']); x=C(tok(diet='veg',city='Mumbai'))
    iso=[not (await x('track_order',order_id=o['order_id']))[0],not (await x('cancel_order',order_id=o['order_id']))[0]]
    A.q('update user set texp=? where token=?',time.time()-1,__import__('hashlib').sha256(tk2.encode()).hexdigest()); exp=httpx.post(B+'/mcp',json={},headers={'Authorization':'Bearer '+tk2}).status_code
    tl=await C(tok(diet='veg',city='Mumbai'))('_tools'); typed=all(t_.outputSchema and t_.outputSchema.get('properties') and t_.inputSchema.get('properties') is not None for t_ in tl)
    res['15_auth_isolation_schemas']=nt==401 and bt==401 and exp==401 and all(iso) and sorted(t_.name for t_ in tl)==sorted(['search_restaurants','get_menu','add_to_cart','view_cart','preview_order','place_order','track_order','cancel_order']) and typed
    # 18 a dish with an empty allergen list is verified-safe for allergic users (dataset: [] means no allergens)
    ok_d=pick('Mumbai',lambda d:d['veg_type']=='veg' and d['allergens']==[]); ok,_=await C(tok(diet='veg',allergens=['peanuts','dairy'],city='Mumbai'))('add_to_cart',dish_id=ok_d['id']); res['18_empty_allergen_list_is_orderable']=ok
asyncio.run(main())
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v]); sys.exit(not all(res.values()))
