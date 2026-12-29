"""Vues à 360 degrés en qualité d'image calculée : tout ce que l'on voit en tournant la tête, depuis les points de core/data/tours.json.

Usage : python pipeline/tours.py n2-salon n1-sejour … --scene .cache/maison.blend     (--cote 1536, --spp 18, --fils 4 ; sans nom : tous les points)
        python pipeline/tours.py n2-salon --redeveloppe                               retouche des couleurs seules, sans recalculer ; avec --remesure, l'exposition aussi ;
                                                                                      --ev 0.5 l'augmente d'un demi-diaphragme, paysage des fenêtres compris
        python pipeline/tours.py n2-salon --scene … --essai                           aperçu grossier, dans .cache/tours
        python pipeline/tours.py ext-terrasse --scene … --faces ouest                 un seul côté refait, quand un changement ne se voit que là (.cache/tours doit avoir gardé le calcul)
        python pipeline/tours.py --hiver --scene .cache/maison.blend                  les trois points du dehors sous la neige, dans core/lighting/tours/hiver
        python pipeline/tours.py n2-salon --soir --scene …                            à l'heure bleue, lampes allumées, dans core/lighting/tours/soir (lumière : MAISON_SOIR=1 bake.py) ;
                                                                                      avec --hiver en plus, sous la neige, dans core/lighting/tours/soir-hiver

La scène est celle de photos.py (--enregistre) : mêmes formes, mêmes matières, même lumière, même appareil, sans flou de profondeur.
- Six images carrées prises du même point, à hauteur d'œil de l'application : quatre à l'horizon, plafond et sol un peu moins fins. Chacune déborde sur ses
  voisines et s'y fond : le débruitage ne laisse pas de raccord visible.
- Exposition et balance suivent la direction du regard, plus doucement que dans l'application, où l'image entière change quand on tourne la tête.
- Fenêtres : le filtre posé sur les vitres suit lui aussi la direction (rampe()), le paysage garde partout la même retenue.
Sortie : core/lighting/tours/<point>.webp, les six faces d'une texture cubique WebGL (+x, -x, +y, -y, +z, -z, y vers le haut), six images bout à bout dans un même
fichier (cube360.py), teintes étalées (etale) : regardé seul, il montre la première, trop colorée ; l'application remet les teintes d'aplomb à l'affichage ;
<point>-p.webp, petite vue pour la liste ; tours.json, lieu, hauteur d'œil et réglages de l'appareil dans douze directions : l'application les reprend
pour la vue 3D autour de ce point. Valeurs linéaires dans .cache/tours pour --redeveloppe.
"""
import argparse
import json
import math
import os
import sys
import time

_p = argparse.ArgumentParser()
_p.add_argument("points", nargs="*")
_p.add_argument("--scene", default="")
_p.add_argument("--cote", type=int, default=1536)
_p.add_argument("--spp", type=int, default=18)
_p.add_argument("--fils", type=int, default=int(os.environ.get("MAISON_THREADS", 0)) or 4)
_p.add_argument("--essai", action="store_true")
_p.add_argument("--redeveloppe", action="store_true")
_p.add_argument("--remesure", action="store_true")
_p.add_argument("--ev", type=float, default=0.0)
_p.add_argument("--soir", action="store_true")
_p.add_argument("--hiver", action="store_true")
_p.add_argument("--faces", default="", help="nord, ouest, sud, est, haut, bas, séparées par des virgules : ces côtés seulement, le reste repris du dernier calcul avec ses réglages")
TOUR = _p.parse_args()
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
SCENE = TOUR.scene or RACINE + "/.cache/maison.blend"
os.environ["MAISON_SOIR"], os.environ["MAISON_HIVER"] = str(int(TOUR.soir)), str(int(TOUR.hiver))
sys.argv = ["photos.py", "--fils", str(TOUR.fils)] + (["--redeveloppe", "--enregistre", SCENE] if TOUR.redeveloppe else ["--scene", SCENE])
sys.path.insert(0, RACINE + "/pipeline")
from photos import *  # noqa: E402,F403

import cube360  # noqa: E402
import cv2  # noqa: E402

