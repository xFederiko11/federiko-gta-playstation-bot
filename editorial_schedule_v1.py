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
    stamp=proposal.get(platform) if platform=='Sito' else None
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
      confirmed=datetime.fromisoformat(r['queue_confirmed_utc'])
      if due.tzinfo is None or confirmed.tzinfo is None:continue
      due=due.astimezone(ROME)
     except (KeyError,ValueError,TypeError):continue
     if due.date()!=day or due.strftime('%H:%M')!=hour:continue
     title=str(r['title']).replace('|','/').replace('\n',' ')
     if (r.get('status')=='scheduled' and r.get('buffer_status')=='scheduled' and r.get('buffer_id')
         and due>now and timedelta(0)<=now-confirmed<=timedelta(hours=2)):
      status='Programmato';display=hour+' — ricevuta Buffer '+r['buffer_id']
     elif r.get('status')=='sent':status='Inviato';display=hour+' — ricevuta Buffer, visibilità X non verificata'
     else:status='In revisione';display=hour+' — coda non verificata'
   if not source_ok and platform=='Sito':title='Coda sito non disponibile: copertura non verificata'
   lines.append(f'| {day.isoformat()} | {display} | {title} | {platform} | {status} |')
 lines+=['',f'Candidati non ancora pubblicati nel registro sito: {len(pending) if source_ok else "non disponibile"}. Nessun candidato marcato Pronto senza riesame dei gate.']
 for proposal in proposals:
  if proposal.get('trigger')=='verified_site_revision':
   lines.append('- '+proposal['title']+' · X segue la revisione pubblica verificata e la review media. Orario assegnato dal consumer sulla coda reale.')
 for r in pending:
  title=str(r.get('title','')).replace('|','/').replace('\n',' ')
  lines.append('- In revisione: '+title)
 lines+=['','Blocchi: GitHub non garantisce puntualità del deploy; Buffer 12:00/20:00 usa il percorso customScheduled solo per articoli e media revisionati già online; senza ricevuta specifica lo slot resta obiettivo. Non viene creato alcun post da questo report. Due evergreen nello stesso giorno a 8 ore di distanza restano vietati dal limite20h.','Community: la ricerca automatica esistente produce lead; solo conversazioni con contesto e permalink validati entrano nelle bozze manuali. Un risultato vuoto non viene riempito.','Generazione da video: il motore esistente è ancora una anteprima non schedulata; non costituisce produzione autonoma di due articoli al giorno.']
 return '\n'.join(lines)+'\n'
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
  ledger=json.loads(Path('.state/editorial-buffer-slots-v1.json').read_text());entries=list(ledger['entries'].values())
 except (OSError,ValueError,KeyError,TypeError):entries=[]
 proposals=json.loads(Path('data/editorial-slot-proposals-v1.json').read_text())['items']
 with Path(a.append).open('a') as f:f.write('\n'+calendar(datetime.now(ROME),q,h,source_ok=ok,buffer_entries=entries,proposals=proposals))
if __name__=='__main__':main()
