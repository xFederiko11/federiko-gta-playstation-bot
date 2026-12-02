"""Real loopback WordPress calls, no mocks, social endpoints or remote writes."""
import argparse,concurrent.futures,copy,hashlib,json,sys,time
from pathlib import Path
from urllib.parse import urlsplit
import requests
from bs4 import BeautifulSoup
from runtime import docker,HERE,write_private

def normalized(html):return ' '.join(BeautifulSoup(html,'html.parser').stripped_strings)
def digest(text):return hashlib.sha256(text.encode()).hexdigest()
def api_session(secret):
 s=requests.Session();s.trust_env=False;s.auth=(secret['username'],secret['password']);return s

def verify(root):
 root=Path(root);cfg=json.loads((root/'runtime.json').read_text());secret=json.loads((root/'api.json').read_text());base='http://127.0.0.1:'+str(cfg['port'])
 assert urlsplit(base).hostname=='127.0.0.1';assert (root/'api.json').stat().st_mode&0o777==0o600
 inspect=json.loads(docker('inspect',cfg['wp']))[0];binding=inspect['HostConfig']['PortBindings'];assert binding=={'80/tcp':[{'HostIp':'127.0.0.1','HostPort':str(cfg['port'])}]}
 net=json.loads(docker('network','inspect',cfg['network']))[0];assert net['Internal'] is True
 s=api_session(secret);payloads=json.loads((root/'payloads.json').read_text());url=base+'/?rest_route=/botx/v1/drafts'
 report={'scope':'real local WordPress REST, no production or provider access','binding_loopback_only':True,'network_internal':True,'api_secret_mode':'0600','checks':{},'samples':[]}
 # Never import any sample until the HTTP guard is actually active.
 for path in ['/', '/?rest_route=/botx/v1/drafts']:
  assert requests.get(base+path,timeout=10).status_code==401
 for p in payloads:
  r=s.post(url,json=p,timeout=10);assert r.status_code==200,(r.status_code,r.text[:200]);row=r.json();assert row['status']=='draft';assert row['payload']==p
  assert normalized(row['content'])==' '.join(b['text'] for b in p['blocks'])
  reread=s.get(base+'/?rest_route=/botx/v1/drafts/'+p['content_id'],timeout=10);assert reread.status_code==200 and reread.json()['cms_id']==row['cms_id']
  if p['type']=='glitch':assert 'non riconfermat' in normalized(row['content']).lower()
  report['samples'].append({'content_id':p['content_id'],'cms_id':row['cms_id'],'status':row['status'],'legacy_path':p['legacy_path'],'blocks':len(p['blocks']),'payload_sha256':row['stored_payload_sha256'],'content_sha256':row['actual_content_sha256'],'normalized_text_sha256':digest(normalized(row['content'])),'roundtrip_all_payload_fields':True})
  write_private(root/(p['content_id']+'.receipt.json'),json.dumps(row,ensure_ascii=False))
 report['checks']['four_drafts_roundtrip']=True
 p=payloads[0]
 def duplicate(_):
  with api_session(secret) as c:
   r=c.post(url,json=p,timeout=15);assert r.status_code==200,(r.status_code,r.text[:200]);return r.json()['cms_id']
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:ids=list(pool.map(duplicate,range(4)))
 assert len(set(ids))==1;report['checks']['four_concurrent_duplicates_one_id']=True
 # A fresh content ID is raced too, in an isolated test that is then deleted.
 fresh=copy.deepcopy(p);fresh['content_id']='atomic-race-test'
 def create_race(_):
  with api_session(secret) as c:
   r=c.post(url,json=fresh,timeout=15);assert r.status_code==200,(r.status_code,r.text[:100]);return r.json()['cms_id']
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:ids=list(pool.map(create_race,range(4)))
 assert len(set(ids))==1;report['checks']['concurrent_first_delivery_unique_constraint']=True
 # No blind retry on uncertain delivery: reconcile by ID with GET.
 reconciled=s.get(base+'/?rest_route=/botx/v1/drafts/'+p['content_id'],timeout=10).json()
 assert reconciled['cms_id']==report['samples'][0]['cms_id'];report['checks']['uncertain_response_reconciled_get_only']=True
 different=copy.deepcopy(p);different['title']+=' changed same operation'
 assert s.post(url,json=different,timeout=10).status_code==409;report['checks']['same_revision_different_payload_409']=True
 # A human-intent edit through genuine WordPress wp_update_post, not adapter.
 postid=reconciled['cms_id'];human_title='Titolo modificato manualmente · prova locale'
 php="wp_set_current_user(1);wp_update_post(['ID'=>"+str(postid)+",'post_title'=>'"+human_title+"']);"
 docker('exec',cfg['wp'],'php','-r',"require '/var/www/html/wp-load.php';"+php)
 changed=s.get(base+'/?rest_route=/botx/v1/drafts/'+p['content_id'],timeout=10).json();assert changed['server_revision']==2 and changed['title']==human_title
 update=copy.deepcopy(p);update['revision_id']='local-poc-v2';update['expected_revision']=1
 assert s.post(url,json=update,timeout=10).status_code==409
 assert s.get(base+'/?rest_route=/botx/v1/drafts/'+p['content_id'],timeout=10).json()['title']==human_title
 report['checks']['human_core_edit_revision_conflict_409']=True
 # Restore using a NEW operation that explicitly acknowledges the human revision.
 update['expected_revision']=2
 assert s.post(url,json=update,timeout=10).status_code==200
 report['checks']['explicit_reconciliation_new_revision']=True
 for status in ['publish','future','private','pending']:
  bad=copy.deepcopy(p);bad['requested_status']=status
  assert s.post(url,json=bad,timeout=10).status_code==400
  assert s.post(base+'/?rest_route=/wp/v2/posts/'+str(postid),json={'status':status},timeout=10).status_code==403
 report['checks']['dedicated_principal_non_draft_rejected']=True
 # No media endpoint for the principal, nor an attachment field in the contract.
 assert s.post(base+'/?rest_route=/wp/v2/media',files={'file':('unlicensed.jpg',b'not-an-image','image/jpeg')},timeout=10).status_code==403
 for reference in ['unlicensed.jpg','youtube-thumbnail.jpg','extracted-frame.jpg']:
  bad=copy.deepcopy(p);bad['media_download']=reference;assert s.post(url,json=bad,timeout=10).status_code==400
 report['checks']['media_not_granted_by_cms']=True
 anonymous={}
 for path in ['/',p['legacy_path'],'/?p='+str(postid)+'&preview=true','/?rest_route=/botx/v1/drafts/'+p['content_id'],'/?rest_route=/wp/v2/posts','/?feed=rss2','/?s=auto','/wp-sitemap.xml','/?attachment_id=99','/robots.txt']:
  r=requests.get(base+path,timeout=10,allow_redirects=False);assert r.status_code in {401,403},(path,r.status_code);assert p['title'] not in r.text and human_title not in r.text;anonymous[path]=r.status_code
 report['anonymous_access']=anonymous
 # Delete only the isolated atomic-race sample; never any production journal.
 php="global $wpdb;$t=$wpdb->prefix.'botx_drafts';$id=$wpdb->get_var(\"SELECT post_id FROM $t WHERE content_id='atomic-race-test'\");wp_delete_post($id,true);$wpdb->delete($t,['content_id'=>'atomic-race-test']);$wpdb->delete($wpdb->prefix.'botx_ops',['content_id'=>'atomic-race-test']);"
 docker('exec',cfg['wp'],'php','-r',"require '/var/www/html/wp-load.php';"+php)
 count=json.loads(docker('exec',cfg['wp'],'php','-r',"require '/var/www/html/wp-load.php';echo json_encode(wp_count_posts('post'));"));assert int(count.get('draft',0))==4 and int(count.get('publish',0))==0
 report['counts']=count
 # Revocation of the REAL application password, then a denied authenticated read.
 docker('exec',cfg['wp'],'php','-r',"require '/var/www/html/wp-load.php';$s=json_decode(file_get_contents('/run/botx-private/api.json'),true);WP_Application_Passwords::delete_application_password($s['user_id'],$s['uuid']);")
 assert s.get(base+'/?rest_route=/botx/v1/drafts/'+p['content_id'],timeout=10).status_code==401;report['checks']['revoked_application_password_401']=True
 report['not_verified']=['physical iPhone/Safari','hosted provider','production migration or redirects','new media rights','Pages CMS hosted service']
 write_private(root/'api-report.json',json.dumps(report,indent=2,ensure_ascii=False));print(json.dumps({'checks_passed':len(report['checks']),'drafts':4,'published':0,'anonymous_paths_denied':len(anonymous)}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime');a=p.parse_args();verify(a.runtime)
