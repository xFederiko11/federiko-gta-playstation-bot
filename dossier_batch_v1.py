"""Annotate every research lead; no one-item cap, factual promotion or publication."""
import json
from pathlib import Path
REVIEWS=Path('data/dossier-source-coverage-v1.json')
ACCESS=Path('data/dossier-source-access-v1.json')
def annotate(rows):
 reviews={r['lead_id']:r for r in json.loads(REVIEWS.read_text())['reviews']} if REVIEWS.exists() else {}
 probes={r['id']:r for r in json.loads(ACCESS.read_text())['records']} if ACCESS.exists() else {}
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
  else:result['status']='evidence_incomplete'
  row['dossier']=result
 return rows