_s = "soir-hiver/" if TOUR.soir and TOUR.hiver else "soir/" * TOUR.soir + "hiver/" * TOUR.hiver
BRUT, SORTIE = RACINE + "/.cache/tours/" + _s, RACINE + ("/.cache/tours/" + _s + "essai/" if TOUR.essai else "/core/lighting/tours/" + _s)
POINTS = {q["id"]: q for q in json.load(open(RACINE + "/core/data/tours.json", encoding="utf-8"))["points"]}
FACES = dict(nord=(90, 0, 0), ouest=(90, 0, 90), sud=(90, 0, 180), est=(90, 0, 270), haut=(180, 0, 0), bas=(0, 0, 0))  # orientation de l'appareil, en degrés
BORD = 3 / 128  # débord de chaque face sur ses voisines, part du côté
ETALE = 3.0  # force de l'étalement des teintes (etale), écrite à la fin de chaque fichier : l'application l'y lit
VARIATION = 0.6  # part gardée des écarts d'exposition entre deux directions


def axes(face: str) -> np.ndarray:
    """droite, haut et arrière de l'appareil, en colonnes, dans le repère de la maison"""
    a, _, c = (math.radians(v) for v in FACES[face])
    return np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def rampe(valeurs: np.ndarray | None) -> None:
    """filtre des vitres selon la direction du regard : 32 valeurs, du sud au sud en passant par l'est, le nord et l'ouest ; None : filtre() reprend la main"""
    for nom, noeud, c, f in (("vitre-claire", "filtre", (0.96, 0.975, 0.965), lambda k: k), ("baie-ouverte", "filtre", (1, 1, 1), lambda k: k), ("vitre-givree-soleil", "givre-a", (0.92, 0.95, 0.95), givre), ("vitre-givree-soleil", "givre-b", (0.85, 0.89, 0.89), givre)):
        nt = bpy.data.materials[nom].node_tree
        e = nt.nodes[noeud].inputs[0]
        for l in list(e.links):
            nt.links.remove(l)
        if valeurs is None:
            continue
        r = nt.nodes.get("rampe-" + noeud)
        if r is None:
            n = lambda t: nt.nodes.new("ShaderNode" + t)
            geo, xyz, oppose, angle, cadre, r = n("NewGeometry"), n("SeparateXYZ"), n("Math"), n("Math"), n("MapRange"), n("ValToRGB")
            r.name, oppose.operation, oppose.inputs[1].default_value, angle.operation = "rampe-" + noeud, "MULTIPLY", -1, "ARCTAN2"
            cadre.inputs["From Min"].default_value, cadre.inputs["From Max"].default_value = -math.pi, math.pi
            for a, b in ((geo.outputs["Incoming"], xyz.inputs[0]), (xyz.outputs["Y"], oppose.inputs[0]), (xyz.outputs["X"], angle.inputs[0]), (oppose.outputs[0], angle.inputs[1]), (angle.outputs[0], cadre.inputs["Value"]), (cadre.outputs[0], r.inputs[0])):
                nt.links.new(a, b)
            while len(r.color_ramp.elements) < 32:
                r.color_ramp.elements.new(0.5)
        for i, (p, k) in enumerate(zip(r.color_ramp.elements, valeurs)):
            p.position = i / 31
        for p, k in zip(r.color_ramp.elements, valeurs):
            p.color = (*(f(float(k)) * v for v in c), 1)
        nt.links.new(r.outputs[0], e)


def adoucit(T: list) -> np.ndarray:
    """réglages de douze directions -> tous les degrés, du nord en tournant vers l'ouest : lissés, écarts réduits à VARIATION ; exposition, rouge, vert, bleu"""
    a = np.array(T, float)
    a = 0.25 * np.roll(a, 1, 0) + 0.5 * a + 0.25 * np.roll(a, -1, 0)
    m = a.mean(0)
    f = np.fft.rfft(m + (a - m) * VARIATION, axis=0)
    f[-1] /= 2
    return np.fft.irfft(np.concatenate([f, np.zeros((181 - len(f), 4))]), 360, axis=0) * 30


