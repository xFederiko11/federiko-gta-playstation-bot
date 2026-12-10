"""Local disposable containers; secrets/dumps only in a private /tmp directory."""
import argparse,json,os,secrets,subprocess,tempfile,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOCKET='unix:///var/run/docker.sock'
WP_TAG='wordpress:php8.3-apache';DB_TAG='mariadb:11.4'
def docker(*args,input=None):
 env={k:v for k,v in os.environ.items() if k not in {'DOCKER_HOST','DOCKER_CONTEXT','DOCKER_TLS','DOCKER_TLS_VERIFY','DOCKER_CERT_PATH'}}
 p=subprocess.run(['docker','--host='+SOCKET,*map(str,args)],input=input,text=True,capture_output=True,env=env)
 if p.returncode:raise RuntimeError('Docker operation failed: '+str(args[0])+' '+p.stderr[-700:])
 return p.stdout.strip()
def write_private(path,text):path.write_text(text);path.chmod(0o600)
def start(port=3100):
 import socket
 with socket.socket() as sock:sock.bind(('127.0.0.1',port))
 # This file contains public code only; Apache's www-data must read the mount.
 (HERE/'private-poc.php').chmod(0o644)
 root=Path(tempfile.mkdtemp(prefix='botx-cms-poc-',dir='/tmp'));root.chmod(0o700)
 instance=root.name;network=instance+'-net';db=instance+'-db';wp=instance+'-wp'
 # Resolve tags once; all containers, including restore, use immutable digests.
 images={key:json.loads(docker('image','inspect',tag))[0]['RepoDigests'][0] for key,tag in [('wordpress',WP_TAG),('mariadb',DB_TAG)]}
 secret={key:secrets.token_urlsafe(36) for key in ['owner_password','drafter_password','db_password','root_password']}
 secret['base_url']='http://127.0.0.1:'+str(port)
 write_private(root/'setup.json',json.dumps(secret))
 write_private(root/'db.env','MARIADB_DATABASE=botxpoc\nMARIADB_USER=botxpoc\nMARIADB_PASSWORD='+secret['db_password']+'\nMARIADB_ROOT_PASSWORD='+secret['root_password']+'\n')
 extra="define('DISABLE_WP_CRON',true);define('DISALLOW_FILE_MODS',true);define('WP_ENVIRONMENT_TYPE','local');define('AUTOMATIC_UPDATER_DISABLED',true);define('WP_POST_REVISIONS',true);"
 write_private(root/'wp.env','WORDPRESS_DB_HOST='+db+'\nWORDPRESS_DB_USER=botxpoc\nWORDPRESS_DB_PASSWORD='+secret['db_password']+'\nWORDPRESS_DB_NAME=botxpoc\nWORDPRESS_CONFIG_EXTRA='+extra+'\n')
 config={'root':str(root),'instance':instance,'network':network,'db':db,'wp':wp,'port':port,'images':images,'secret_file_mode':'0600','network_internal':True,'public_preview':False}
 write_private(root/'runtime.json',json.dumps(config,indent=2))
 docker('network','create','--internal',network)
 docker('volume','create',instance+'-dbdata');docker('volume','create',instance+'-wpdata')
 docker('run','-d','--name',db,'--network',network,'--env-file',root/'db.env','--mount',f'type=volume,src={instance}-dbdata,dst=/var/lib/mysql',images['mariadb'])
 for _ in range(40):
  try:docker('exec',db,'healthcheck.sh','--connect','--innodb_initialized');break
  except RuntimeError:time.sleep(1)
 else:raise RuntimeError('Local database not ready')
 docker('run','-d','--name',wp,'--network',network,'-p',f'127.0.0.1:{port}:80','--env-file',root/'wp.env','--mount',f'type=volume,src={instance}-wpdata,dst=/var/www/html','--mount',f'type=bind,src={HERE / "private-poc.php"},dst=/var/www/html/wp-content/mu-plugins/private-poc.php,readonly','--mount',f'type=bind,src={root},dst=/run/botx-private','--mount',f'type=bind,src={HERE / "setup.php"},dst=/run/botx-setup.php,readonly',images['wordpress'])
 for _ in range(40):
  try:docker('exec',wp,'test','-f','/var/www/html/wp-config.php');break
  except RuntimeError:time.sleep(1)
 result=json.loads(docker('exec',wp,'php','/run/botx-setup.php'));config['setup']=result
 configured=docker('exec',wp,'php','-r',"define('SHORTINIT',true);require '/var/www/html/wp-load.php';echo $wpdb->get_var(\"SELECT option_value FROM wp_options WHERE option_name='siteurl'\");")
 if configured!=secret['base_url']:raise RuntimeError('Empty/mismatched private site URL; do not import drafts')
 # Rootless container UID mapping can differ from the workspace owner. Transfer
 # the credential only in memory and recreate it as this user, never stdout.
 api=docker('exec',wp,'cat','/run/botx-private/api.json')
 (root/'api.json').unlink();write_private(root/'api.json',api)
 write_private(root/'runtime.json',json.dumps(config,indent=2));print(json.dumps({'runtime':str(root),'setup':result,'images':images}))
 return config
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=3100);a=p.parse_args();start(a.port)
