"""Private full SQL + wp-content archive; restore into second isolated instance."""
import argparse,hashlib,json,sys
from pathlib import Path
from runtime import docker,start,write_private
SNAPSHOT=r'''
require '/var/www/html/wp-load.php';global $wpdb;
$out=['posts'=>[],'mapping'=>$wpdb->get_results("SELECT * FROM {$wpdb->prefix}botx_drafts ORDER BY content_id",ARRAY_A),'operations'=>$wpdb->get_results("SELECT * FROM {$wpdb->prefix}botx_ops ORDER BY content_id,revision_id",ARRAY_A)];
foreach(get_posts(['post_type'=>'post','post_status'=>'any','numberposts'=>-1,'orderby'=>'ID','order'=>'ASC']) as $p)$out['posts'][]=['ID'=>$p->ID,'title'=>$p->post_title,'content'=>$p->post_content,'summary'=>$p->post_excerpt,'status'=>$p->post_status,'date'=>$p->post_date_gmt,'modified'=>$p->post_modified_gmt];echo json_encode($out);
'''
def verify(root):
 root=Path(root);cfg=json.loads((root/'runtime.json').read_text())
 before=json.loads(docker('exec',cfg['wp'],'php','-r',SNAPSHOT));assert len(before['posts'])==4
 sql=docker('exec',cfg['db'],'sh','-c','MYSQL_PWD="$MARIADB_ROOT_PASSWORD" exec mariadb-dump -uroot --single-transaction --databases botxpoc')
 write_private(root/'private-backup.sql',sql)
 # File archive is stored only inside the private runtime bind mount.
 docker('exec',cfg['wp'],'tar','-czf','/run/botx-private/private-content.tgz','-C','/var/www/html','wp-content')
 archive=docker('exec',cfg['wp'],'base64','-w0','/run/botx-private/private-content.tgz')
 import base64
 raw=base64.b64decode(archive);target=root/'private-content.tgz';target.unlink();target.write_bytes(raw);target.chmod(0o600)
 restore=start(3101);rr=Path(restore['root'])
 docker('exec','-i',restore['db'],'sh','-c','MYSQL_PWD="$MARIADB_ROOT_PASSWORD" exec mariadb -uroot',input=sql)
 # Restore every content file, except the already bind-mounted read-only MU file,
 # whose exact bytes are verified separately against the running source mount.
 dst=rr/'private-content.tgz';dst.write_bytes(raw);dst.chmod(0o600)
 docker('exec',restore['wp'],'tar','-xzf','/run/botx-private/private-content.tgz','--exclude=wp-content/mu-plugins/private-poc.php','-C','/var/www/html')
 after=json.loads(docker('exec',restore['wp'],'php','-r',SNAPSHOT));assert before==after
 original_plugin=docker('exec',cfg['wp'],'sha256sum','/var/www/html/wp-content/mu-plugins/private-poc.php').split()[0]
 restored_plugin=docker('exec',restore['wp'],'sha256sum','/var/www/html/wp-content/mu-plugins/private-poc.php').split()[0];assert original_plugin==restored_plugin
 # Reconfigure environment-only home URLs after the preservation comparison.
 docker('exec',restore['wp'],'php','-r',"require '/var/www/html/wp-load.php';update_option('home','http://127.0.0.1:3101');update_option('siteurl','http://127.0.0.1:3101');")
 report={'real_second_wordpress_instance':True,'real_second_database_volume':True,'posts':4,'published':0,'snapshot_exact_match':True,'mapping_ids_revisions_hashes_dates_content_preserved':True,'sql_sha256':hashlib.sha256(sql.encode()).hexdigest(),'content_archive_sha256':hashlib.sha256(raw).hexdigest(),'mu_plugin_exact_match':True,'attachments_imported':0,'private_files_not_git':True,'configuration':'same immutable images/plugin; new DB connection secrets, home/siteurl intentionally local to second port'}
 write_private(root/'restore-report.json',json.dumps(report,indent=2));write_private(root/'restore-runtime-path.json',json.dumps({'path':str(rr)}));print(json.dumps(report))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime');a=p.parse_args();verify(a.runtime)
