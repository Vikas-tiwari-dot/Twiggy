"""Twilio notifications (SMS, WhatsApp, voice) over the REST API. Disabled unless credentials are set; opt-in per user."""
import os,re,json,time,hmac,hashlib,base64,threading,sqlite3,urllib.parse
import httpx
q=track=None
PHONE=re.compile(r'^\+[1-9]\d{7,14}$'); STOP={'STOP','STOPALL','UNSUBSCRIBE','CANCEL','END','QUIT'}
MSG={'PLACED':'Twiggy Genie: order {o} is placed. Total ₹{t}. Delivery time is an estimate.','ACCEPTED':'Twiggy Genie: order {o} was accepted by the restaurant.','PREPARING':'Twiggy Genie: order {o} is being prepared.','OUT_FOR_DELIVERY':'Twiggy Genie: order {o} is out for delivery.','DELIVERED':'Twiggy Genie: order {o} was delivered.','CANCELLED':'Twiggy Genie: order {o} was cancelled.'}
def bind(qf,tf):
    global q,track; q,track=qf,tf; q('create table if not exists notif(id integer primary key,uid,k text unique,channel,status,sid,err,at)')
def cfg(): return {k:os.getenv(k,'') for k in('TWILIO_ACCOUNT_SID','TWILIO_AUTH_TOKEN','TWILIO_PHONE_NUMBER','TWILIO_WHATSAPP_NUMBER')}
def configured(): c=cfg(); return bool(c['TWILIO_ACCOUNT_SID'] and c['TWILIO_AUTH_TOKEN'] and (c['TWILIO_PHONE_NUMBER'] or c['TWILIO_WHATSAPP_NUMBER']))
def settings(p): return {'phone':'','sms':False,'whatsapp':False,'voice':False,**p.get('notify',{})}
def _post(path,data):
    c=cfg(); err='unknown'
    for i in range(3):
        try:
            r=httpx.post(f"{os.getenv('TWILIO_API_BASE','https://api.twilio.com')}/2010-04-01/Accounts/{c['TWILIO_ACCOUNT_SID']}/{path}.json",data=data,auth=(c['TWILIO_ACCOUNT_SID'],c['TWILIO_AUTH_TOKEN']),timeout=10)
            if r.status_code<300: return True,r.json().get('sid'),None
            err=f'HTTP {r.status_code}'
            if r.status_code<500 and r.status_code!=429: break
        except httpx.HTTPError as e: err=type(e).__name__
        time.sleep(float(os.getenv('NOTIFY_BACKOFF','1'))*(2**i))
    return False,None,err
def send(uid,p,channel,body,key):
    if channel not in('sms','whatsapp','voice'): return {'sent':False,'reason':'unknown channel'}
    if not configured(): return {'sent':False,'reason':'Twilio is not configured on this server'}
    s=settings(p); c=cfg()
    if not s.get(channel) or not PHONE.match(s['phone']): return {'sent':False,'reason':'not opted in'}
    frm={'sms':c['TWILIO_PHONE_NUMBER'],'voice':c['TWILIO_PHONE_NUMBER'],'whatsapp':c['TWILIO_WHATSAPP_NUMBER']}[channel]
    if not frm: return {'sent':False,'reason':f'no sender number configured for {channel}'}
    try: q('insert into notif(uid,k,channel,status,at) values(?,?,?,?,?)',uid,f'{key}:{channel}',channel,'sending',time.time())
    except sqlite3.IntegrityError: return {'sent':False,'reason':'duplicate'}
    pre='whatsapp:' if channel=='whatsapp' else ''; data={'To':pre+s['phone'],'From':pre+frm}
    if os.getenv('PUBLIC_BASE_URL'): data['StatusCallback']=os.environ['PUBLIC_BASE_URL'].rstrip('/')+'/webhooks/twilio/status'
    if channel=='voice': data['Twiml']='<Response><Say>'+re.sub(r'[<>&]','',body)+'</Say></Response>'
    else: data['Body']=body
    ok,sid,err=_post('Calls' if channel=='voice' else 'Messages',data)
    q('update notif set status=?,sid=?,err=? where k=?','accepted' if ok else 'failed',sid,err,f'{key}:{channel}')
    return {'sent':ok,'status':'accepted by Twilio (delivery not yet confirmed)' if ok else 'failed','sid':sid,'error':err}
def notify_order(uid,oid,status):
    x=q('select j from user where id=?',uid)
    if not x: return
    p=json.loads(x[0][0]); t=track(uid,oid)['order']['total']
    for ch in('sms','whatsapp')+(('voice',) if status in('OUT_FOR_DELIVERY','DELIVERED') else ()):
        send(uid,p,ch,MSG[status].format(o=oid,t=t),f'{oid}:{status}')
def on_order(uid,oid,status): threading.Thread(target=notify_order,args=(uid,oid,status),daemon=True).start()
def watcher():
    while True:
        try:
            for oid,uid in q('select id,uid from ord where at>?',time.time()-900):
                notify_order(uid,oid,track(uid,oid)['status'])
        except Exception: pass
        time.sleep(10)
def start():
    if configured(): threading.Thread(target=watcher,daemon=True).start()
def valid_sig(path,params,sig):
    t=os.getenv('TWILIO_AUTH_TOKEN',''); base=os.getenv('PUBLIC_BASE_URL','').rstrip('/')
    if not(t and base and sig): return False
    d=base+path+''.join(k+params[k] for k in sorted(params))
    return hmac.compare_digest(base64.b64encode(hmac.new(t.encode(),d.encode(),hashlib.sha1).digest()).decode(),sig)
def status_cb(params):
    st=params.get('MessageStatus') or params.get('CallStatus') or ''
    if params.get('MessageSid') or params.get('CallSid'):
        if st in('queued','sent','delivered','undelivered','failed','completed','busy','no-answer','ringing','in-progress'): q('update notif set status=? where sid=?',st,params.get('MessageSid') or params.get('CallSid'))
def inbound(params):
    ph=(params.get('From','')).replace('whatsapp:','')
    if params.get('Body','').strip().upper() in STOP and PHONE.match(ph):
        for uid,j in q('select id,j from user'):
            p=json.loads(j)
            if settings(p)['phone']==ph: p['notify']=dict(settings(p),sms=False,whatsapp=False,voice=False); q('update user set j=? where id=?',json.dumps(p),uid)
        return True
    return False
