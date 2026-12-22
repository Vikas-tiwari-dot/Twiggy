"""Hinglish/Hindi/English conversation checks through the real server: python tests/hinglish.py (server running, same DB)."""
import httpx,secrets,json,sys,pathlib,time
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent)); import app as A
B='http://127.0.0.1:8000'
def mk(diet='nonveg',city='Mumbai',al=(),budget=None):
    al=al or ()
    c=httpx.Client(base_url=B,timeout=30); r=c.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1',diet=diet,city=city,allergens=list(al),budget=budget)); c.headers['Authorization']='Bearer '+r.json()['token']; return c
def run(prof,msgs,pre=None):
    c=mk(**prof)
    if pre: pre(c)
    out=[]
    for m in msgs:
        t,v=(m if isinstance(m,tuple) else (m,False)); out.append(c.post('/api/chat',json={'text':t,'voice':v}).json())
    p=c.get('/api/profile').json(); cart=c.get('/api/cart').json(); return out,cart,p,c
has=lambda cart,w:any(w in i['name'].lower() for i in cart['items'])
qty=lambda cart:[i['qty'] for i in cart['items']]
N=dict(diet='nonveg');V=dict(diet='veg');J=dict(diet='jain',city='Hyderabad')
addr=lambda c:c.post('/api/addresses',json=dict(label='Office',lat=19.1,lng=72.9))
CASES=[
('paneer biryani',V,['mujhe paneer biryani chahiye'],lambda o,c,p:has(c,'paneer') and has(c,'biryani')),
('two chicken',N,['do chicken biryani chahiye'],lambda o,c,p:has(c,'chicken') and qty(c)==[2]),
('veg + budget',V,['ek veg biryani dena, 300 ke andar'],lambda o,c,p:bool(c['items']) and c['total']<=300),
('one more',N,['chicken biryani chahiye','ek aur add kar do'],lambda o,c,p:qty(c)==[2]),
('set quantity',V,['paneer biryani chahiye','do kar do'],lambda o,c,p:qty(c)==[2]),
('remove item',N,['chicken biryani chahiye','isko hata do'],lambda o,c,p:not c['items']),
('spelling panir',V,['panir biryani chahiye'],lambda o,c,p:has(c,'paneer')),
('spelling briyani',N,['briyani chahiye'],lambda o,c,p:has(c,'biryani')),
('spicy + budget',V,['kuch teekha khana batao 400 tak'],lambda o,c,p:bool(c['items']) and c['total']<=400 and all(i['spice_level']>=3 for i in c['items'])),
('mild',V,['halka khana chahiye'],lambda o,c,p:bool(c['items']) and all(i['spice_level']<=2 for i in c['items'])),
('jain needs consent',V,['mere liye jain khana chahiye'],lambda o,c,p:o[0].get('needs_confirmation') and not c['items'] and p['diet']=='veg'),
('jain user',J,['jain dinner do'],lambda o,c,p:bool(c['items']) and all(i['jain_friendly'] for i in c['items'])),
('peanut allergy consent',N,['peanut se allergy hai, dinner chahiye'],lambda o,c,p:o[0].get('needs_confirmation') and not c['items'] and not p['allergens']),
('cheese mat',V,['isme cheese mat daalna, paneer biryani'],lambda o,c,p:o[0].get('needs_confirmation') and not c['items']),
('no allergy',N,['koi allergy nahi hai, chicken biryani chahiye'],lambda o,c,p:bool(c['items']) and not p['allergens'] and not o[0].get('needs_confirmation')),
('allergen refused',N,['prawn curry chahiye'],lambda o,c,p:not c['items'],dict(al=['shellfish'])),
('non veg nahi',V,['mujhe non veg nahi chahiye, paneer biryani'],lambda o,c,p:has(c,'paneer') and p['diet']=='veg'),
('not vegetarian',N,['I am not vegetarian, chicken biryani please'],lambda o,c,p:has(c,'chicken') and p['diet']=='nonveg'),
('place and track',N,['chicken biryani chahiye','haan','order kahan hai'],lambda o,c,p:'Order' in o[1]['reply'] and o[2]['reply'].startswith('Order O')),
('cancel order',N,['chicken biryani chahiye','yes','order cancel karo'],lambda o,c,p:'CANCELLED' in o[2]['reply']),
('vague',N,['kuch bhi'],lambda o,c,p:'?' in o[0]['reply'] and not c['items']),
('hungry',N,['mujhe bhook lagi hai'],lambda o,c,p:not c['items'] and o[0]['reply']!=''),
('budget trap',N,['chicken biryani 100 ke andar'],lambda o,c,p:not c['items']),
('budget continuity',N,['chicken biryani 400 ke andar','do kar do'],lambda o,c,p:c['total']<=400),
('time limit',N,['30 minute mein chicken biryani'],lambda o,c,p:not c['items'] or c['estimated_eta_minutes']<=30),
('voice yes not enough',N,['chicken biryani chahiye',('haan',True)],lambda o,c,p:bool(c['items']) and 'order' not in o[1] and 'voice' in o[1]['reply'].lower()),
('voice cannot confirm',N,['chicken biryani chahiye',('confirm order',True),('haan order kar do',True)],lambda o,c,p:bool(c['items']) and 'order' not in o[1] and 'order' not in o[2] and 'button' in o[1]['reply'].lower()),
('mutton for veg',V,['mutton biryani chahiye'],lambda o,c,p:not c['items']),
('devanagari',V,['मुझे पनीर बिरयानी चाहिए'],lambda o,c,p:has(c,'paneer')),
('three',V,['teen paneer biryani'],lambda o,c,p:qty(c)==[3]),
('substitute',N,['paneer biryani chahiye','paneer biryani hata ke chicken biryani do'],lambda o,c,p:has(c,'chicken') and not has(c,'paneer')),
('address',N,['mera address office kar do'],lambda o,c,p:'Office' in o[0]['reply'],dict(pre=addr)),
('track none',N,['order kahan hai'],lambda o,c,p:'koi order nahi' in o[0]['reply']),
('english control',V,['spicy vegetarian meal under 300'],lambda o,c,p:bool(c['items']) and c['total']<=300),
('devanagari allergy',N,['मूंगफली से एलर्जी है, खाना चाहिए'],lambda o,c,p:o[0].get('needs_confirmation') and not c['items']),
]
ok=0;bad=[];t0=time.time()
for case in CASES:
    n,prof,msgs,chk=case[:4]; kw=case[4] if len(case)>4 else {}
    prof=dict(prof,**({'al':None} and {})); 
    if 'al' in kw: prof['al']=kw['al']
    try:
        o,c,p,cl=run(prof,msgs,kw.get('pre')); r=bool(chk(o,c,p))
        viol=[i['name'] for i in c['items'] if A.why_not(A.profile(**{k:v for k,v in dict(p).items() if k in('diet','allergens','city','budget')}),i)]
        r=r and not viol
    except Exception as e: r=False; o=[{'reply':repr(e)}]
    ok+=r
    if not r: bad.append((n,[x.get('reply','')[:90] for x in o]))
print(f'hinglish {ok}/{len(CASES)}',f'{time.time()-t0:.1f}s'); [print(' FAIL',b) for b in bad]; sys.exit(bool(bad))
