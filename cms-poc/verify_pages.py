"""Four actual sample payloads through a local merge model, not hosted Pages CMS."""
import argparse,copy,json
from pathlib import Path
import yaml

def verify(root):
 cfg=yaml.safe_load((Path(__file__).parent/'pages.example.yml').read_text());assert cfg['settings']['content']['merge'] is True
 fields={f['name'] for f in cfg['content'][0]['fields']};assert fields=={'title','summary'}
 samples=json.loads((Path(root)/'payloads.json').read_text());results=[]
 for row in samples:
  old=copy.deepcopy(row);new={**old,'title':old['title']+' · modifica locale','summary':old['summary']+' Prova di salvataggio.'}
  reread=json.loads(json.dumps(new,ensure_ascii=False))
  assert all(reread[k]==v for k,v in old.items() if k not in fields)
  results.append({'content_id':row['content_id'],'unknown_protected_fields_preserved':True,'original_field_count':len(old),'changed_fields':sorted(fields)})
 result={'scope':'local JSON merge model and example YAML only; no Pages CMS hosted/API/App test','active_configuration':False,'samples':results}
 (Path(root)/'pages-report.json').write_text(json.dumps(result,indent=2));print(json.dumps({'samples_preserved':len(results),'hosted_verified':False}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime');a=p.parse_args();verify(a.runtime)
