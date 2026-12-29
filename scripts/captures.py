"""Captures de référence de l'application : python3 scripts/captures.py [dossier]
Un navigateur installé suffit (Chrome, Chromium ou Edge). Écrit screenshots/*.jpg et screenshots/cameras.json. À ne lancer que pour un export demandé."""
from commun import *
import shutil, threading
from navigateur import Page
from servir import serveur

NIVEAUX = {"rdc": "G", "n1": "A", "n2": "B", "combles": "C", "ext": "X"}
LARGEUR, HAUTEUR = 1200, 750
PRISE = """js => {
  (0, eval)('(() => {' + js + '})()');
  for (let i = 0; i < 60; i++) V.pas(.05, i * 50);
  V.R.render(V.S, V.cam);
  const c = V.cam, d = c.getWorldDirection(new V.T.Vector3());
  return {position_glb: c.position.toArray(), direction_glb: d.toArray(), champ_vertical_deg: c.fov, decentrement_vertical: V.E.bas, exposition: 2 ** V.reg[48]};  // moyenne des douze directions
}"""


def vues() -> list[tuple[str, str, str]]:
    """(fichier, commande de l'application, légende) de chaque capture"""
    L = []
    for v in lire("core/generated/navigation.json")["points_apparition"]:
        z = NIVEAUX[v["niveau"]]
        L.append((v["id"], f"V.vers('{z}',...V.J.views['{z}'][{v['id'].split('-')[-1]}-1].slice(1))", v["nom"]))
    etages = {n: z for n, z in NIVEAUX.items() if n != "ext"}
    L += [(f"maquette-{n}", f"V.entreMaquette('{z}')", f"Maquette ouverte {n}") for n, z in [*etages.items(), ("maison", "X")]]
    L += [(f"dessus-{n}", f"V.entreMaquette('{z}');V.orb.el=1.5;V.orb.az=0;V.orb.d=11", f"Vue du dessus {n}") for n, z in etages.items()]
    e = lire("core/data/building.json")["plan"]["escalier"]
    y = (e["y0"] + e["y1"]) / 2
    return L + [
        ("escalier-bas", f"V.vers('B',[{e['depart_x'] + 0.75:.2f},{y},0],[4.2,{y},2.2])", "Escalier depuis le bas"),
        ("escalier-haut", f"V.vers('C',[{e['tremie'][0] - 0.45:.2f},{y},0],[6.6,{y},-1.6])", "Escalier depuis le haut"),
        ("vue-fenetre-n1", "V.vers('A',[4.98,1.1,0],[4.98,-8,.9])", "Vers l’extérieur depuis la porte-fenêtre centrale"),
        ("entree-n1", "V.bascule('ea',true);V.DY.ea.t=1;V.vers('A',[11.2,4.3,-.15],[7,4.0,1.1])", "Entrée du logement 1 depuis la terrasse"),
        ("entree-n2", "V.vers('B',[7.6,3.6,0],[7.8,7,1.2])", "Porte d’entrée du logement 2"),
    ]


def main(dossier: str) -> None:
    s = serveur(R + "standalone/site", 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    shutil.rmtree(dossier, ignore_errors=True)
    os.makedirs(dossier)
    cameras = []
    with Page(LARGEUR, HAUTEUR) as p:
        p.avant_chargement("window.__fige = true; try { localStorage.setItem('visite-1798', 'vue') } catch {}")  # sans la carte d'accueil
        p.ouvrir(f"http://127.0.0.1:{s.server_port}/")
        p.attendre('window.V && !document.getElementById("load")')
        p.evaluer("() => V.charge('E').then(() => 1)")  # la maison se monte étage par étage, derrière la photo
        p.evaluer("() => { document.head.insertAdjacentHTML('beforeend', '<style>#aide,#photo,#act{display:none!important}</style>') }")
        for nom, js, legende in vues():
            c = p.evaluer(PRISE, js)
            p.capture(f"{dossier}/{nom}.jpg")
            c = {k: [round(x, 4) for x in v] if isinstance(v, list) else round(v, 3) for k, v in c.items()}
            x, y, z = c["position_glb"]
            cameras.append(dict(fichier=nom + ".jpg", nom=legende, **c, position_maison=[x, -z, y]))
        erreurs = [e for e in p.erreurs if "favicon" not in e]
    s.shutdown()
    with open(f"{dossier}/cameras.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(source=f"application autonome, {LARGEUR}×{HAUTEUR}, lumière précalculée", cameras=cameras), f, ensure_ascii=False, indent=1)
    print(len(cameras), "captures ; erreurs :", erreurs or "aucune")


if __name__ == "__main__":
    main(sys.argv[1].rstrip("/\\") if len(sys.argv) > 1 else R + "screenshots")
