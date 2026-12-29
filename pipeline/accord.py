"""Compare la vue 3D aux photos à 360 degrés, prises de la même place, et règle la 3D sur elles : aucune valeur à fixer à l'œil.

Usage : python3 pipeline/accord.py --regle                 LA commande à lancer quand les photos, la lumière ou les matières ont changé, après web.py : deux passages,
                                                           écrit core/lighting/accord.json et le met dans le site déjà assemblé (8 à 12 minutes sans carte graphique)
        python3 pipeline/accord.py                         écart de chaque vue et de chaque matière, sans rien écrire
        python3 pipeline/accord.py --controle              refuse (code 1) si une vue s'est éloignée de sa photo depuis le dernier réglage
        python3 pipeline/accord.py n1-sejour-205 … --planche f.jpg    quelques vues seulement ; planche photo, 3D, écart (rouge : 3D trop claire, bleu : trop sombre)

Une vue se nomme <point>-<cap> (tours.json ; cap en degrés, 0 au nord, 90 à l'ouest).
Méthode : dans la vraie application, même place, même regard et même réglage pour la photo et la 3D ; la 3D est dessinée une seconde fois un tiers de diaphragme plus claire, ce
qui dit de combien changer chaque matière, quelle que soit la courbe de l'image. Un facteur n'est gardé que s'il est à peu près le même dans toutes les vues : sinon l'écart vient
d'autre chose (une ombre, un reflet mal placé), et le corriger par la couleur fausserait les autres vues. Il s'applique à la couleur de la matière ; pour une matière très sombre,
dont on ne voit que les reflets (métal peint, verre noir), à la force de ses reflets.
"""
import argparse
import base64
import hashlib
import json
import math
import os
import signal
import sys
import threading
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE + "/scripts")
from navigateur import Page  # noqa: E402
from servir import serveur  # noqa: E402

FICHIER = RACINE + "/core/lighting/accord.json"
W, H, BAS = 960, 540, 0.21  # taille des images comparées ; regard baissé de 12 degrés, comme quelqu'un qui marche
VUES = {  # deux caps par point au plus : ce que l'on regarde vraiment dans la pièce
    "n2-salon": (190, 335), "n2-repas": (70, 290), "n2-cuisine": (110, 240), "n2-entree": (335,), "n2-salle-bain": (60, 280),
    "n1-sejour": (205, 110), "n1-repas": (15, 130), "n1-chambre1": (90, 180), "n1-chambre2": (270,), "n1-salle-eau": (30,),
    "combles-chambre1": (290,), "combles-chambre2": (190,), "combles-chambre3": (250,), "combles-palier": (250,), "combles-salle-eau": (320,),
    "rdc-atelier": (300, 120), "rdc-garage": (160,), "rdc-velos": (110,), "rdc-technique": (90,), "ext-cour": (10, 200), "ext-terrasse": (320, 150), "ext-entree-n2": (200,),
}
PIXELS, DISPERSION, BORNES = 1500, 0.12, (0.70, 1.45)  # il faut au moins tant de points et des vues d'accord entre elles ; au-delà des bornes, c'est la matière qu'il faut revoir
SOMBRE, REFLETS = 0.035, (0.5, 2.2)  # une matière plus sombre ne se voit que par ses reflets ; bornes de leur force
PAS, TOLERANCE = 1 / 3, 1.5  # diaphragme de l'essai ; écart admis par --controle, en niveaux sur 255

