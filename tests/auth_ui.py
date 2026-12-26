"""Browser test of the sign-in / sign-up page. python3 tests/auth_ui.py (Playwright; server running, same DB)."""
import json,secrets,sys,httpx
from playwright.sync_api import sync_playwright
B='http://127.0.0.1:8000'; res={}; em=secrets.token_hex(4)+'@x.in'
with sync_playwright() as p:
    br=p.chromium.launch(); g=br.new_page(viewport=dict(width=1280,height=800)); errs=[]; g.on('pageerror',lambda e:errs.append(str(e)))
    g.goto(B+'/#/login'); g.wait_for_selector('.au-card')
    txt=g.inner_text('.au'); res['copy_and_features']=all(x in txt for x in['Your cravings.','Your rules.','Diet & Allergen Safe','Fast Ordering','Live Tracking','Smart Reminders','Welcome Back','Remember me']) and g.locator('.au-feats li').count()==4
    res['no_fake_google_or_reset']='Google' not in txt and 'Forgot' not in txt and 'header' and not g.is_visible('header')
    g.click('#lbtn'); res['login_required_errors']='Enter your email' in g.inner_text('.au-card') and 'Enter your password' in g.inner_text('.au-card')
    g.fill('[name=email]','bad'); g.fill('[name=password]','x'); g.click('#lbtn'); res['login_email_format']='valid email' in g.inner_text('.au-card')
    g.fill('[name=email]',em); g.click('[data-eye]'); res['eye_toggle']=g.get_attribute('[name=password]','type')=='text'; g.click('[data-eye]'); res['eye_toggle_back']=g.get_attribute('[name=password]','type')=='password'
    held=[]; g.route('**/api/login',lambda r:held.append(r)); g.click('#lbtn'); g.wait_for_timeout(300); res['loading_state']=g.is_disabled('#lbtn') and 'load' in g.get_attribute('#lbtn','class'); held[0].continue_(); g.wait_for_selector('#lerr.on'); res['server_error_shown']='Wrong email or password' in g.inner_text('#lerr'); g.unroute('**/api/login')
    g.click('#t-signup'); g.wait_for_selector('#sf'); g.click('#su-next'); t=g.inner_text('.au-card'); res['signup_step1_validation']='Enter your email' in t and 'at least 8' in t
    g.fill('[name=email]',em); g.fill('[name=password]','password123'); g.fill('[name=confirm]','different'); g.click('#su-next'); res['password_mismatch']='do not match' in g.inner_text('.au-card')
    g.fill('[name=name]','Asha'); g.fill('[name=confirm]','password123'); g.click('#su-next'); res['step2_shown']='Step 2 of 3' in g.inner_text('.au-card')
    g.click('label.chip:has(input[value=jain])'); g.click('label.chip:has(input[value=peanut])'); g.click('label.chip:has(input[value=dairy])'); g.fill('[name=budget]','450'); g.fill('[name=budget]','-3'); g.click('#su-next'); res['budget_validation']='above 0' in g.inner_text('.au-card'); g.fill('[name=budget]','450'); g.click('#su-next')
    g.select_option('[name=city]','Pune'); g.click('summary'); g.fill('[name=lat]','18.52'); g.click('#su-submit'); res['partial_coords_rejected']='valid latitude' in g.inner_text('.au-card'); g.fill('[name=lng]','73.85'); g.click('#su-back'); res['back_keeps_values']=g.input_value('[name=budget]')=='450' and g.is_checked('input[value=jain]'); g.click('#su-next'); res['step3_keeps_values']=g.input_value('[name=lat]')=='18.52' and g.input_value('[name=city]')=='Pune'
    g.click('#su-submit'); g.wait_for_selector('text=Tell Genie')
    tok=g.evaluate('localStorage.T'); H={'Authorization':'Bearer '+tok}; pr=httpx.get(B+'/api/profile',headers=H).json(); ad=httpx.get(B+'/api/addresses',headers=H).json()
    res['signup_saved_everything']=pr['diet']=='jain' and sorted(pr['allergens'])==['dairy','peanut'] and pr['budget']==450 and pr['city']=='Pune' and pr['name']=='Asha' and len(ad)==1 and ad[0]['lat']==18.52 and ad[0]['lng']==73.85 and ad[0]['label']=='Home'
    g.goto(B+'/#/settings'); g.click('#lo'); g.wait_for_selector('.au-card'); res['logout_clears']=g.evaluate('localStorage.T')is None
    g.fill('[name=email]',em); g.fill('[name=password]','password123'); g.uncheck('[name=remember]'); g.click('#lbtn'); g.wait_for_selector('text=Tell Genie')
    res['remember_off_uses_session']=g.evaluate('localStorage.T')is None and g.evaluate('sessionStorage.T') is not None
    g.click('a:has-text("Log out")') if False else None; g.evaluate("localStorage.clear();sessionStorage.clear()"); g.reload(); g.wait_for_selector('.au-card')
    g.goto(B+'/#/signup'); g.wait_for_selector('#sf'); g.fill('[name=email]',em); g.fill('[name=password]','password123'); g.fill('[name=confirm]','password123'); g.click('#su-next'); g.click('#su-next'); g.click('#su-submit'); g.wait_for_selector('#serr.on'); res['duplicate_email_error']='already exists' in g.inner_text('#serr') and g.is_visible('#serr a')
    blue=g.evaluate("()=>[...document.querySelectorAll('.au *')].filter(e=>{const s=getComputedStyle(e);return[s.color,s.backgroundColor,s.borderTopColor].some(c=>{const m=c.match(/\\d+/g);return m&&m[3]!=='0'&&+m[2]>+m[0]+30&&+m[2]>+m[1]+30})}).length"); res['no_blue']=blue==0
    m=br.new_page(viewport=dict(width=375,height=740)); m.goto(B+'/#/login'); m.wait_for_selector('.au-card'); res['mobile_no_overflow']=not m.evaluate('document.documentElement.scrollWidth>innerWidth') and m.is_visible('#lbtn') and m.is_visible('.au-feats')
    m.goto(B+'/#/signup'); m.wait_for_selector('#sf'); res['mobile_signup_visible']=m.is_visible('#su-next') and not m.evaluate('document.documentElement.scrollWidth>innerWidth')
    br.close()
res['no_page_errors']=not errs
print(sum(res.values()),'/',len(res),'failed:',[k for k,v in res.items() if not v],errs[:2]); sys.exit(not all(res.values()))
