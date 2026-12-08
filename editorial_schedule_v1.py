"""Read-only rolling editorial plan. No Buffer/X mutation or inferred appointments."""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import argparse,json
from urllib.request import urlopen
ROME=ZoneInfo('Europe/Rome')
SLOTS=(('10:00','Sito'),('12:00','X'),('14:00','Sito'),('16:00','X'),('15:00','Community'),('18:00','Sito'),('19:00','Community'),('20:00','X'))
def calendar(now,queue=(),history=(),*,source_ok=True,buffer_entries=(),proposals=()):
 if now.tzinfo is None:raise ValueError('aware clock required')
 published={r['id'] for r in history};pending=[r for r in queue if r.get('id') not in published]
 lines=['## Calendario mobile: obiettivi e blocchi','', 'Orari Europe/Rome. Solo le ricevute Buffer specifiche e recenti confermano una prenotazione. Un candidato di coda non equivale a gate superati; una ricevuta Sent non prova visibilità X.', '', '| Data | Orario previsto di pubblicazione (Europe/Rome) | Titolo | Piattaforma | Stato |','| --- | --- | --- | --- | --- |']
 for n in range(7):
  day=now.astimezone(ROME).date()+timedelta(days=n)
  for hour,platform in SLOTS:
   title='Slot libero: nessun candidato assegnato';status='Bozza'
   if platform=='Community':title='Ricerca e bozze manuali: solo permalink e contesto verificati'
   elif platform=='X':title='Collegamento articolo: attende URL online, media e ricevuta Buffer'
   display=hour+' — obiettivo, non programmato'
   for proposal in proposals:
    stamp=proposal.get(platform)
    if stamp and datetime.fromisoformat(stamp).astimezone(ROME)==datetime.combine(day,datetime.strptime(hour,'%H:%M').time(),ROME):
     title=proposal['title']+' · '+', '.join(proposal['tags']);status='Proposto';display=hour+' — sperimentale, non ancora ottimizzato'
   if platform=='Sito':
    for r in pending:
     try:
      target=datetime.fromisoformat(r.get('publish_after',''))
      if target.tzinfo is None:continue
      target=target.astimezone(ROME)
     except (ValueError,TypeError):continue
     if target.date()==day and target.strftime('%H:%M')==hour:
      title=str(r['title']).replace('|','/').replace('\n',' ');status='In revisione'
   if platform=='X':
    for r in buffer_entries:
     try:
      due=datetime.fromisoformat(r['due_at'])
      if due.utcoffset() is None:continue
      due=due.astimezone(ROME)
     except (KeyError,ValueError,TypeError):continue
     if due.date()!=day or due.strftime('%H:%M')!=hour:continue
     title=str(r['title']).replace('|','/').replace('\n',' ')
     try:
      confirmed=datetime.fromisoformat(r['queue_confirmed_utc'])
      recent=confirmed.utcoffset() is not None and timedelta(0)<=now-confirmed<=timedelta(hours=2)
     except (KeyError,ValueError,TypeError):recent=False
     if (r.get('status')=='scheduled' and r.get('buffer_status')=='scheduled' and r.get('buffer_id')
         and due>now and recent):
      status='Programmato';display=hour+' — ricevuta Buffer '+r['buffer_id']
     elif r.get('status')=='sent' and (r.get('receipt') or {}).get('outcome')=='sent_receipt':status='Inviato';display=hour+' — ricevuta Buffer, visibilità X non verificata'
     else:status='In revisione';display=hour+' — coda non verificata'
   if not source_ok and platform=='Sito':title='Coda sito non disponibile: copertura non verificata'
   lines.append(f'| {day.isoformat()} | {display} | {title} | {platform} | {status} |')
 lines+=['',f'Candidati non ancora pubblicati nel registro sito: {len(pending) if source_ok else "non disponibile"}. Nessun candidato marcato Pronto senza riesame dei gate.']
 for r in pending:
  title=str(r.get('title','')).replace('|','/').replace('\n',' ')
  lines.append('- In revisione: '+title)
 lines+=['','Blocchi: GitHub non garantisce puntualità del deploy; Buffer 12:00/20:00 usa il percorso customScheduled solo per articoli e media revisionati già online; senza ricevuta specifica lo slot resta obiettivo. Non viene creato alcun post da questo report. Due evergreen nello stesso giorno a 8 ore di distanza restano vietati dal limite20h.','Community: la ricerca automatica esistente produce lead; solo conversazioni con contesto e permalink validati entrano nelle bozze manuali. Un risultato vuoto non viene riempito.','Generazione da video: il motore esistente è ancora una anteprima non schedulata; non costituisce produzione autonoma di due articoli al giorno.']
 return '\n'.join(lines)+'\n'
