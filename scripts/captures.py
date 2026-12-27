"""Captures de référence de l'application (Chrome et playwright requis) : python3 scripts/captures.py
Écrit screenshots/*.jpg et screenshots/cameras.json. À ne lancer que pour un export demandé."""
from commun import *
import threading,shutil
from servir import serveur
from playwright.sync_api import sync_playwright
CH=next((c for c in('/usr/bin/google-chrome','/usr/bin/chromium') if os.path.exists(c)),None)
def navigateur(pw): return pw.chromium.launch(executable_path=CH,args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
if __name__=='__main__':
    s=serveur(R+'standalone/site',0);threading.Thread(target=s.serve_forever,daemon=True).start();U=f'http://127.0.0.1:{s.server_port}/';O=R+'screenshots/';shutil.rmtree(O,ignore_errors=True);os.makedirs(O);CAM=[]
    V=lire('core/generated/navigation.json')['points_apparition'];Z={'rdc':'G','n1':'A','n2':'B','combles':'C'}
    L=[(v['id'],f"V.vers('{Z[v['niveau']]}',...V.J.views['{Z[v['niveau']]}'][{v['id'].split('-')[-1]}-1].slice(1))",v['nom']) for v in V]
    L+=[(f'maquette-{n}',f"V.entreMaquette('{z}')",f'Maquette ouverte {n}') for n,z in[*Z.items(),('maison','X')]]
    L+=[(f'dessus-{n}',f"V.entreMaquette('{z}');V.orb.el=1.5;V.orb.az=0;V.orb.d=11",f'Vue du dessus {n}') for n,z in Z.items()]
    L+=[('escalier-bas',"V.vers('B',[8.3,3.95,0],[4.2,4.05,2.2])",'Escalier depuis le bas'),('escalier-haut',"V.vers('C',[3.2,4.05,0],[6.6,4.05,-1.6])",'Escalier depuis le haut'),('vue-fenetre-n1',"V.vers('A',[4.98,1.1,0],[4.98,-8,.9])",'Vers l’extérieur depuis la porte-fenêtre centrale'),('entree-n1',"V.bascule('ea',true);V.DY.ea.t=1;V.vers('A',[11.2,4.3,-.15],[7,4.0,1.1])",'Entrée du logement 1 depuis la terrasse'),('entree-n2',"V.vers('B',[7.6,3.6,0],[7.8,7,1.2])",'Porte d’entrée du logement 2')]
    with sync_playwright() as pw:
        b=navigateur(pw);p=b.new_page(viewport=dict(width=1200,height=750));err=[];p.on('pageerror',lambda e:err.append(str(e)));p.add_init_script('window.__fige=true');p.goto(U,timeout=120000);p.wait_for_function('window.V&&!document.getElementById("load")',timeout=400000);p.add_style_tag(content='#aide{display:none}')
        for n,js,nom in L:
            c=p.evaluate("(js)=>{(0,eval)('(()=>{'+js+'})()');for(let i=0;i<60;i++)V.pas(.05,i*50);V.R.render(V.S,V.cam);const c=V.cam,q=c.getWorldDirection(new V.T.Vector3());return{position_glb:c.position.toArray(),direction_glb:q.toArray(),champ_vertical_deg:c.fov,exposition:V.R.toneMappingExposure}}",js)
            p.screenshot(path=O+n+'.jpg',type='jpeg',quality=82,timeout=120000);c={k:([round(x,4) for x in v] if isinstance(v,list) else round(v,3)) for k,v in c.items()};CAM.append(dict(fichier=n+'.jpg',nom=nom,**c,position_maison=[c['position_glb'][0],-c['position_glb'][2],c['position_glb'][1]]))
        b.close()
    json.dump(dict(source='application autonome, 1200×750, lumière précalculée',cameras=CAM),open(O+'cameras.json','w'),ensure_ascii=False,indent=1);print(len(CAM),'captures ; erreurs :',err or 'aucune')