OUTILS = """()=>{const T=V.T,R=V.R,W=%d,H=%d,g=R.getContext();for(const e of document.body.children)if(e!==R.domElement)e.style.visibility='hidden';
const b64=u=>{const b=new Uint8Array(u.buffer,u.byteOffset,u.byteLength);let s='';for(let i=0;i<b.length;i+=32768)s+=String.fromCharCode.apply(null,b.subarray(i,i+32768));return btoa(s)};
const G=new T.ShaderMaterial({side:T.DoubleSide,uniforms:{id:{value:0}},vertexShader:'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform float id;void main(){gl_FragColor=vec4(mod(id,256.)/255.,floor(id/256.)/255.,0.,1.);}'}),noms=[''];G.toneMapped=false;
const rt=new T.WebGLRenderTarget(W,H,{minFilter:T.NearestFilter,magFilter:T.NearestFilter}),ecran=()=>{const p=new Uint8Array(W*H*4),q=new Uint8Array(W*H*3);g.readPixels(0,0,W,H,g.RGBA,g.UNSIGNED_BYTE,p);for(let i=0,j=0;i<p.length;i+=4){q[j++]=p[i];q[j++]=p[i+1];q[j++]=p[i+2]}return b64(q)};
const avance=n=>{for(let i=0;i<n;i++)V.pas(.05,performance.now()+i*50)},regarde=(l,t)=>{V.E.lacet=l;V.E.tangage=t;avance(60)};
window.ACCORD={avance,photo(l,t){regarde(l,t);V.rendu();return ecran()},
 vue(l,t,k){regarde(l,t);const e=R.toneMappingExposure,o=[];for(const f of[1,2**k]){R.toneMappingExposure=e*f;V.rendu();V.REPOS.n=0;for(let i=0;i<4;i++)V.repos();o.push(ecran())}R.toneMappingExposure=e;V.REPOS.n=0;return o},
 matieres(){const S=V.S,av=[],caches=[];S.traverse(o=>{if(!o.isMesh)return;const n=o.material&&o.material.name;if(!n||o.userData.vitre){if(o.visible){caches.push(o);o.visible=false}return}let i=noms.indexOf(n);if(i<0)i=noms.push(n)-1;av.push([o,o.onBeforeRender]);o.onBeforeRender=(r,s,c,a,m)=>{if(m===G){G.uniforms.id.value=i;G.uniformsNeedUpdate=true}}});
  const c=R.getClearColor(new T.Color).clone(),a=R.getClearAlpha(),f=S.background;S.background=null;S.overrideMaterial=G;R.setClearColor(0,1);R.setRenderTarget(rt);R.clear();R.render(S,V.cam);const p=new Uint8Array(W*H*4),q=new Uint16Array(W*H);R.readRenderTargetPixels(rt,0,0,W,H,p);
  R.setRenderTarget(null);S.overrideMaterial=null;S.background=f;R.setClearColor(c,a);for(const[o,h]of av)o.onBeforeRender=h;for(const o of caches)o.visible=true;for(let i=0;i<q.length;i++)q[i]=p[i*4]+256*p[i*4+1];return [b64(q),noms]}};return [R.domElement.width,R.domElement.height]}""" % (W, H)