def reglage(R: np.ndarray, d: np.ndarray) -> np.ndarray:
    """gain des trois couleurs dans les directions d (repère de la maison) ; au zénith et au nadir, la moyenne du tour"""
    R, d = R.astype("f4"), (d / np.linalg.norm(d, axis=-1, keepdims=True)).astype("f4")
    a = np.degrees(np.arctan2(-d[..., 0], d[..., 1])) % 360
    i = a.astype(int) % 360
    v = R[i] + (R[(i + 1) % 360] - R[i]) * (a - np.floor(a))[..., None]
    m = R.mean(0)
    v = m + (v - m) * np.sqrt(np.hypot(d[..., 0], d[..., 1]))[..., None]
    return (v[..., 1:] * 2 ** v[..., :1]).astype("f4")


def grille(n: int, k: float = 1.0) -> tuple:
    """abscisse et ordonnée (vers le haut) des points d'une image carrée de n points, entre -k et k"""
    t = ((np.arange(n) + 0.5) / n * 2 - 1) * k
    return np.meshgrid(t, -t)


def prend_tour(nom: str, cote: int, spp: int, ancien: dict | None = None) -> dict:
    """six images linéaires, exposition du tour et hauteur de l'œil ; ancien : tour déjà calculé, dont on ne refait que les côtés de --faces, aux mêmes réglages"""
    q = POINTS[nom]
    (x, y), z, dehors = q["lieu"], q["zone"], q["zone"] == "X"
    h0 = max((r[8] for r in ROOMS if r[0] == "X" and r[2] <= x <= r[4] and r[3] <= y <= r[5]), default=0) if dehors else 0
    rampe(None)
    neutralise(z, x, y)
    R = adoucit(directions(*tour_d_horizon(x, y, z, h0, dehors), dehors)) + [retenue(z, x, y), 0, 0, 0]
    if ancien:
        R = ancien["reglages"]
    if dehors:
        filtre(1.0)
    else:
        D = np.interp(np.arange(360) / 30, np.arange(13), [*DEHORS, DEHORS[0]])
        f = np.minimum(1, D / 2 ** R[:, 0])
        rampe(f[np.round(np.linspace(180, 540, 32)).astype(int) % 360])  # Incoming va du mur vers l'œil : ARCTAN2(x, -y) donne l'angle du regard, de -180 à 180 degrés
    o = appareil((x, y, h0), (x, y + 3, h0), dict(oeil=1.62, champ=70, bas=0), z, dehors)
    o.data.dof.use_dof = False
    L = {f: ancien[f] for f in FACES} if ancien else {}
    for f in TOUR.faces.split(",") if ancien else FACES:
        n = cote if f not in ("haut", "bas") else cote * 2 // 3
        s = n + 2 * round(n * BORD)
        o.data.lens = 12 * n / s
        o.rotation_euler = [math.radians(v) for v in FACES[f]]
        t0 = time.time()
        L[f] = calcule(s, s, spp).astype("f2")
        print("  face", f, s, round(time.time() - t0), "s", flush=True)
    oeil = float(o.location.z)
    bpy.data.objects.remove(o)
    return dict(L, reglages=R, oeil=oeil, cote=cote)


def remesure(B: dict, z: str, x: float, y: float) -> np.ndarray:
    """réglages retrouvés d'après les six images, quand les règles de exposition() ont changé"""
    lon, lat = np.meshgrid(((np.arange(720) + 0.5) / 720 * 2 - 1) * np.pi, (0.5 - (np.arange(144) + 0.5) / 144) * 2 * np.pi / 5)
    a = assemble({f: B[f].astype("f4") for f in FACES}, np.stack([np.sin(lon) * np.cos(lat), np.cos(lon) * np.cos(lat), np.sin(lat)], -1))
    neutralise(z, x, y)
    return adoucit(directions(a, np.zeros_like(a), z == "X")) + [retenue(z, x, y), 0, 0, 0]


