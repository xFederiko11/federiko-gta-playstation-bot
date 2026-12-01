from datetime import datetime
import unittest
from editorial_schedule_v1 import calendar,ROME
class Calendar(unittest.TestCase):
 def test_no_invented_schedule_and_seven_days(self):
  text=calendar(datetime(2026,12,1,9,tzinfo=ROME),[{'id':'one','title':'Candidato'}],[])
  self.assertEqual(text.count('obiettivo, non programmato'),42)
  self.assertIn('In revisione: Candidato',text);self.assertNotIn('| Programmato |',text)
  self.assertIn('2026-12-07',text);self.assertIn('limite20h',text)
 def test_missing_source_not_empty_queue_claim(self):
  text=calendar(datetime(2026,12,1,9,tzinfo=ROME),source_ok=False)
  self.assertIn('copertura non verificata',text);self.assertIn('non disponibile',text)
