"""Weather provider tests against a local stub of the weather API (not the live service). Server not required. python tests/weather.py"""
import os,sys,time,threading,pathlib,tempfile
os.environ.update(WEATHER_API_KEY='k',WEATHER_BASE_URL='http://127.0.0.1:8766',WEATHER_TIMEOUT='0.4',DB_PATH=tempfile.mktemp())
sys.path.insert(0,str(pathlib.Path(__file__).parent.parent)); import app as A, uvicorn
from starlette.applications import Starlette; from starlette.routing import Route; from starlette.responses import JSONResponse
MODE={'m':'ok','pop':0.1,'summary':'Clear','temp':30,'hits':0}
async def w(r):
    MODE['hits']+=1
    if MODE['m']=='slow': time.sleep(1)
    if MODE['m']=='401': return JSONResponse({'cod':401},401)
    if MODE['m']=='down': return JSONResponse({},503)
    return JSONResponse({'main':{'temp':MODE['temp']},'weather':[{'main':MODE['summary']}]})
async def f(r):
    if MODE['m']!='ok': return JSONResponse({},503)
    return JSONResponse({'list':[{'main':{'temp':MODE['temp']+2},'pop':MODE['pop']}]*3})
threading.Thread(target=lambda:uvicorn.run(Starlette(routes=[Route('/weather',w),Route('/forecast',f)]),port=8766,log_level='error'),daemon=True).start(); time.sleep(1.2)
res={}; A.new_user(A.profile('veg',['peanuts'],'Mumbai',600)); uid=A.q('select max(id) from user')[0][0]; P=lambda:__import__('json').loads(A.q('select j from user where id=?',uid)[0][0])
x=A.weather('Mumbai'); res['success']=x['available'] and x['forecast']['rain_chance']==0.1 and x['stale'] is False and x['source']=='OpenWeather' and abs(x['fetched_at']-time.time())<5
h=MODE['hits']; A.weather('Mumbai'); res['cache_hit']=MODE['hits']==h
A.WCACHE.clear(); MODE['m']='401'; x=A.weather('Pune'); res['invalid_key']=not x['available'] and 'rejected' in x['reason']
A.WCACHE.clear(); MODE['m']='slow'; t=time.time(); x=A.weather('Pune'); res['timeout']=not x['available'] and time.time()-t<3; time.sleep(1.5)
A.WCACHE.clear(); MODE['m']='ok'; A.weather('Delhi'); A.WCACHE[('Delhi',None,None)]['exp']=0; MODE['m']='down'; x=A.weather('Delhi'); res['stale_cache']=x['available'] and x['stale'] and 'older' in x['reason']
A.WCACHE[('Delhi',None,None)]['exp']=0; A.WCACHE[('Delhi',None,None)]['at']=time.time()-9000; x=A.weather('Delhi'); res['too_old_dropped']=not x['available']
MODE.update(m='ok',pop=0.8); A.WCACHE.clear(); s=A.suggestions(uid,P(),{'city':'Mumbai'})
res['rain_forecast_reason']=any('rain is likely' in d['why'] for d in s['dishes']) and s['weather']['forecast']['rain_chance']==0.8
res['diet_allergen_budget']=bool(s['dishes']) and all(d['veg_type']=='veg' and 'peanut' not in d['allergens'] and A.money(d['price'])['total']<=600 for d in s['dishes'])
res['reason_on_every_dish']=all(d['why'].startswith('Because') for d in s['dishes'])
s=A.suggestions(uid,P(),{'lat':'999','lon':'0'}); res['bad_location_falls_back']=s['city']=='Mumbai' and s['weather']['available']
os.environ.pop('WEATHER_API_KEY'); A.WCACHE.clear(); s=A.suggestions(uid,P(),{}); res['no_key_not_fake']=not s['weather']['available'] and 'WEATHER_API_KEY' in s['weather']['reason'] and bool(s['dishes'])
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v]); sys.exit(not all(res.values()))