def soleil(faces: dict, dirs: dict) -> None:
    """le soleil et son éblouissement, ajoutés aux valeurs linéaires d'une vue du dehors : le panorama, en 8 bits, n'en garde qu'une pastille moins claire qu'un mur blanc.
    Il ne brille que là où l'on voit le ciel ; s'il n'est pas caché, un voile léger s'étend sur toute l'image, comme dans un objectif"""
    G = {f: np.arccos(np.clip(d @ SOLEIL / np.linalg.norm(d, axis=-1) / np.linalg.norm(SOLEIL), -1, 1)).astype("f4") for f, d in dirs.items()}
    ciel = {f: np.clip((faces[f] @ np.array([0.2126, 0.7152, 0.0722], "f4") - 0.8) / 0.5, 0, 1) for f in faces}
    pres = np.concatenate([ciel[f][G[f] < 0.012] for f in faces])
    vu = float(pres.mean()) if len(pres) else 0.0
    for f, g in G.items():
        e = (40 * np.exp(-((g / 0.013) ** 2)) + 16 * np.exp(-g / 0.020) + 1.0 * np.exp(-g / 0.09)) * ciel[f] + vu * (0.55 * np.exp(-g / 0.10) + 0.20 * np.exp(-g / 0.35))
        faces[f] = faces[f] + e[..., None] * np.array([1.0, 0.95, 0.86], "f4")


