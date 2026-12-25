"""Annotate every research lead; no one-item cap, factual promotion or publication."""
from collections import Counter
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
  counts=Counter(c.get('id') for c in claims if isinstance(c,dict) and isinstance(c.get('id'),str))
  for claim in claims:
   if not isinstance(claim,dict):continue
   claim_id=claim.get('id')
   lead=claim.get('lead_id',claim_id)
   if not isinstance(lead,str):continue
   try:
    if not isinstance(claim_id,str) or counts[claim_id]!=1:raise ValueError('Missing or duplicate claim ID')
    decision=review({'schema':'gta6-claim-dossiers-v1','claims':[claim]})['decisions'][0]
   except ValueError as exc:
    decision={'id':claim_id,'editorially_reviewable':False,'auto_publish':False,'reason':str(exc)}
   methods.setdefault(lead,[]).append((claim,decision))
 for row in rows:
  if row.get('owner')=='WORK 03':continue
  known=reviews.get(row['id']);probe=probes.get(row['id'])
  result={'gameplay_publishable':False,'auto_publish':False,
          'missing':['reviewed_claims','independent_corroboration','patch_platform_test','specific_media_reuse']}
  if probe:result['source_access']={'http':probe.get('http'),'checked_on':probe['checked_on'],'content_reviewed':False}
  if known:
   if (known.get('reviewed_originals') is not True or known.get('scope')!='source_coverage_only'
       or known.get('gameplay_method_ready') is not False):
    result.update(status='evidence_incomplete',comparison_hold='originali o ambito del confronto da verificare')
   else:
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
   decisions=methods[row['id']]
   result['method_reviews']=[decision for _,decision in decisions]
   if len(decisions)==1:result['method_review']=decisions[0][1]
   result['held_claims']=[decision for _,decision in decisions if not decision['editorially_reviewable']]
   sections=[]
   for claim,decision in decisions:
    if decision['editorially_reviewable']:
     sections.append({'text':claim['statement'],'target_page':claim['target_page'],
                      'sources':decision['confirmed_urls'],'state':'Bozza','label':'VERIFICATO'})
    elif decision.get('observations'):
     # Report what the source says, without turning its description into instructions.
     observation=decision['observations'][0]
     label=claim.get('source_nature')
     if label not in {'DATAMINING','RUMOR'}:label='COMMUNITY · DA VERIFICARE'
     sections.append({'text':'Segnalazione di '+observation['source']+': '+claim['statement'],
                      'label':label,'sources':[observation['url']],'date':observation['date'],
                      'platform':claim.get('platform') or 'non documentata','version':claim.get('patch') or 'non documentata',
                      'observed':observation['description'],'unknown':'Riproducibilità da verificare.',
                      'target_page':claim['target_page'],'state':'Bozza esplorativa'})
   if sections:
    result['draft_sections']=sections
    result['status']='method_ready_for_editorial_review' if any(d['editorially_reviewable'] for d in result['method_reviews']) else 'exploratory_draft'
    result['missing']=['original_article_review','publication_qa']
  row['dossier']=result
 return rows
