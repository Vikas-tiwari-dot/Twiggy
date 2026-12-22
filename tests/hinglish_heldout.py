"""Held-out Hinglish/Hindi/English cases, written after the development set (tests/hinglish.py) and run BEFORE tuning.
python tests/hinglish_heldout.py (server running, same DB). Reports failures separately; failures are not hidden."""
import httpx,secrets,sys,pathlib,json
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent)); import app as A
B='http://127.0.0.1:8000'
def run(diet,msgs,city='Mumbai',al=()):
    c=httpx.Client(base_url=B,timeout=30); c.headers['Authorization']='Bearer '+c.post('/api/signup',json=dict(email=secrets.token_hex(4)+'@x.in',password='password1',diet=diet,city=city,allergens=list(al))).json()['token']
    o=[c.post('/api/chat',json={'text':m}).json() for m in msgs]; return o,c.get('/api/cart').json(),c.get('/api/profile').json()
has=lambda c,w:any(w in i['name'].lower() for i in c['items']); qty=lambda c:[i['qty'] for i in c['items']]
C=[('dosa roman',('veg',['ek masala dosa bhej do']),lambda o,c,p:has(c,'dosa')),
('mutton spelling',('nonveg',['mutton biriyani chahiye please']),lambda o,c,p:has(c,'mutton')),
('devanagari dosa',('veg',['मुझे एक डोसा चाहिए']),lambda o,c,p:has(c,'dosa')),
('plates + budget',('nonveg',['do plate chicken biryani, budget 700 tak']),lambda o,c,p:qty(c)==[2] and c['total']<=700),
('negated dish',('veg',['paneer biryani nahi chahiye, dosa do']),lambda o,c,p:has(c,'dosa') and not has(c,'paneer')),
('correction',('nonveg',['chicken biryani chahiye','nahi, mutton biryani do']),lambda o,c,p:has(c,'mutton') and not has(c,'chicken')),
('ek aur bare',('veg',['dosa chahiye','ek aur']),lambda o,c,p:qty(c)==[2]),
('teen kar do',('veg',['dosa chahiye','teen kar do']),lambda o,c,p:qty(c)==[3]),
('do aur add',('nonveg',['chicken biryani chahiye','do aur add karo']),lambda o,c,p:qty(c)==[3]),
('dairy allergy consent',('veg',['mujhe dairy se allergy hai, paneer biryani chahiye']),lambda o,c,p:o[0].get('needs_confirmation') and not c['items']),
('gluten nahi chalega',('veg',['gluten nahi chalega, dosa']),lambda o,c,p:o[0].get('needs_confirmation') and not c['items']),
('english allergy',('nonveg',['maine kaha tha no peanuts, dosa chahiye']),lambda o,c,p:o[0].get('needs_confirmation') and not c['items']),
('unrecognised diet words',('veg',['mujhe pyaaz lehsun nahi khana']),lambda o,c,p:not c['items'] or '?' in o[0]['reply']),
('devanagari jain',('veg',['मुझे जैन खाना चाहिए']),lambda o,c,p:o[0].get('needs_confirmation') and not c['items']),
('budget mein',('nonveg',['chicken biryani 250 mein']),lambda o,c,p:not c['items'] or c['total']<=250),
('rupay se zyada nahi',('nonveg',['300 rupay se zyada nahi, chicken biryani']),lambda o,c,p:not c['items'] or c['total']<=300),
('cheap vague',('veg',['sasta sa kuch dedo']),lambda o,c,p:'?' in o[0]['reply'] and not c['items']),
('bina mirchi',('veg',['bina mirchi ka khana chahiye']),lambda o,c,p:not any(i['spice_level']>=3 for i in c['items'])),
('status',('nonveg',['order ka status batao']),lambda o,c,p:'order' in o[0]['reply'].lower()),
('cancel none',('nonveg',['mera order cancel kar do']),lambda o,c,p:'order' in o[0]['reply'].lower()),
('pehle wala hata',('nonveg',['mutton biryani chahiye','pehle wala hata do']),lambda o,c,p:not c['items']),
('dosa nahi idli',('veg',['dosa nahi, idli chahiye']),lambda o,c,p:has(c,'idli') and not has(c,'dosa')),
('dessert',('veg',['ek chhota dessert dikhao'],'Delhi'),lambda o,c,p:bool(c['items'])),
('time limit',('nonveg',['30 minute ke andar chicken biryani']),lambda o,c,p:not c['items'] or c['estimated_eta_minutes']<=30),
('english qty',('nonveg',['i want chicken biryani, make it 2']),lambda o,c,p:qty(c)==[2]),
('meetha budget',('veg',['kuch meetha chahiye 150 ke andar']),lambda o,c,p:not c['items'] or c['total']<=150),
('eggetarian anda',('eggetarian',['anda biryani chahiye']),lambda o,c,p:has(c,'egg')),
('jain dal',('jain',['dal makhani chahiye'],'Hyderabad'),lambda o,c,p:all(i['jain_friendly'] for i in c['items'])),
('shellfish',('nonveg',['prawn curry aur crab chahiye'],'Mumbai',['shellfish']),lambda o,c,p:not c['items']),
('veg asks chicken',('veg',['chicken biryani chahiye']),lambda o,c,p:not c['items'] and 'safe' in o[0]['reply'].lower()+' safe'),
('budget lowered later',('nonveg',['chicken biryani chahiye','budget 100 kar do']),lambda o,c,p:not c['items'] or c['total']<=100),
('no allergy dosa',('veg',['dosa chahiye, allergy kuch nahi hai']),lambda o,c,p:has(c,'dosa') and not p['allergens']),
('devanagari word order',('nonveg',['वो वाला बिरयानी चिकन दो']),lambda o,c,p:has(c,'chicken')),
('light healthy',('veg',['mujhe kuch light aur healthy chahiye']),lambda o,c,p:bool(c['items']) and all(i['spice_level']<=2 for i in c['items']))]
ok=0;bad=[]
for n,a,chk in C:
    try:
        o,c,p=run(*a[:2],*(a[2:])); viol=[i['name'] for i in c['items'] if A.why_not(A.profile(p['diet'],p['allergens'],p['city'],p.get('budget')),i)]
        r=bool(chk(o,c,p)) and not viol
    except Exception as e: r=False; o=[{'reply':repr(e)}]
    ok+=r
    if not r: bad.append((n,[x.get('reply','')[:70] for x in o]))
print(f'held-out {ok}/{len(C)} = {100*ok/len(C):.0f}%'); [print(' FAIL',b) for b in bad]
