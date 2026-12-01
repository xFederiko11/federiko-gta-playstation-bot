import unittest
from dossier_batch_v1 import annotate
class Batch(unittest.TestCase):
 def test_entire_batch_keeps_missing_evidence_and_no_publication(self):
  rows=[{'id':str(i),'owner':'WORK 02'} for i in range(165)]
  result=annotate(rows);self.assertEqual(len(result),165)
  self.assertTrue(all(not r['dossier']['auto_publish'] and not r['dossier']['gameplay_publishable'] for r in result))
  self.assertTrue(all(r['dossier']['missing'] for r in result))
