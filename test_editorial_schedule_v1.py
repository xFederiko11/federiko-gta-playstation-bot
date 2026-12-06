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
  self.assertEqual(text.count('| Proposto |'),0)
  self.assertIn('X segue la revisione pubblica verificata',text)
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
  entry['status']='sent';self.assertIn('| Inviato |',calendar(now,buffer_entries=[entry]))
  self.assertNotIn('| Verificato online |',calendar(now,buffer_entries=[entry]))
