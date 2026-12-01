import json,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from editorial_recovery_v1 import inventory,markdown
class Recovery(unittest.TestCase):
 def test_no_retry_dedup_and_no_cutoff(self):
  with TemporaryDirectory() as d:
   p=Path(d)/'editorial-autopilot-v137.json';p.write_text(json.dumps({'entries':{'x':{'status':'rejected','title':'Rifiutato','url':'https://example.com/a'},'y':{'status':'uncertain','title':'Incerto'}}}))
   issues=[{'title':'[REDDIT-LEAD] Lead '+str(i),'state':'open','html_url':'https://github.com/o/r/issues/'+str(i),'body':'https://www.reddit.com/r/GTA6/comments/id'+str(i)+'/title/'} for i in range(120)]
   issues.append(issues[0]);r=inventory({'candidates':[]},issues,Path(d))
   self.assertEqual(len(r['items']),122);self.assertEqual(json.loads(p.read_text())['entries']['x']['status'],'rejected')
   self.assertNotIn('| Pronto',markdown(r));self.assertTrue(r['no_automatic_retry'])
