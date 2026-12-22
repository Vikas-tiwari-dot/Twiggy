"""Group-order permission tests; needs a running server (same DB). python tests/group.py"""
import httpx,secrets,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent)); import app as A
B='http://127.0.0.1:8000'
def user(diet,city='Mumbai',**k):
    c=httpx.Client(base_url=B); c.headers['Authorization']='Bearer '+c.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1',diet=diet,city=city,**k)).json()['token']; return c
o,f,x=user('nonveg'),user('veg'),user('veg')
g=o.post('/api/groups',json={'budget':5000}).json()['id']; res={}
res['stranger_blocked']='Join' in x.get('/api/groups/'+g).json()['error']
f.post(f'/api/groups/{g}/join'); ds=o.get('/api/dishes?max_price=300').json()
nv=next(d for d in ds if d['veg_type']=='nonveg'); vg=next(d for d in f.get('/api/dishes').json() if d['restaurant_id']==nv['restaurant_id'] and d['veg_type']=='veg')
res['owner_adds']=o.post(f'/api/groups/{g}/items',json={'dish_id':nv['id']}).status_code==200
res['diet_enforced']=f.post(f'/api/groups/{g}/items',json={'dish_id':nv['id']}).status_code==400
res['friend_adds']=f.post(f'/api/groups/{g}/items',json={'dish_id':vg['id'],'quantity':2}).status_code==200
v=o.get('/api/groups/'+g).json(); res['attribution']=[len(m['items']) for m in v['members']]==[1,1] and v['members'][1]['items'][0]['qty']==2
res['friend_cannot_remove_owner']=f.delete(f'/api/groups/{g}/members/1').status_code==400
res['friend_cannot_preview']=f.post(f'/api/groups/{g}/preview').status_code==400
res['no_place_without_preview']=o.post(f'/api/groups/{g}/place',json={'confirmation_id':'x'}).status_code==400
pv=o.post(f'/api/groups/{g}/preview').json(); res['locked']=f.post(f'/api/groups/{g}/items',json={'dish_id':vg['id']}).status_code==400
res['other_user_confirmation']=f.post(f'/api/groups/{g}/place',json={'confirmation_id':pv['confirmation_id']}).status_code==400
o.post(f'/api/groups/{g}/reopen'); res['reopen_invalidates']=o.post(f'/api/groups/{g}/place',json={'confirmation_id':pv['confirmation_id']}).status_code==400
pv=o.post(f'/api/groups/{g}/preview').json(); r=o.post(f'/api/groups/{g}/place',json={'confirmation_id':pv['confirmation_id']}); res['placed']=r.json().get('status')=='PLACED'
res['duplicate_rejected']=o.post(f'/api/groups/{g}/place',json={'confirmation_id':pv['confirmation_id']}).status_code==400
res['order_visible']=f.get('/api/groups/'+g).json()['order']['status']=='PLACED'
g2=o.post('/api/groups',json={'hours':0.1}).json()['id']; A.q('update grp set exp=0 where id=?',g2); res['expired_link']='expired' in x.get('/api/groups/'+g2).json()['error'] and x.post(f'/api/groups/{g2}/join').status_code==400
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v]); sys.exit(not all(res.values()))
