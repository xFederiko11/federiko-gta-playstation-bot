"""CODEX02 proof-based state projection for CODEX01; never invent account totals."""
from datetime import datetime
import json
from pathlib import Path
from editorial_buffer_slots_v1 import aware,ROME,LEDGER,fetch,persist

def phase(entry):
 if entry.get('public_x_independently_checked') and entry.get('permalink') and entry.get('receipt',{}).get('outcome')=='sent_receipt':return 'PUBLISHED_X'
 if entry.get('status')=='sent':return 'SENT_X_UNVERIFIED'
 if entry.get('status')=='scheduled' and entry.get('buffer_id') and entry.get('queue_confirmed_utc'):return 'QUEUED_X'
 return 'BLOCKED'

def site_origin(events,ident,entry):
 """Use the producer's first public proof only for this exact immutable revision."""
 observed=entry.get('site_verified_utc')
 if not observed:return None,'unavailable'
 matches=[e for e in (events or {}).values() if e.get('state')=='PUBLISHED_SITE' and e.get('id')==ident
          and entry.get('publication_revision') and e.get('revision')==entry['publication_revision']
          and e.get('url')==entry.get('url') and e.get('cover_sha256')==entry.get('cover_sha256')]
 times=[aware(e['first_verified_at']) for e in matches if aware(e['first_verified_at'])<=aware(observed)]
 return (min(times),'exact_site_publication_event') if times else (aware(observed),'consumer_public_verification_only')

def report(events,state,now):
 today=now.astimezone(ROME).date();lags=[];online=0;observed_sent=0
 for ident,entry in state.get('entries',{}).items():
  if not entry.get('sent_at'):continue
  sent=aware(entry['sent_at'])
  if sent.astimezone(ROME).date()==today:
   observed_sent+=1;online+=phase(entry)=='PUBLISHED_X'
  origin,basis=site_origin(events,ident,entry)
  if origin:
   delay=(sent-origin).total_seconds()
   if delay>=0:lags.append(delay)
 published={event['id']:event for event in (events or {}).values()
            if event.get('state')=='PUBLISHED_SITE'}
 pending={key:dict(value) for key,value in state.get('pending',{}).items()}
 for key,value in pending.items():
  if key in published and value.get('reason')=='awaiting_site_publication':
   value.update(state='PUBLISHED_SITE',reason='awaiting_x_reconciliation',
                site_url=published[key]['url'],site_verified_at=published[key]['first_verified_at'])
 return {'schema':'botx-publishing-performance-v1','day_rome':today.isoformat(),
  'site_articles_verified_today':sum(aware(e['first_verified_at']).astimezone(ROME).date()==today for e in published.values()) if events is not None else None,
  'x_sent_receipts_today_observed':observed_sent,'x_publicly_verified_today_observed':online,
  'buffer_scheduled_records':sum(phase(e)=='QUEUED_X' for e in state.get('entries',{}).values()),
  'account_total_posts_today':None,'live_buffer_total':None,
  'site_to_x_seconds_mean':sum(lags)/len(lags) if lags else None,'site_to_x_seconds_max':max(lags) if lags else None,
  'latency_basis':'exact site revision public event -> Buffer sentAt when available; otherwise consumer public verification -> sentAt. Per-entry basis exposed; never queue insertion.',
  'followers':None,'impressions':None,'engagement':None,'clicks':None,'site_sessions':None,
  'entries':{key:{'state':phase(e),'due_at':e.get('due_at'),'buffer_id':e.get('buffer_id'),'sent_at':e.get('sent_at'),'permalink':e.get('permalink'),'delay_reason':e.get('delay_reason'),'failure':e.get('failure'),'site_time_basis':site_origin(events,key,e)[1]} for key,e in state.get('entries',{}).items()},
  'pending':pending,'coverage':'New owned-article consumer journal only. Null = unavailable. Counts are not account totals; scheduled records are not a live Buffer inventory.'}

def main():
 import subprocess
 state=json.loads(LEDGER.read_text()) if LEDGER.exists() else {'entries':{}}
 try:events=json.loads(fetch('https://raw.githubusercontent.com/xFederiko11/gta-6/main/data/publication-events-v1.json',500000))['events']
 except (OSError,ValueError,KeyError):events=None
 value=report(events,state,datetime.now(ROME));p=Path('data/publishing-performance-v1.json');raw=json.dumps(value,ensure_ascii=False,indent=2)+'\n'
 if p.exists() and p.read_text()==raw:return
 p.write_text(raw);subprocess.run(['git','add',str(p)],check=True)
 subprocess.run(['git','-c','user.name=github-actions[bot]','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com','commit','-m','Update proof-based publishing handoff for CODEX01'],check=True)
 subprocess.run(['git','push','origin','HEAD:main'],check=True)
if __name__=='__main__':main()
