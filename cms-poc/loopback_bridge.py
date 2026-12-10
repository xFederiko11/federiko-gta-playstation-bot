"""Ephemeral loopback test bridge into a Docker --internal network.

Docker 29 does not publish ports for an internal-only network. This test-only
bridge preserves that isolation: fixed container, fixed destination 127.0.0.1:80,
no arbitrary proxy targets, no logging of request headers/bodies/credentials.
"""
import argparse,base64,json
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from runtime import docker
PHP=r'''
$q=json_decode(stream_get_contents(STDIN),true);$c=curl_init('http://127.0.0.1'.$q['path']);
curl_setopt_array($c,[CURLOPT_CUSTOMREQUEST=>$q['method'],CURLOPT_HTTPHEADER=>$q['headers'],CURLOPT_RETURNTRANSFER=>true,CURLOPT_FOLLOWLOCATION=>false,CURLOPT_TIMEOUT=>20,CURLOPT_HEADER=>true]);
if($q['body']!=='')curl_setopt($c,CURLOPT_POSTFIELDS,base64_decode($q['body']));
$r=curl_exec($c);if($r===false){echo json_encode(['error'=>'local_transport']);exit(1);}
$n=curl_getinfo($c,CURLINFO_HEADER_SIZE);echo json_encode(['status'=>curl_getinfo($c,CURLINFO_RESPONSE_CODE),'headers'=>explode("\r\n",trim(substr($r,0,$n))),'body'=>base64_encode(substr($r,$n))]);
'''
def main(root):
 cfg=json.loads((Path(root)/'runtime.json').read_text())
 class Bridge(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def handle_one(self):
   if not self.path.startswith('/') or self.path.startswith('//'):self.send_error(400);return
   body=self.rfile.read(int(self.headers.get('Content-Length',0)))
   headers=[k+': '+v for k,v in self.headers.items() if k.lower() not in {'connection','transfer-encoding','accept-encoding','content-length'}]
   query={'method':self.command,'path':self.path,'headers':headers,'body':base64.b64encode(body).decode()}
   try:r=json.loads(docker('exec','-i',cfg['wp'],'php','-r',PHP,input=json.dumps(query)))
   except Exception:self.send_error(502);return
   self.send_response(r['status'])
   for h in r['headers'][1:]:
    if ':' in h:
     k,v=h.split(':',1)
     if k.lower() not in {'connection','transfer-encoding','content-length'}:self.send_header(k,v.strip())
   data=base64.b64decode(r['body']);self.send_header('Content-Length',str(len(data)));self.end_headers()
   if self.command!='HEAD':self.wfile.write(data)
  do_GET=do_POST=do_HEAD=do_OPTIONS=handle_one
 server=ThreadingHTTPServer(('127.0.0.1',cfg['port']),Bridge)
 print('PRIVATE_LOOPBACK_BRIDGE_READY',cfg['port'],flush=True)
 try:server.serve_forever()
 finally:server.server_close()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runtime');a=p.parse_args();main(a.runtime)
