"""Browser smoke test (optional): pip install playwright && playwright install chromium; server running. python tests/ui.py"""
import re,secrets,sys
from playwright.sync_api import sync_playwright
B='http://127.0.0.1:8000'
def signup(g,diet='veg',city='Mumbai'):
    import secrets
    g.goto(B+'/#/signup'); g.fill('[name=email]',secrets.token_hex(4)+'@x.in'); g.fill('[name=password]','password123'); g.fill('[name=confirm]','password123'); g.click('#su-next')
    g.click(f'label.chip:has(input[value={diet}])'); g.click('#su-next'); g.select_option('[name=city]',city); g.click('#su-submit'); g.wait_for_selector('text=Tell Genie')
bad=[]; errs=[]
with sync_playwright() as p:
    br=p.chromium.launch()
    for w,h in((1280,700),(375,700)):
        g=br.new_page(viewport=dict(width=w,height=h)); g.on('pageerror',lambda e:errs.append(str(e))); g.on('console',lambda m:m.type=='error' and errs.append(m.text))
        signup(g); g.wait_for_selector('text=Tell Genie')
        for r in ['','genie','explore','restaurants','favourites','cart','orders','bills','notifications','support','settings','profile','diet','addresses','memory']:
            g.goto(f'{B}/#/{r}'); g.wait_for_timeout(500)
            if g.locator('.err').count(): bad.append((w,r,g.inner_text('.err')[:60]))
        g.goto(B+'/#/explore'); g.wait_for_selector('[data-add]'); g.click('[data-add] >> nth=0'); g.goto(B+'/#/checkout'); g.wait_for_selector('#pl'); g.click('#pl'); g.wait_for_selector('.step.on')
        g.goto(B+'/#/group'); g.click('button:has-text("Create group")'); g.wait_for_selector('#sf'); g.wait_for_selector('[data-ga]'); g.click('[data-ga] >> nth=0'); g.wait_for_selector('[data-gs]'); g.click('#pv'); g.wait_for_selector('#pl')
        g.goto(B+'/#/genie'); g.fill('#m','spicy dinner'); g.click('button:has-text("Send")'); g.wait_for_selector('[data-yn=yes], .msg:nth-child(3)')
        g.goto(B+'/#/'); g.wait_for_selector('text=Recent orders'); g.mouse.wheel(0,2500); g.wait_for_timeout(500); off='off' in (g.get_attribute('header','class') or ''); g.mouse.wheel(0,-300); g.wait_for_timeout(500)
        shown='off' not in (g.get_attribute('header','class') or '')
        blue=g.evaluate("()=>[...document.querySelectorAll('*')].filter(e=>{const s=getComputedStyle(e);return[s.color,s.backgroundColor,s.borderTopColor].some(c=>{const m=c.match(/\\d+/g);return m&&m[3]!=='0'&&+m[2]>+m[0]+30&&+m[2]>+m[1]+30})}).length")
        print(w,'header hides',off,'returns',shown,'blue elements',blue,'overflowX',g.evaluate('document.documentElement.scrollWidth>innerWidth'))
    br.close()
print('page errors',errs[:3],'route errors',bad); sys.exit(bool(errs or bad))
