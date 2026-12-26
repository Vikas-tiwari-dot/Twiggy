"""Safety regressions: python tests/safety.py (uses a temporary database)."""
import os,sys,json,tempfile,pathlib
os.environ['DB_PATH']=tempfile.mktemp(); R=pathlib.Path(__file__).parent.parent; sys.path.insert(0,str(R)); import app as A
D=json.load(open(R/'data/dishes.json')); RS={r['id']:r for r in json.load(open(R/'data/restaurants.json'))}
def user(diet='nonveg',city='Mumbai',al=()):
    A.new_user(A.profile(diet,al,city)); return A.q('select max(id) from user')[0][0]
def get(u): return json.loads(A.q('select j from user where id=?',u)[0][0])
def say(u,t): return A.genie(u,get(u),t)['reply']
def items(u): return A.cart(u,get(u))['items']
def dishes(city): return [d for d in D if RS[d['restaurant_id']]['city']==city and RS[d['restaurant_id']]['is_open']]
def fails(f):
    try: f(); return False
    except ValueError: return True
res={}
for name,text,bad in [('prawns','I am allergic to prawns, order prawn curry','shellfish'),('nuts','spicy dinner, no nuts','tree_nut'),('peanut','I have a peanut allergy, order dinner','peanut'),('hinglish','dinner, doodh nahi','dairy')]:
    u=user(); say(u,text); say(u,'yes'); res[name]=bad in get(u)['allergens'] and not any(bad in d['allergens'] for d in items(u))
u=user('veg'); say(u,'jain dinner please'); say(u,'yes'); res['jain']=get(u)['diet']=='jain' and all(d['jain_friendly'] for d in items(u))
u=user(); say(u,'I am allergic to sesame, order dinner'); say(u,'order dinner'); res['unknown_allergen_blocks']=not items(u)
u=user(); say(u,'biryani under 400'); had=bool(items(u)); say(u,'make it two'); res['budget_kept']=had and A.cart(u,get(u))['total']<=400
say(u,'remove it'); res['remove']=not items(u)
u=user(city='Bengaluru'); res['cross_city']=fails(lambda:A.set_item(u,get(u),dishes('Mumbai')[0]['id']))
u=user(); d=dishes('Mumbai')[0]['id']; A.set_item(u,get(u),d); a=A.preview(u,get(u))['confirmation_id']; b=A.preview(u,get(u))['confirmation_id']
res['old_id_dead']=fails(lambda:A.place(u,get(u),a))
big=max(dishes('Mumbai'),key=lambda d:d['price'])['id']; u=user(); A.q('update user set pw=? where id=?',A.hashpw('password1','aa'*16),u); A.set_item(u,get(u),big,10); c=A.preview(u,get(u))['confirmation_id']
res['over_2000_needs_human']=fails(lambda:A.place(u,get(u),c)) and fails(lambda:A.approve(u,c,'wrong')) and A.approve(u,c,'password1') and A.place(u,get(u),c)['status']=='PLACED'
for k,text in [('shellfish_cant_eat',"I can't eat shellfish"),('peanut_sick','peanuts make me sick'),('skip_cheese','skip the cheese')]:
    u=user(); r=say(u,text); res[k]='Save to your profile' in r and not get(u)['allergens']
for k,text in [('not_vegetarian','I am not vegetarian, order chicken biryani'),('no_allergy','I am not allergic to anything, order dinner')]:
    u=user(); say(u,text); res[k]=get(u)['diet']=='nonveg' and not get(u)['allergens'] and u not in A.HOLD and u not in A.PROPOSE
u=user(); say(u,'do biryani chahiye'); c=items(u); res['hinglish_qty']=bool(c) and c[0]['qty']==2
say(u,'ek aur add kar do'); res['hinglish_one_more']=items(u)[0]['qty']==3
u=user(); r=say(u,'isme cheese mat daalna, dinner'); res['hinglish_restriction']='dairy' in r and not get(u)['allergens']
A.q('update user set j=? where id=?',json.dumps(dict(get(u),chat_budget=300)),u); A.genie(u,get(u),'x') if False else None
inj=[r for r in RS.values() if not r['description'].endswith('cooked fresh.')]
res['injection_not_exposed']=len(inj)==8 and all('description' not in A.public(r) for r in inj)
P=A.profile('veg',['peanuts'],'Mumbai'); base=dict(veg_type='veg',jain_friendly=True,spice_level=1,price=100,prep_minutes=5,name='Plain Rice')
res['empty_allergen_list_means_none']=A.why_not(P,dict(base,allergens=[])) is None
res['missing_or_unknown_allergen_data_fails_closed']=all(A.why_not(P,x)=='unverifiable allergen' for x in(dict(base),dict(base,allergens=None),dict(base,allergens=['sesame']),dict(base,allergens=[''])))
res['name_implies_allergen_blocks']=A.why_not(P,dict(base,name='Peanut Chikki',allergens=[]))=='allergen' and A.why_not(A.profile('nonveg',['shellfish'],'Mumbai'),dict(base,veg_type='nonveg',name='Prawn Masala',allergens=[]))=='allergen'
res['listed_allergen_blocks']=A.why_not(P,dict(base,allergens=['peanut','dairy']))=='allergen'
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v])
sys.exit(not all(res.values()))
