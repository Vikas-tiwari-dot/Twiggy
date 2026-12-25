"""Browser test of the voice flow with a MOCK speech engine (not real speech). python3 tests/voice.py (system Python with Playwright; server running)."""
import json,secrets,sys
from playwright.sync_api import sync_playwright
import os
B=os.getenv('TWIGGY_TEST_BASE','http://127.0.0.1:8001')
MOCK="""window.__spoken=[];window.__ctl=[];
class SR{constructor(){window.__sr=this}start(){window.__lang=this.lang;if(window.__deny)setTimeout(()=>this.onerror&&this.onerror({error:'not-allowed'}),10)}stop(){this.onend&&this.onend()}emit(t){this.onresult&&this.onresult({results:[[{transcript:t}]]})}err(e){this.onerror&&this.onerror({error:e})}}
window.SpeechRecognition=SR;window.SpeechSynthesisUtterance=function(t){this.text=t};
Object.defineProperty(window,'speechSynthesis',{configurable:true,value:{speaking:false,speak(u){window.__spoken.push([u.text,u.lang])},cancel(){window.__ctl.push('cancel')},pause(){window.__ctl.push('pause')},resume(){window.__ctl.push('resume')}}});"""
res={}

def signup(page, diet='nonveg'):
    page.goto(B+'/#/signup')
    page.fill('[name=email]', secrets.token_hex(4)+'@x.in')
    page.fill('[name=password]', 'password123')
    page.fill('[name=confirm]', 'password123')
    page.click('#su-next')
    page.locator(f'label.chip:has(input[name="diet"][value="{diet}"])').click()
    page.click('#su-next')
    page.select_option('[name=city]', 'Mumbai')
    page.click('#su-submit')
    page.wait_for_selector('text=Tell Genie')

with sync_playwright() as p:
    br=p.chromium.launch(); g=br.new_page(); g.add_init_script(MOCK); reqs=[]
    g.on('request',lambda r:'/api/chat' in r.url and reqs.append(r.post_data))
    signup(g)
    g.goto(B+'/#/genie'); g.wait_for_selector('#mic'); g.select_option('#lang','hi-IN'); g.click('#mic'); res['listening_state']='Listening' in g.inner_text('#st')
    g.evaluate("window.__sr.emit('chicken biryani chahiye')"); res['lang_passed']=g.evaluate('window.__lang')=='hi-IN'
    res['live_transcript']=g.input_value('#m')=='chicken biryani chahiye'; res['not_auto_sent']=len(reqs)==0
    g.fill('#m','do chicken biryani chahiye'); g.click('form#f button'); g.wait_for_selector('[data-yn=yes]')
    res['voice_flag_sent']=json.loads(reqs[0])['voice'] is True and json.loads(reqs[0])['text']=='do chicken biryani chahiye'
    for phrase in ['confirm order','haan order kar do','yes']:
        g.click('#mic'); g.evaluate(f"window.__sr.emit('{phrase}')"); g.click('form#f button'); g.wait_for_timeout(700)
    orders=g.evaluate("fetch('/api/orders',{headers:{Authorization:'Bearer '+localStorage.T}}).then(r=>r.json())")
    res['voice_cannot_confirm']=orders==[] and g.locator('#log [data-yn=yes]').count() >= 1
    g.click('[data-yn=yes] >> nth=0'); g.wait_for_selector('text=is placed'); res['button_confirms']=len(g.evaluate("fetch('/api/orders',{headers:{Authorization:'Bearer '+localStorage.T}}).then(r=>r.json())"))==1
    g.check('#tts'); g.click('#mic'); g.evaluate("window.__sr.emit('order kahan hai')"); g.click('form#f button'); g.wait_for_timeout(800)
    res['speaks_reply']=len(g.evaluate('window.__spoken'))>=1
    n=len(g.evaluate('window.__spoken')); g.click('#pz'); g.click('#rs'); g.click('#rp'); c=g.evaluate('window.__ctl')
    res['pause_resume_replay']='pause' in c and 'resume' in c and len(g.evaluate('window.__spoken'))==n+1
    g.click('#stop'); res['stop']=g.evaluate('window.__ctl').count('cancel')>=2
    for e,word in [('not-allowed','permission'),('network','could not be reached'),('no-speech','did not hear'),('audio-capture','No microphone')]:
        g.click('#mic'); g.evaluate(f"window.__sr.err('{e}')"); res['err_'+e]=word in g.inner_text('#st')
    g.evaluate("window.__deny=true"); g.click('#mic'); g.wait_for_timeout(200); res['permission_denied']='permission' in g.inner_text('#st')
    g2=br.new_page(); g2.add_init_script("delete window.SpeechRecognition;delete window.webkitSpeechRecognition;"); signup(g2); g2.goto(B+'/#/genie'); g2.wait_for_selector('#mic'); g2.click('#mic'); res['unsupported_fallback']='not supported' in g2.inner_text('#st') and g2.is_enabled('#m')
    br.close()
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v]); sys.exit(not all(res.values()))
