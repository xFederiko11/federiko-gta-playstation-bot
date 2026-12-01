"""Read-only rolling editorial plan. No Buffer/X mutation or inferred appointments."""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from pathlib import Path
import argparse,json
from urllib.request import urlopen
ROME=ZoneInfo('Europe/Rome')
SLOTS=(('10:00','Sito'),('12:00','X'),('15:00','Community'),('18:00','Sito'),('19:00','Community'),('20:00','X'))
def calendar(now,queue=(),history=(),*,source_ok=True):
 if now.tzinfo is None:raise ValueError('aware clock required')
 published={r['id'] for r in history};pending=[r for r in queue if r.get('id') not in published]
 lines=['## Calendario mobile: obiettivi e blocchi','', 'Orari Europe/Rome. Nessuna prenotazione Buffer confermata da questo report. Un candidato di coda non equivale a gate superati; una ricevuta Sent non prova visibilità X.', '', '| Data | Orario previsto di pubblicazione (Europe/Rome) | Titolo | Piattaforma | Stato |','| --- | --- | --- | --- | --- |']
 for n in range(7):
  day=now.astimezone(ROME).date()+timedelta(days=n)
  for hour,platform in SLOTS:
   title='Slot libero: nessun candidato assegnato';status='Bozza'
   if platform=='Community':title='Ricerca e bozze manuali: solo permalink e contesto verificati'
   elif platform=='X':title='Collegamento articolo: attende URL online, media e ricevuta Buffer'
   if not source_ok and platform=='Sito':title='Coda sito non disponibile: copertura non verificata'
   lines.append(f'| {day.isoformat()} | {hour} — obiettivo, non programmato | {title} | {platform} | {status} |')
 lines+=['',f'Candidati non ancora pubblicati nel registro sito: {len(pending) if source_ok else "non disponibile"}. Nessun candidato marcato Pronto senza riesame dei gate.']
 for r in pending:
  title=str(r.get('title','')).replace('|','/').replace('\n',' ')
  lines.append('- In revisione: '+title)
 lines+=['','Blocchi: GitHub non garantisce puntualità del deploy; Buffer 12:00/20:00 richiede integrazione customScheduled con ricevute e controllo globale dei timestamp futuri. Non viene creato alcun post da questo report. Due evergreen nello stesso giorno a 8 ore di distanza restano vietati dal limite20h.','Community: la ricerca automatica esistente produce lead; solo conversazioni con contesto e permalink validati entrano nelle bozze manuali. Un risultato vuoto non viene riempito.','Generazione da video: il motore esistente è ancora una anteprima non schedulata; non costituisce produzione autonoma di due articoli al giorno.']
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
 with Path(a.append).open('a') as f:f.write('\n'+calendar(datetime.now(ROME),q,h,source_ok=ok))
if __name__=='__main__':main()