def handoff_report(now, history, *, site_proof, reviews, ledger):
 """Explain observed handoff stages; never create drafts, claims or receipts."""
 from editorial_buffer_slots_v1 import BASE, digest
 from publishing_status_v1 import phase

 lines=['## Da articolo a X: prove e blocchi', '']
 resume_day=None
 try:
  hold=(ledger or {}).get('buffer_resume_utc')
  resume=datetime.fromisoformat(hold) if hold is not None else None
  if resume is not None and resume.utcoffset() is None:raise ValueError('naive hold')
  if resume is not None and resume>now:
   resume_day=resume.astimezone(ROME).date()
   lines += ['**Buffer in pausa fino al '+resume.astimezone(ROME).strftime('%d/%m/%Y %H:%M %Z')+'.** Nessuna verifica Buffer effettuata da questo report.', '']
 except (TypeError,ValueError):
  lines += ['**Pausa Buffer non verificabile.**', '']
 if ledger is None:
  return '\n'.join(lines+['Registro consegne non disponibile: stato Buffer e X non verificabile.',''])
 if any(x is None for x in (history,site_proof,reviews)):
  return '\n'.join(lines+['Registri incompleti: stato articoli → X non verificabile.',''])
 lines += ['Le prove del sito si riferiscono alla revisione esatta. Il registro X non copre gli invii manuali né rappresenta la coda live.', '',
           '| Articolo | Prova sito | Revisione X | Ultima evidenza consegna |',
           '| --- | --- | --- | --- |']
 events=site_proof['events']
 baseline=set(site_proof.get('baseline_release_ids',[]))
 by_id={r['id']:r for r in reviews}
 for row in history:
  ident=row['id'];url=BASE+'articoli/'+ident+'/';cover=row['cover']['sha256']
  fingerprint=digest(row)
  exact=any(e.get('state')=='PUBLISHED_SITE' and e.get('id')==ident and e.get('url')==url
            and e.get('cover_sha256')==cover and e.get('revision')==fingerprint for e in events.values())
  site='Revisione verificata' if exact else ('Storico senza evento esatto' if ident in baseline else 'Revisione online non provata')
  review=by_id.get(ident)
  if not review: editorial='Nessuna revisione X registrata'
  elif review.get('cover_sha256')!=cover or review.get('article_sha256')!=digest({k:v for k,v in row.items() if k not in {'published','release_slot'}}) or review.get('channels')!=['site','x']:
   editorial='Revisione o copertina cambiata'
  else:
   try:
    day=now.astimezone(ROME).date()
    start=datetime.fromisoformat(review['reviewed_on']).date()
    end=datetime.fromisoformat(review['valid_through']).date()
    if day>end:editorial='Revisione scaduta'
    elif day<start:editorial='Revisione non ancora valida'
    elif resume_day is not None and end<resume_day:editorial='Scade prima della riapertura di Buffer'
    else:editorial='Revisione corrispondente; gate live non rieseguiti'
   except (ValueError,TypeError,KeyError):editorial='Finestra revisione non verificabile'
  entry=ledger['entries'].get(ident)
  old=ledger.get('pending',{}).get(ident,{}).get('reason')
  if entry is not None:
   state=phase({**entry,'receipt':entry.get('receipt') or {}})
   if state=='PUBLISHED_X':delivery='Visibilità X verificata in precedenza'
   elif state=='SENT_X_UNVERIFIED' and (entry.get('receipt') or {}).get('outcome')=='sent_receipt':delivery='Ricevuta di invio; visibilità X non verificata'
   elif state=='QUEUED_X':delivery='Storico Buffer: programmato, esito non verificato'
   elif entry.get('status')=='rejected':delivery='Tentativo rifiutato; nessun reinvio'
   else:delivery='Tentativo registrato; esito non verificato'
   if entry.get('publication_revision')!=fingerprint:delivery+=' (revisione non associata)'
  elif old=='evergreen_unresolved_delivery':
   delivery='Ultimo controllo: consegna evergreen precedente non risolta'
  elif old:delivery='Ultimo controllo: blocco registrato, da ricontrollare'
  else:delivery='Nessuna ricevuta nel registro'
  title=' '.join(row['title'].split()).replace('|','/').replace('<','&lt;').replace('[','(').replace(']',')')
  lines.append(f'| [{title}]({url}) | {site} | {editorial} | {delivery} |')
 return '\n'.join(lines+[''])

def main():
 p=argparse.ArgumentParser();p.add_argument('--append',required=True);a=p.parse_args()
 try:
  base='https://raw.githubusercontent.com/xFederiko11/gta-6/main/data/'
  def read(name):
   with urlopen(base+name,timeout=12) as r:
    data=r.read(300001)
    if len(data)>300000:raise ValueError('oversized queue')
    value=json.loads(data)
    if not isinstance(value,list):raise ValueError('invalid queue')
    return value
  q=read('daily_editorial_queue.json');h=read('daily_editorial_releases.json');ok=True
 except (OSError,ValueError):q=[];h=[];ok=False
 try:
  ledger=json.loads(Path('.state/editorial-buffer-slots-v1.json').read_text())
  if ledger.get('schema')!='editorial-buffer-slots-v1' or not isinstance(ledger.get('entries'),dict):raise ValueError('invalid ledger')
  entries=list(ledger['entries'].values())
 except (OSError,ValueError,AttributeError,TypeError):ledger=None;entries=[]
 try:
  with urlopen(base+'publication-events-v1.json',timeout=12) as r:
   raw=r.read(500001)
  if len(raw)>500000:raise ValueError('oversized proof')
  proof=json.loads(raw)
  if proof.get('schema')!='botx-publication-events-v1' or not isinstance(proof.get('events'),dict):raise ValueError('invalid proof')
 except (OSError,ValueError,AttributeError,TypeError):proof=None
 try:
  review_doc=json.loads(Path('daily-article-social-review-v1.json').read_text())
  if review_doc.get('schema')!='daily-article-social-review-v1' or not isinstance(review_doc.get('items'),list):raise ValueError('invalid reviews')
  reviews=review_doc['items']
 except (OSError,ValueError,AttributeError,TypeError):reviews=None
 proposals=json.loads(Path('data/editorial-slot-proposals-v1.json').read_text())['items']
 now=datetime.now(ROME)
 try:
  audit=handoff_report(now,h if ok else None,site_proof=proof,reviews=reviews,ledger=ledger)
 except (AttributeError,KeyError,TypeError,ValueError):
  audit='## Da articolo a X: prove e blocchi\n\nRegistri non validi: stato articoli → X non verificabile.\n'
 with Path(a.append).open('a',encoding='utf-8') as f:
  f.write('\n'+calendar(now,q,h,source_ok=ok,buffer_entries=entries,proposals=proposals)+'\n'+audit)
if __name__=='__main__':main()
