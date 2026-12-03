"""Annotate every research lead; no one-item cap, factual promotion or publication."""
import json
from pathlib import Path
REVIEWS=Path('data/dossier-source-coverage-v1.json')
ACCESS=Path('data/dossier-source-access-v1.json')
CLAIMS=Path('data/guide-claim-dossiers-v1.json')
def annotate(rows):
 reviews={r['lead_id']:r for r in json.loads(REVIEWS.read_text())['reviews']} if REVIEWS.exists() else {}
 probes={r['id']:r for r in json.loads(ACCESS.read_text())['records']} if ACCESS.exists() else {}
 methods={}
 if CLAIMS.exists():
  from guide_claim_evidence_gate import review
  claims=json.loads(CLAIMS.read_text())['claims']
  if len({c['id'] for c in claims})!=len(claims):raise ValueError('Duplicate method claim across batches')
  for start in range(0,len(claims),30):
   chunk=claims[start:start+30]
   decisions=review({'schema':'gta6-claim-dossiers-v1','claims':chunk})['decisions']
   for claim,decision in zip(chunk,decisions):methods[claim.get('lead_id',claim['id'])]=decision
 for row in rows:
  if row.get('owner')=='WORK 03':continue
  known=reviews.get(row['id']);probe=probes.get(row['id'])
  result={'gameplay_publishable':False,'auto_publish':False,
          'missing':['reviewed_claims','independent_corroboration','patch_platform_test','specific_media_reuse']}
  if probe:result['source_access']={'http':probe.get('http'),'checked_on':probe['checked_on'],'content_reviewed':False}
  if known:
   if (known.get('reviewed_originals') is not True or known.get('scope')!='source_coverage_only'
       or known.get('gameplay_method_ready') is not False):
    raise ValueError('Invalid source comparison: no implicit factual promotion')
   result.update(status='source_comparison_completed',scope=known['scope'],target_page=known['target_page'],reviewed_on=known['reviewed_on'],
                 source_urls=[known['powerpyx'],known['pushsquare']],finding=known['fact'],limitations=known['conflict'],
                 missing=['patch_platform_test','trophy_safety_for_new_method','specific_media_reuse_for_new_publication'])
   total=known.get('powerpyx_total')
   if (type(total) is int and total>0 and total==known.get('pushsquare_total')
       and total==known.get('set_total')):
    result['draft_section']={
     'state':'Bozza','classification':'Verificato','target_page':known['target_page'],
     'heading':known['topic'],
     'text':f"Per completare il set {known['topic']} servono {total} carte. Confronta questo totale con le carte che hai già raccolto.",
     'sources':result['source_urls'],'reviewed_on':known['reviewed_on'],
     'excluded':known['conflict'],'next':'Confrontare con il testo attuale del canonical; integrare solo un delta sostanziale.',
    }
  else:result['status']='evidence_incomplete'
  if row['id'] in methods:
   result['method_review']=methods[row['id']]
   if methods[row['id']]['editorially_reviewable']:
    result['status']='method_ready_for_editorial_review'
    result['missing']=['original_article_review','specific_media_reuse','publication_qa']
  row['dossier']=result
 return rows
