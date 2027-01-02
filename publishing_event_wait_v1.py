"""Wait for a site-generated verified event OUTSIDE the global publishing lock."""
import json,os,time
from pathlib import Path
from editorial_buffer_slots_v1 import fetch,approved_update,ROME
from datetime import datetime
EVENTS='https://raw.githubusercontent.com/xFederiko11/gta-6/main/data/publication-events-v1.json'
def ready(events,reviews,deploy_ok=lambda event: True):
 return any(r['id']==e['id'] and r['cover_sha256']==e['cover_sha256'] for r in reviews for e in events.values() if e.get('state')=='PUBLISHED_SITE' and deploy_ok(e))
def main():
 reviews=json.loads(Path('daily-article-social-review-v1.json').read_text())['items']
 state=Path('.state/editorial-buffer-slots-v1.json')
 used=json.loads(state.read_text()).get('entries',{}) if state.exists() else {}
 reviews=[r for r in reviews if r['id'] not in used]
 found=False
 if reviews:
  for attempt in range(10):
   from site_deploy_evidence_v1 import successful_deploy
   cache={}
   try:found=ready(json.loads(fetch(EVENTS,500000))['events'],reviews,lambda e: successful_deploy(e,fetch,cache))
   except (OSError,ValueError,KeyError):found=False
   try:
    if not found:found=any(approved_update(r,datetime.now(ROME)) is not None for r in reviews if r.get('publication_type')=='substantial_update')
   except (OSError,ValueError,KeyError):found=False
   if found:break
   if attempt<9:time.sleep(60)
 with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('ready='+str(found).lower()+'\n')
 print('PUBLICATION_EVENT_READY',found,'No Buffer access in waiting phase')
if __name__=='__main__':main()