def ouvre(site: str) -> Page:
    """la vraie application, sans fenêtre et figée : rien ne bouge que ce que l'on demande"""
    s = serveur(site, 0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    p = Page(W, H)
    p.avant_chargement("window.__fige = true")
    p.ouvrir(f"http://127.0.0.1:{s.server_port}/")
    p.attendre("window.V", 1800)  # une machine déjà occupée par un calcul peut mettre dix fois plus de temps
    p.evaluer("()=>Promise.all([...'XABCG'].map(z=>V.charge(z))).then(()=>1)")  # les étages se montent l'un après l'autre : il les faut tous
    taille = p.evaluer(OUTILS)
    assert taille == [W, H], f"taille de l'image : {taille}"
    return p


def lit(b: str, *forme: int, genre: str = "u1") -> np.ndarray:
    return np.frombuffer(base64.b64decode(b), genre).reshape(H, W, *forme)[::-1]


def releve(p: Page, point: str, cap: int) -> dict:
    """photo, 3D arrêtée, la même un tiers de diaphragme plus claire, et matière de chaque pixel"""
    a = math.radians(cap)
    p.evaluer(f"()=>{{V.tour360('{point}',true);return 1}}")
    for _ in range(1500):  # la version légère s'affiche d'abord : attendre la vraie
        if p.evaluer(f"()=>{{ACCORD.avance(12);return V.TR.vu=='{point}'&&V.TR.a>=1&&!V.TU.c.value.leger&&!(V.TU.m.value>0)}}"):
            break
        time.sleep(0.2)
    else:
        raise TimeoutError(f"{point} : la photo ne s'affiche pas")
    photo = p.evaluer(f"()=>ACCORD.photo({a},{-BAS})")
    vue, claire = p.evaluer(f"()=>{{V.quitte();ACCORD.avance(20);return ACCORD.vue({a},{-BAS},{PAS})}}")
    m, noms = p.evaluer("()=>ACCORD.matieres()")
    return dict(photo=lit(photo, 3), vue=lit(vue, 3), claire=lit(claire, 3), m=lit(m, genre="<u2"), noms=noms)


def detail(a: np.ndarray) -> np.ndarray:
    """petits contrastes d'une image (trame, relief, joints), en part de la clarté autour"""
    l = np.log(np.where((x := a / 255) <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4) @ np.array((0.2126, 0.7152, 0.0722), "f4") + 0.004).astype("f4")
    return l - cv2.GaussianBlur(l, (0, 0), 3)


def compare(q: dict) -> tuple:
    """écart moyen de la vue, en niveaux ; par matière : points, écart moyen, biais, facteur qui annulerait ce biais, petits contrastes de la 3D et de la photo"""
    P, V, C = (q[k].astype("f4") for k in ("photo", "vue", "claire"))
    m, noyau = q["m"].astype("f4"), np.ones((7, 7), "u1")
    dedans = cv2.dilate(m, noyau) == cv2.erode(m, noyau)  # loin des contours, où la photo et la 3D ne tombent pas au même point
    franc = dedans & (P.max(2) < 248) & (C.max(2) < 248)  # un blanc brûlé ne dit plus rien de la clarté
    dV, dP, coeur = detail(V), detail(P), cv2.erode(dedans.astype("u1"), noyau) > 0
    T = {}
    for i in np.unique(q["m"][dedans]):
        s = dedans & (q["m"] == i)
        t = s & franc
        if i == 0 or s.sum() < 150:
            continue
        d, pente = (float((P - V)[t].mean()), float((C - V)[t].mean())) if t.sum() > 80 else (0.0, 0.0)
        f = 2 ** (PAS * float(np.clip(d / pente, -2, 2))) if pente > 0.5 else None
        c = coeur & t
        T[q["noms"][i]] = (int(s.sum()), float(np.abs(V - P)[s].mean()), float((V - P)[s].mean()), f, *((float(dV[c].std()), float(dP[c].std())) if c.sum() > 400 else (0.0, 0.0)))
    return float(np.abs(V - P).mean()), T


def facteurs(R: dict, deja: dict, mats: dict) -> tuple:
    """un facteur par matière, d'accord entre les vues : clarté de la couleur, ou force des reflets d'une matière sombre ; et ce qui n'a pas pu être réglé, avec la raison"""
    A, reste = dict(matieres=dict(deja.get("matieres", {})), reflets=dict(deja.get("reflets", {}))), {}
    for m in sorted({m for _, T in R.values() for m in T}):
        L = [T[m] for _, T in R.values() if m in T and T[m][3]]
        if sum(a[0] for a in L) < PIXELS or m not in mats:
            continue
        w, l = np.array([a[0] for a in L], "f8"), np.log([a[3] for a in L])
        moy = float(np.average(l, weights=w))
        ecart = float(np.sqrt(np.average((l - moy) ** 2, weights=w)))
        sombre = float(np.dot(mats[m]["col"], (0.2126, 0.7152, 0.0722))) < SOMBRE and not mats[m]["metal"] > 0.5
        G, bornes = (A["reflets"], REFLETS) if sombre else (A["matieres"], BORNES)
        f = G.get(m, 1.0) * math.exp(moy)
        if mats[m].get("emit"):
            motif = "lampe"
        elif ecart > DISPERSION * (2 if sombre else 1):  # un reflet varie davantage d'une vue à l'autre
            motif = "les vues ne sont pas d'accord"
        elif not bornes[0] <= f <= bornes[1]:
            motif = "écart trop grand, revoir la matière"
        else:
            G.pop(m, None)
            if abs(math.log(f)) > 0.02:
                G[m] = round(f, 3)
            continue
        if abs(moy) > 0.05:
            reste[m] = (round(math.exp(moy), 2), ecart, motif)
    return A, reste


def planche(L: list, f: str) -> None:
    """photo, 3D et écart, une ligne par vue"""
    clair = lambda a: cv2.GaussianBlur(np.where((x := a.astype("f4") / 255) <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).mean(2), (0, 0), 1.5)
    I = Image.new("RGB", (3 * 484, len(L) * 274), (255, 255, 255))
    for i, (nom, q, e) in enumerate(L):
        t = np.clip(np.log2((clair(q["vue"]) + 0.004) / (clair(q["photo"]) + 0.004)) / 0.7, -1, 1)[..., None]
        g = q["vue"].mean(2, keepdims=True) * 0.35 + 90
        d = np.where(t > 0, g * (1 - t) + np.array((235, 30, 20)) * t, g * (1 + t) - np.array((20, 70, 235)) * t)
        for j, a in enumerate((q["photo"], q["vue"], d)):
            I.paste(Image.fromarray(np.clip(a, 0, 255).astype("u1")).resize((480, 270), Image.LANCZOS), (j * 484, i * 274))
        ImageDraw.Draw(I).text((6, i * 274 + 4), f"{nom}  {e:.1f}", fill=(255, 230, 90), stroke_width=2, stroke_fill=(0, 0, 0))
    I.save(f, quality=90)
    print("planche :", f)


def passage(site: str, vues: list, avant: dict, planche_: str = "") -> tuple:
    """relève et compare toutes les vues ; rend les écarts, les facteurs qu'il faudrait et les erreurs de la page. Interrompu, il reprend où il en était"""
    b = open(site + "/maison.json", "rb").read()
    J, R, images, t0, erreurs = json.loads(b), {}, [], time.time(), []
    fait = RACINE + "/.cache/accord-" + hashlib.sha256(b + open(site + "/app.js", "rb").read()).hexdigest()[:12] + ".json"  # mêmes données, même programme
    connu = json.load(open(fait, encoding="utf-8")) if os.path.exists(fait) and not planche_ else {}
    for k, c in [q for q in vues if q[0] not in J["tours"]["points"]]:
        print("pas de photo :", k)
    vues = [q for q in vues if q[0] in J["tours"]["points"]]

    def note(nom: str, e: float, T: dict) -> None:
        R[nom] = (e, T)
        print(f"{nom:24s} écart {e:5.1f}" + (f"   au dernier réglage {avant['vues'][nom]:5.1f}" if nom in avant["vues"] else ""), f"  {time.time() - t0:.0f} s", flush=True)

    for k, c in vues:
        if f"{k}-{c}" in connu:
            note(f"{k}-{c}", *connu[f"{k}-{c}"])
    reste = [q for q in vues if "-".join(map(str, q)) not in R]
    if reste:
        with ouvre(site) as p:
            for k, c in reste:
                q = releve(p, k, int(c))
                nom, (e, T) = f"{k}-{c}", compare(q)
                note(nom, e, T)
                connu[nom] = e, T
                if planche_:
                    images.append((nom, q, e))
                erreurs = [e for e in p.erreurs if "favicon" not in e]
                if not erreurs:
                    os.makedirs(os.path.dirname(fait), exist_ok=True)
                    with open(fait, "w", encoding="utf-8") as f:
                        json.dump(connu, f)
    if erreurs:
        print("erreurs de la page :", *erreurs[:5], sep="\n  ")
    if images:
        planche(images, planche_)
    print(f"\nécart moyen {np.mean([e for e, _ in R.values()]):.1f} sur {len(R)} vues\n\nmatière, points, écart, biais (+ : 3D trop claire), petits contrastes (3D / photo : au-dessus de 1, trame ou relief trop marqués)")
    S = {}
    for _, T in R.values():
        for m, (n, e, b, _, v, p) in T.items():
            s = S.setdefault(m, np.zeros(6))
            s += (n, n * e, n * b, n * v, n * p, n * (p > 0))
    for m, (n, e, b, v, p, k) in sorted(S.items(), key=lambda s: -s[1][1])[:40]:
        print(f"  {m[:34]:34s}{int(n):9d}{e / n:7.1f}{b / n:+7.1f}" + (f"{v / p:9.2f}" if k and p / k > 0.02 else ""))
    A, non = facteurs(R, J.get("accord") or {}, J["mats"])
    for t, G in (("clarté", A["matieres"]), ("reflets", A["reflets"])):
        print(f"\n{t} :", ", ".join(f"{m} {f}" for m, f in G.items()) or "aucun facteur")
    for m, (f, e, motif) in non.items():
        print(f"  non réglé : {m}, il faudrait {f} (dispersion {100 * e:.0f} %) ; {motif}")
    return R, A, erreurs


def applique(site: str, A: dict) -> None:
    """met les facteurs dans le site assemblé : web.py ferait de même, sans rien d'autre à refaire"""
    f = site + "/maison.json"
    J = json.load(open(f, encoding="utf-8"))
    J["accord"] = A
    with open(f + ".neuf", "w", encoding="utf-8") as g:
        json.dump(J, g, separators=(",", ":"), ensure_ascii=False)
    os.replace(f + ".neuf", f)


def main() -> int:
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # arrêté de l'extérieur, il ferme quand même son navigateur
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("vues", nargs="*")
    a.add_argument("--regle", action="store_true")
    a.add_argument("--controle", action="store_true")
    a.add_argument("--planche", default="")
    a.add_argument("--site", default=RACINE + "/standalone/site")
    a.add_argument("--fichier", default=FICHIER)
    a = a.parse_args()
    avant = dict(matieres={}, reflets={}, vues={}) | (json.load(open(a.fichier, encoding="utf-8")) if os.path.exists(a.fichier) else {})
    vues = [tuple(v.rsplit("-", 1)) for v in a.vues] or [(k, c) for k, L in VUES.items() for c in L]
    if not a.regle:
        R, _, erreurs = passage(a.site, vues, avant, a.planche)
        pires = {k: (e, avant["vues"][k]) for k, (e, _) in R.items() if e > avant["vues"].get(k, 1e9) + TOLERANCE}
        for k, (e, v) in pires.items():
            print(f"REFUSÉ : {k} s'éloigne de sa photo, {v:.1f} -> {e:.1f}")
        return int(a.controle and bool(pires or erreurs))
    assert not a.vues, "le réglage se fait sur toutes les vues"
    for tour in (1, 2):  # la courbe de l'image n'est pas droite : le second passage finit le réglage et mesure ce qu'il donne
        print(f"---- passage {tour}")
        R, A, erreurs = passage(a.site, vues, avant, a.planche if tour == 2 else "")
        assert not erreurs, "la page signale des erreurs : rien n'est réglé"
        applique(a.site, A)
    with open(a.fichier, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(_doc="Écrit par pipeline/accord.py --regle. matieres : clarté de la couleur ; reflets : force des reflets des matières sombres ; vues : écart à la photo, en niveaux sur 255") | A | dict(vues={k: round(e, 1) for k, (e, _) in R.items()}), f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("réglage écrit :", a.fichier, "et", a.site)
    return 0


if __name__ == "__main__":
    sys.exit(main())
