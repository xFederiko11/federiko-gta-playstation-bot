"""Local merge model only; does not execute or attest hosted Pages CMS."""
import copy,json,unittest
from pathlib import Path
import yaml
class PagesRoundtrip(unittest.TestCase):
 def test_config_inactive_and_unknown_fields_preserved(self):
  here=Path(__file__).parent
  config=yaml.safe_load((here/'pages.example.yml').read_text())
  self.assertTrue(config['settings']['content']['merge'])
  editable={f['name'] for f in config['content'][0]['fields']}
  self.assertEqual(editable,{'title','summary'})
  original={'title':'Old','summary':'Text','id':'stable','rights':{'site':False,'x':False},'source':{'date':'2026-11-30'},'blocks':[{'nested':'✓'}],'unknown_future':{'anything':[1,2]}}
  update={'title':'New','summary':'Changed'};result={**copy.deepcopy(original),**update}
  restored=json.loads(json.dumps(result,ensure_ascii=False))
  self.assertEqual({k:v for k,v in restored.items() if k not in editable},{k:v for k,v in original.items() if k not in editable})
  self.assertFalse((here.parent/'.pages.yml').exists())
if __name__=='__main__':unittest.main()
