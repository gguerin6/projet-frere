"""Lance l'application en local, sans Internet : python3 scripts/servir.py [--original] [--port 8000]
--original : sert la copie exacte de l'artefact publié."""
from commun import *
import http.server,functools
CDN=b'https://cdn.jsdelivr.net/npm/three@0.170.0/'
class H(http.server.SimpleHTTPRequestHandler):
    extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.js':'text/javascript','.mjs':'text/javascript','.webp':'image/webp','.glb':'model/gltf-binary','.bin':'application/octet-stream'}
    def translate_path(s,p):
        q=p.split('?')[0]
        if q.startswith('/_vendor/'): return R+'standalone/vendor/three/'+q[9:].replace('..','')
        if q.startswith('/_projet/'): return R+q[9:].replace('..','')
        return super().translate_path(p)
    def do_GET(s):
        f=s.translate_path(s.path);f=os.path.join(f,'index.html') if os.path.isdir(f) else f
        if f.endswith('.html') and os.path.exists(f): # three.js servi depuis standalone/vendor : les sources ne sont pas modifiées
            b=open(f,'rb').read().replace(CDN,b'/_vendor/');s.send_response(200);s.send_header('Content-Type','text/html; charset=utf-8');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
        else: super().do_GET()
    def log_message(s,*a): pass
def serveur(d,port): return http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(H,directory=d))
if __name__=='__main__':
    a=sys.argv;p=int(a[a.index('--port')+1]) if '--port' in a else 8000;d=R+('original/artifact' if '--original' in a else 'standalone/site')
    if not os.path.exists(d+'/index.html'): import subprocess;subprocess.run([sys.executable,R+'pipeline/web.py'],check=True)
    print(f'http://127.0.0.1:{p}/  (Ctrl+C pour arrêter)');serveur(d,p).serve_forever()
