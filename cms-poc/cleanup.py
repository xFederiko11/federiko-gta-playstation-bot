"""Destroy only this POC's named containers/volumes and revoke local secret files."""
import argparse,json
from pathlib import Path
from runtime import docker

def cleanup(root):
 root=Path(root);cfg=json.loads((root/'runtime.json').read_text());prefix=cfg['instance']
 if not prefix.startswith('botx-cms-poc-'):raise ValueError('Not a disposable POC')
 for name in [cfg['wp'],cfg['db']]:docker('rm','-f',name)
 for name in [prefix+'-wpdata',prefix+'-dbdata']:docker('volume','rm',name)
 docker('network','rm',cfg['network'])
 for pattern in ['*.env','setup.json','api.json','*.sql','*.tgz']:
  for file in root.glob(pattern):file.unlink()
 print(json.dumps({'instance':prefix,'containers_removed':2,'volumes_removed':2,'network_removed':True,'secret_and_dump_files_removed':True}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime');a=p.parse_args();cleanup(a.runtime)
