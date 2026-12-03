import unittest
from dossier_batch_v1 import annotate
class Batch(unittest.TestCase):
 def test_partial_agreement_produces_draft_only_for_matching_totals(self):
  import json
  from dossier_batch_v1 import REVIEWS
  reviews=json.loads(REVIEWS.read_text())['reviews']
  rows=annotate([{'id':r['lead_id'],'owner':'WORK 02'} for r in reviews])
  drafts=[r['dossier']['draft_section'] for r in rows if 'draft_section' in r['dossier']]
  self.assertEqual(len(drafts),4)
  self.assertEqual({d['target_page'] for d in drafts},{'collezionabili/percorsi/'})
  self.assertNotIn('Los Santos Pounders',{d['heading'] for d in drafts})
  self.assertTrue(all(not r['dossier']['auto_publish'] for r in rows))
 def test_entire_batch_keeps_missing_evidence_and_no_publication(self):
  rows=[{'id':str(i),'owner':'WORK 02'} for i in range(165)]
  result=annotate(rows);self.assertEqual(len(result),165)
  self.assertTrue(all(not r['dossier']['auto_publish'] and not r['dossier']['gameplay_publishable'] for r in result))
  self.assertTrue(all(r['dossier']['missing'] for r in result))
 def test_more_than_thirty_method_dossiers_all_reach_unchanged_gate(self):
  import json
  from pathlib import Path
  from tempfile import TemporaryDirectory
  from unittest.mock import patch
  import dossier_batch_v1 as module
  claims=[{'id':'method-'+str(i),'target_page':'trucchi/','statement':'Un metodo da verificare con fonti specifiche e prove reali.','evidence':[]} for i in range(35)]
  with TemporaryDirectory() as d:
   p=Path(d)/'claims.json';p.write_text(json.dumps({'claims':claims}))
   with patch.object(module,'CLAIMS',p):
    result=annotate([{'id':c['id'],'owner':'WORK 02'} for c in claims])
    self.assertTrue(all('method_review' in r['dossier'] for r in result))
    self.assertTrue(all(not r['dossier']['method_review']['editorially_reviewable'] for r in result))
    claims.append(claims[0]);p.write_text(json.dumps({'claims':claims}))
    with self.assertRaises(ValueError):annotate([])
