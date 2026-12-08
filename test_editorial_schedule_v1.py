from datetime import datetime
import unittest
from editorial_schedule_v1 import calendar,ROME
class Calendar(unittest.TestCase):
 def test_no_invented_schedule_and_seven_days(self):
  text=calendar(datetime(2026,12,1,9,tzinfo=ROME),[{'id':'one','title':'Candidato'}],[])
  self.assertEqual(text.count('obiettivo, non programmato'),56)
  self.assertIn('In revisione: Candidato',text);self.assertNotIn('| Programmato |',text)
  self.assertIn('2026-12-07',text);self.assertIn('limite20h',text)
 def test_proposal_is_not_a_buffer_reservation(self):
  import json
  from pathlib import Path
  rows=json.loads(Path('data/editorial-slot-proposals-v1.json').read_text())['items']
  text=calendar(datetime(2026,12,3,9,tzinfo=ROME),proposals=rows)
  self.assertEqual(text.count('| Proposto |'),2)
  self.assertNotIn('| Programmato |',text)
 def test_missing_source_not_empty_queue_claim(self):
  text=calendar(datetime(2026,12,1,9,tzinfo=ROME),source_ok=False)
  self.assertIn('copertura non verificata',text);self.assertIn('non disponibile',text)

class BufferCalendarReceipts(unittest.TestCase):
 def test_specific_recent_receipt_is_required(self):
  from datetime import datetime
  from editorial_schedule_v1 import calendar,ROME
  now=datetime(2026,12,2,11,tzinfo=ROME)
  entry={'title':'Licenze PS5','due_at':'2026-12-02T12:00:00+01:00','queue_confirmed_utc':'2026-12-02T09:30:00+00:00','status':'scheduled','buffer_status':'scheduled','buffer_id':'buffer-verified'}
  self.assertIn('| Programmato |',calendar(now,buffer_entries=[entry]))
  entry['queue_confirmed_utc']='2026-12-01T10:00:00+00:00'
  self.assertNotIn('| Programmato |',calendar(now,buffer_entries=[entry]))
  entry['status']='sent'
  self.assertNotIn('| Inviato |',calendar(now,buffer_entries=[entry]))
  entry['receipt']={'outcome':'sent_receipt'}
  del entry['queue_confirmed_utc']
  self.assertIn('| Inviato |',calendar(now,buffer_entries=[entry]))
  self.assertNotIn('| Verificato online |',calendar(now,buffer_entries=[entry]))

class EditorialHandoffReport(unittest.TestCase):
 def setUp(self):
  from editorial_buffer_slots_v1 import BASE,digest
  self.now=datetime(2026,12,8,9,tzinfo=ROME)
  self.row={'id':'guida','title':'Guida','published':'2026-12-03','cover':{'sha256':'cover'}}
  self.review={'id':'guida','article_sha256':digest({k:v for k,v in self.row.items() if k!='published'}),
               'cover_sha256':'cover','channels':['site','x'],'reviewed_on':'2026-12-01','valid_through':'2026-12-15'}
  self.event={'id':'guida','revision':digest(self.row),'cover_sha256':'cover',
              'url':BASE+'articoli/guida/','state':'PUBLISHED_SITE'}
  self.ledger={'entries':{},'buffer_resume_utc':'2026-12-17T20:44:21+00:00',
               'pending':{'guida':{'reason':'evergreen_unresolved_delivery'}}}

 def render(self,*,proof=True):
  from editorial_schedule_v1 import handoff_report
  return handoff_report(self.now,[self.row],site_proof={'events':{'one':self.event}} if proof else None,
                        reviews=[self.review],ledger=self.ledger)

 def test_exact_site_evidence_and_hold_are_independent(self):
  out=self.render()
  self.assertIn('17/12/2026 21:44 CET',out)
  self.assertIn('Revisione verificata',out)
  self.assertIn('Scade prima della riapertura di Buffer',out)
  self.review['valid_through']='2026-12-17'
  self.assertIn('gate live non rieseguiti',self.render())
  self.assertIn('Ultimo controllo: consegna evergreen precedente non risolta',out)
  self.assertIn('non copre gli invii manuali',out)

 def test_old_event_same_cover_is_not_current_proof(self):
  self.event['revision']='old'
  self.assertIn('Revisione online non provata',self.render())

 def test_missing_site_proof_is_not_an_empty_queue(self):
  self.assertIn('stato articoli → X non verificabile',self.render(proof=False))

 def test_stale_review_and_receipt_status(self):
  self.review['valid_through']='2026-12-07'
  self.ledger['entries']['guida']={'status':'scheduled','buffer_id':'id','queue_confirmed_utc':'2026-12-03T08:30:00Z'}
  out=self.render()
  self.assertIn('Revisione scaduta',out)
  self.assertIn('Storico Buffer: programmato, esito non verificato (revisione non associata)',out)
  self.ledger['entries']['guida'].update(status='sent',receipt=None)
  self.assertNotIn('Ricevuta di invio',self.render())