def developpe_tour(B: dict, dehors: bool = False) -> tuple:
    """faces prêtes à afficher, avec leur débord : exposition selon la direction, halo des fenêtres, courbe, netteté"""
    R, faces, dirs = B["reglages"], {}, {}
    for f in FACES:
        a = B[f].astype("f4")
        s = a.shape[0]
        n = round(s / (1 + 2 * BORD))
        u, v = grille(s, s / n)
        faces[f], dirs[f] = np.maximum(a, 0), (np.stack([u, v, -np.ones_like(u)], -1) @ axes(f).T).astype("f4")  # simple précision : deux fois moins de mémoire, la scène est encore là
    if dehors:
        soleil(faces, dirs)
    for f, d in dirs.items():
        faces[f] = faces[f] * reglage(R, d)
    W = 2048  # halo : flou de trois largeurs, sur tout l'horizon à la fois
    lon, lat = np.meshgrid((np.arange(W) + 0.5) / W * 2 * np.pi - np.pi, np.pi / 2 - (np.arange(W // 2) + 0.5) / (W // 2) * np.pi)
    clair = np.minimum(np.maximum(assemble(faces, np.stack([np.sin(lon) * np.cos(lat), np.cos(lon) * np.cos(lat), np.sin(lat)], -1)) - ECLAT, 0), 6)
    large = np.concatenate([clair[:, -W // 4 :], clair, clair[:, : W // 4]], 1)
    halo = sum(cv2.GaussianBlur(large, (0, 0), W / (2 * np.pi) * e) * q for e, q in ((0.0079, 0.10), (0.0276, 0.05), (0.0887, 0.030))) * (0.35 if TOUR.hiver and not TOUR.soir else 1)  # la neige, claire partout, voilerait toute l'image
    for f, d in dirs.items():
        d = d / np.linalg.norm(d, axis=-1, keepdims=True)
        u = ((np.arctan2(d[..., 0], d[..., 1]) + np.pi) / (2 * np.pi) * W + W // 4 - 0.5).astype("f4")
        v = ((0.5 - np.arcsin(np.clip(d[..., 2], -1, 1)) / np.pi) * (W // 2) - 0.5).astype("f4")
        s = courbe(faces[f] + cv2.remap(halo, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        faces[f] = (s + (s - cv2.GaussianBlur(s, (0, 0), 1.0)) * NETTETE).clip(0, 1).astype("f4")
    return faces


def sans_grain(B: dict, q: dict) -> None:
    """vitres du soir : elles reflètent la pièce éclairée par-dessus un dehors presque noir. Le débruitage se guide sur ce dehors et laisse un grain dans les reflets ;
    chaque point y devient la moyenne des voisins qui lui ressemblent. Sur les vitres seulement, et sur les valeurs vues à l'écran (racine 2,2), en 16 bits"""
    J, (x, y), z = json.load(open(RACINE + "/core/data/building.json", encoding="utf-8")), q["lieu"], float(B["oeil"])
    fond = {"sud": (1, 0.2), "nord": (1, J["enveloppe"]["profondeur"] - 0.2), "ouest": (0, 0.2), "est": (0, J["enveloppe"]["largeur"] - 0.2)}  # plan des vitres : axe, position
    L = [o for o in J["ouvertures"].values() if o["niveau"] == {"A": "n1", "B": "n2", "C": "combles", "G": "rdc"}[q["zone"]]]
    g = 2 ** float(B["reglages"][:, 0].mean())
    for f in FACES:
        s = B[f].shape[0]
        u, v = grille(s, 1 + 2 * BORD)
        d = (np.stack([u, v, -np.ones_like(u)], -1) @ axes(f).T).astype("f4")
        for o in L:
            i, p = fond[o["mur"]]
            t = (p - (x, y)[i]) / np.where(abs(d[..., i]) < 1e-6, 1e-6, d[..., i])
            a, b, bas, haut = o["rect"]
            le_long = (x, y)[1 - i] + t * d[..., 1 - i]
            M = ((t > 0) & (le_long > a) & (le_long < b) & (z + t * d[..., 2] > bas) & (z + t * d[..., 2] < haut)).astype("u1")
            if M.sum() < 400:
                continue
            X, Y, w, h = cv2.boundingRect(M)
            c = np.s_[max(0, Y - 24) : Y + h + 24, max(0, X - 24) : X + w + 24]
            e = np.clip(B[f][c].astype("f4") * g, 0, 4)
            e = cv2.fastNlMeansDenoising((np.ascontiguousarray(e ** (1 / 2.2)) / 2 * 65535 + 0.5).clip(0, 65535).astype("u2"), h=[0.035 / 2 * 65535], templateWindowSize=5, searchWindowSize=17, normType=cv2.NORM_L1)
            m = cv2.GaussianBlur(M[c].astype("f4"), (0, 0), 2)[..., None]
            B[f] = B[f].copy()
            B[f][c] = B[f][c] * (1 - m) + (e.astype("f4") / 65535 * 2) ** 2.2 / g * m


def assemble(faces: dict, d: np.ndarray) -> np.ndarray:
    """couleur dans les directions d, faces voisines fondues l'une dans l'autre sur leur débord"""
    som, poids = np.zeros((*d.shape[:-1], 3), "f4"), np.zeros(d.shape[:-1], "f4")
    for f, a in faces.items():
        c = d @ axes(f).astype(d.dtype)
        s = a.shape[0]
        k = s / round(s / (1 + 2 * BORD))
        dev = np.maximum(-c[..., 2], 1e-6)
        u, v = c[..., 0] / dev, c[..., 1] / dev
        w = np.clip((k - np.maximum(abs(u), abs(v))) / (2 * (k - 1)), 0, 1) * (c[..., 2] < 0)
        if not (w > 0).any():
            continue
        w = (w * w * (3 - 2 * w)).astype("f4")
        som += cv2.remap(a, ((u / k * 0.5 + 0.5) * s - 0.5).astype("f4"), ((0.5 - v / k * 0.5) * s - 0.5).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * w[..., None]
        poids += w
    return som / np.maximum(poids, 1e-6)[..., None]


def etale(p: np.ndarray) -> np.ndarray:
    """teintes faibles agrandies avant la compression : WebP les arrondit à l'unité, trop gros pour un mur blanc à peine rosé, d'où des taches roses et vertes.
    s : part du chemin entre le gris de même clarté et la couleur la plus vive que l'écran sache montrer, de 0 à 1. Près du gris elle prend quatre fois plus de
    place, près du bord aucune de plus : rien ne sort de la plage, la clarté ne bouge pas, et l'application fait l'inverse à l'affichage"""
    p = p.clip(0, 1)
    y = (p @ np.array([0.299, 0.587, 0.114], "f4"))[..., None]
    d = p - y
    s = np.maximum(d / (1.0001 - y), -d / (y + 0.0001)).max(-1, keepdims=True).clip(0, 1)
    return y + d * (1 + ETALE) / (1 + ETALE * s)


def cube(faces: dict, n: int) -> list:
    """les six faces d'une texture cubique WebGL, teintes étalées, en 8 bits ; axes de l'application : x est, y haut, z sud"""
    s, t = np.meshgrid((np.arange(n) + 0.5) / n * 2 - 1, (np.arange(n) + 0.5) / n * 2 - 1)
    un = np.ones_like(s)
    L = [(un, -t, -s), (-un, -t, s), (s, un, t), (s, -un, -t), (s, -t, un), (-s, -t, -un)]
    return [(etale(assemble(faces, np.stack([x, -z, y], -1).astype("f4"))) * 255 + 0.5).astype("uint8") for x, y, z in L]


def vue(faces: dict, vers: tuple, w: int, h: int, champ: float = 60, bas: float = 0.0) -> np.ndarray:
    """vue ordinaire tirée du tour, champ vertical en degrés, tournée vers l'angle « vers » (0 au nord, vers l'ouest) et penchée de « bas » degrés"""
    f = math.tan(math.radians(champ / 2))
    x, z = np.meshgrid(((np.arange(w) + 0.5) / w * 2 - 1) * f * w / h, (1 - (np.arange(h) + 0.5) / h * 2) * f)
    y, (a, b) = np.ones_like(x), (math.radians(vers), math.radians(bas))
    y, z = y * math.cos(b) + z * math.sin(b), z * math.cos(b) - y * math.sin(b)
    return assemble(faces, np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z], -1))


def ecrit(img: np.ndarray, f: str, q: int) -> None:
    """image à peine grenée, contre les paliers dans les murs unis. Les faces d'un cube, elles, partent telles quelles : la compression mangerait ce grain, l'application
    en ajoute un"""
    g = np.random.default_rng(5).normal(0, 0.0035, img.shape[:2]).astype("f4")[..., None]
    Image.fromarray(((img + g).clip(0, 1) * 255 + 0.5).astype("uint8")).save(f, quality=q, method=6)


if __name__ == "__main__":
    os.makedirs(BRUT + "essai", exist_ok=True)
    os.makedirs(SORTIE, exist_ok=True)
    noms = TOUR.points or [n for n, q in POINTS.items() if q["zone"] == "X" or not TOUR.hiver]
    brut = BRUT + ("essai/" if TOUR.essai else "")
    if not TOUR.redeveloppe:
        from raccourci import raccourci

        if TOUR.hiver:
            met_l_hiver()
        else:
            lointain_a_jour(SCENE)
        raccourci({k: None if TOUR.hiver and k == "neige" else v.get("moy") for k, v in MAT.items()})
        if TOUR.soir:
            met_le_soir()
        sans_coupes()
        rebonds_simples()
        for t in TAPIS if not TOUR.essai else ():
            if any(POINTS[n]["zone"] == t[0] for n in noms):
                poils(*t[1:])
    for nom in noms:
        t0, q = time.time(), POINTS[nom]
        if not TOUR.redeveloppe:
            ancien = dict(np.load(brut + nom + ".npz")) if TOUR.faces else None
            if nom == noms[-1]:
                allege(q["zone"], *q["lieu"])
            B = prend_tour(nom, int(ancien["cote"]) if ancien else 384 if TOUR.essai else TOUR.cote, 12 if TOUR.essai else TOUR.spp, ancien)
            np.savez(brut + nom + ".npz", **B)
        B = dict(np.load(brut + nom + ".npz"))
        if TOUR.remesure:
            B["reglages"] = remesure(B, q["zone"], *q["lieu"])
        B["reglages"] = B["reglages"] + np.array([TOUR.ev, 0, 0, 0])  # noté dans tours.json avec le reste : la vue 3D autour de ce point suit
        if TOUR.soir and q["zone"] != "X":
            sans_grain(B, q)
        F = developpe_tour(B, q["zone"] == "X" and not TOUR.soir)
        ko = cube360.ecrit(cube(F, int(B["cote"])), SORTIE + nom + ".webp", ETALE, 85)
        (x, y), (u, v, *h) = q["lieu"], q["vers"]
        bas = math.degrees(math.atan2(1.62 - h[0], math.hypot(u - x, v - y))) if h else 8  # même regard qu'à l'arrivée dans l'application (penche(), app.js)
        ecrit(vue(F, math.degrees(math.atan2(x - u, v - y)), 400, 225, 62, bas), SORTIE + nom + "-p.webp", 80)
        f = SORTIE + "tours.json"
        J = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
        J[nom] = [x, y, round(float(B["oeil"]), 3), B["reglages"][::30].round(3).tolist()]
        with open(f + ".neuf", "w", encoding="utf-8") as h:
            h.write("{\n" + ",\n".join(f'  "{a}": {json.dumps(b)}' for a, b in sorted(J.items())) + "\n}\n")
        os.replace(f + ".neuf", f)
        print("TOUR", nom, round(time.time() - t0), "s", ko, "Ko, exposition", B["reglages"][::60, 0].round(2).tolist(), flush=True)
