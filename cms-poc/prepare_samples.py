"""Read exact pinned public source, render four samples offline into private files."""
import argparse,hashlib,html,json,os,sys
from pathlib import Path
from bs4 import BeautifulSoup
HERE=Path(__file__).resolve().parent
FIXTURES=HERE.parent/'reviews/cms-evaluation-2026-12-02/fixtures.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def prepare(source,output):
 source=Path(source).resolve();output=Path(output);output.mkdir(mode=0o700,parents=True,exist_ok=True)
 sys.path.insert(0,str(source));os.chdir(source)
 import build_visual_site as visual
 import patch_archive_v1 as patch
 import garage_guides_v1 as garage
 records=json.loads(Path('data/visual_guides.json').read_text())['guides'];enriched=visual.enrich(records)
 writes={};visual.legacy.write=lambda path,body:writes.update({path:body})
 patch.build(lambda path,body:writes.update({path:body}),lambda title,desc,path,body,*a,**kw:body,lambda p='':'/gta-6/'+p,lambda _: '')
 fixtures=json.loads(FIXTURES.read_text());payloads=[];evidence=[]
 for sample in fixtures['samples']:
  ref=sample['source_record'];file=Path(ref['file']);data=file.read_bytes()
  if ref.get('file_sha256'):assert sha(data)==ref['file_sha256'];record={'source_file':str(file)}
  else:
   rows=json.loads(data);rows=rows.get('guides',rows.get('records',[]));record=next(r for r in rows if all(r.get(k)==v for k,v in ref['selector'].items()));assert sha(canonical(record))==ref['record_sha256']
  for dep in sample['dependent_sources']:assert sha(Path(dep['path']).read_bytes())==dep['sha256'],dep['path']
  ident=sample['content_id']
  if 'source_steps_count' in sample:
   steps=garage.SOUTH_STEPS if sample['sample_type']=='guide_with_video' else record['steps']
   assert len(steps)==sample['source_steps_count']
  if sample['sample_type'] in {'guide','glitch'}:
   row=next(g for g in enriched if g['id']==ident);visual.guide(row,enriched);page=writes[(row.get('canonical_path') or 'guide-e-tutorial/'+ident+'/')+'index.html'];title=row['safe_title'];summary=row['summary']
  elif sample['sample_type']=='news_patch':
   page=writes['patch/2026-11-30/index.html'];title='Patch GTA VI 930.087.001 del 30 novembre 2026';summary='Correzioni ufficiali, piattaforme e stato delle segnalazioni community: nessuna prova personale nel gioco.'
  else:page=garage.south_body('/gta-6/');title='Southside Storage: cinque murales e garage';summary='Percorso originale degli otto passaggi; video PowerPyx conservato come solo riferimento offline.'
  soup=BeautifulSoup(page,'html.parser');root=soup.select_one('article') or soup.select_one('main') or soup
  for node in root.select('script,style,iframe,img,video,audio,button,input,svg,nav'):node.decompose()
  # Preserve every remaining text token in original order, with no HTML input.
  blocks=[]
  for text in root.find_all(string=True):
   value=' '.join(str(text).split())
   if value:blocks.append({'type':'heading' if text.parent.name in {'h1','h2','h3','h4'} else 'paragraph','text':value})
  sources=list(dict.fromkeys(a.get('href') for a in root.select('a[href]') if a.get('href','').startswith('https://')))
  if sample.get('video_reference'):sources.append(sample['video_reference']['url'])
  bodytext=' '.join(b['text'] for b in blocks);assert bodytext==' '.join(root.stripped_strings).replace('\xa0',' ') or ' '.join(bodytext.split())==' '.join(' '.join(root.stripped_strings).split())
  payload={'project':'gta-vi-italia','content_id':ident,'revision_id':'local-poc-v1','source_sha256':ref.get('record_sha256',ref.get('file_sha256')),'expected_revision':0,'legacy_path':sample['legacy_path'],'type':sample['sample_type'],'title':title,'summary':summary,'blocks':blocks,'sources':list(dict.fromkeys(sources)),'editorial':{'source_record':record,'sample_contract':sample,'media_approval':'unchanged; no attachments imported','normalized_text_sha256':sha(bodytext.encode())},'requested_status':'draft'}
  payloads.append(payload);evidence.append({'content_id':ident,'source_hash_verified':True,'dependent_hashes_verified':len(sample['dependent_sources']),'text_sha256':sha(bodytext.encode()),'blocks':len(blocks),'expected_steps':sample.get('source_steps_count'),'legacy_path':sample['legacy_path']})
 out=output/'payloads.json';out.write_text(json.dumps(payloads,ensure_ascii=False));out.chmod(0o600)
 (output/'samples-evidence.json').write_text(json.dumps(evidence,indent=2));print(json.dumps({'samples':len(payloads),'hashes_verified':True}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('output');a=p.parse_args();prepare(a.source,a.output)
