"""Authenticated Chromium viewport checks; explicitly not a physical iPhone test."""
import argparse,json
from pathlib import Path
from urllib.parse import urlsplit
import requests
from playwright.sync_api import sync_playwright
from runtime import write_private

def verify(root):
 root=Path(root);cfg=json.loads((root/'runtime.json').read_text());secret=json.loads((root/'setup.json').read_text());base='http://127.0.0.1:'+str(cfg['port'])
 s=requests.Session();s.trust_env=False;s.get(base+'/wp-login.php',timeout=15)
 r=s.post(base+'/wp-login.php',data={'log':'owner','pwd':secret['owner_password'],'wp-submit':'Log In','redirect_to':base+'/','testcookie':'1'},timeout=15,allow_redirects=False)
 assert r.status_code==302
 pages=['/']+[x['legacy_path'] for x in json.loads((root/'payloads.json').read_text())];results=[]
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);version=browser.version
  context=browser.new_context()
  context.add_cookies([{'name':c.name,'value':c.value,'url':base,'httpOnly':True} for c in s.cookies if 'wordpress_logged_in' in c.name])
  context.route('**/*',lambda route:route.continue_() if urlsplit(route.request.url).hostname=='127.0.0.1' and urlsplit(route.request.url).port==cfg['port'] else route.abort())
  page=context.new_page()
  for width in [360,390,430]:
   page.set_viewport_size({'width':width,'height':844})
   for path in pages:
    response=page.goto(base+path,wait_until='domcontentloaded');assert response.status==200
    assert page.locator('main').count()==1
    for zoom in [1,2]:
     page.evaluate('(z)=>document.body.style.zoom=String(z)',zoom)
     measure=page.evaluate('''() => ({overflow:document.documentElement.scrollWidth>window.innerWidth,bodyFont:getComputedStyle(document.body).fontSize,lineHeight:getComputedStyle(document.body).lineHeight,controls:[...document.querySelectorAll('button,input,a.nav')].map(e=>({height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width})),canonical:document.querySelector('link[rel=canonical]').href,robots:document.querySelector('meta[name=robots]').content,searchBottom:document.querySelector('form')?.getBoundingClientRect().bottom??null,firstAnswer:document.querySelector('article p')?.getBoundingClientRect().top??null,externalMedia:document.querySelectorAll('iframe,img,video,audio').length})''')
     assert not measure['overflow'],(width,path,zoom,measure)
     assert measure['bodyFont']=='18px' and measure['externalMedia']==0
     assert all(x['height']>=44 and x['width']>=44 for x in measure['controls'])
     assert measure['canonical']==base+path and 'noindex' in measure['robots']
     if path=='/' and zoom==1:assert measure['searchBottom']<844
     results.append({'width':width,'path':path,'css_zoom':zoom,**measure})
    page.evaluate('document.body.style.zoom="1"')
    if width==390:page.screenshot(path=str(root/('mobile-'+('home' if path=='/' else path.strip('/').replace('/','-'))+'.png')),full_page=False)
  # Authenticated preview is the same genuine draft, not a published copy.
  sample=json.loads((root/'registrare-auto-personale.receipt.json').read_text())
  r=page.goto(base+'/?p='+str(sample['cms_id'])+'&preview=true',wait_until='domcontentloaded');assert r.status==200 and page.locator('article').count()==1
  page.goto(base+'/',wait_until='domcontentloaded');page.locator('input').focus();focus=page.locator('input').evaluate('(e)=>getComputedStyle(e).outlineStyle');assert focus!='none'
  browser.close()
 # WCAG ratio of the actual fixed palette (normal text and links on white).
 def luminance(rgb):
  c=[v/255 for v in rgb];c=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c];return sum(a*b for a,b in zip(c,[.2126,.7152,.0722]))
 ratios={'text':1.05/(luminance((23,28,38))+.05),'link':1.05/(luminance((6,69,173))+.05)};assert min(ratios.values())>=4.5
 report={'engine':'Chromium '+version,'physical_iphone_verified':False,'zoom_method':'CSS zoom 2, not browser/Safari zoom','authenticated_owner_login':True,'authenticated_preview':True,'focus_visible':True,'palette_contrast_ratios':ratios,'viewports':results,'screenshots':'private local runtime only; not editorial media'}
 write_private(root/'mobile-report.json',json.dumps(report,indent=2));print(json.dumps({'authenticated':True,'viewport_cases':len(results),'overflow_cases':0,'physical_iphone':False,'contrast':ratios}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime');a=p.parse_args();verify(a.runtime)
