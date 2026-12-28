"""Vues à 360 degrés en qualité d'image calculée : tout ce que l'on voit en tournant la tête, depuis les points de core/data/tours.json.

Usage : python pipeline/tours.py n2-salon n1-sejour … --scene .cache/maison.blend     (--cote 1536, --spp 18, --fils 4 ; sans nom : tous les points)
        python pipeline/tours.py n2-salon --redeveloppe                               retouche des couleurs seules, sans recalculer
        python pipeline/tours.py n2-salon --scene … --essai                           aperçu grossier, dans .cache/tours

La scène est celle de photos.py (--enregistre) : mêmes formes, mêmes matières, même lumière, même appareil, sans flou de profondeur.
- Six images carrées prises du même point, à hauteur d'œil de l'application : quatre à l'horizon, plafond et sol un peu moins fins. Chacune déborde sur ses
  voisines et s'y fond : le débruitage ne laisse pas de raccord visible.
- Exposition et balance suivent la direction du regard, plus doucement que dans l'application, où l'image entière change quand on tourne la tête.
- Fenêtres : le filtre posé sur les vitres suit lui aussi la direction (rampe()), le paysage garde partout la même retenue.
Sortie : core/lighting/tours/<point>.webp, les six faces d'une texture cubique WebGL l'une sous l'autre (+x, -x, +y, -y, +z, -z, y vers le haut) ;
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
TOUR = _p.parse_args()
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
SCENE = TOUR.scene or RACINE + "/.cache/maison.blend"
sys.argv = ["photos.py", "--fils", str(TOUR.fils)] + (["--redeveloppe", "--enregistre", SCENE] if TOUR.redeveloppe else ["--scene", SCENE])
sys.path.insert(0, RACINE + "/pipeline")
from photos import *  # noqa: E402,F403

import cv2  # noqa: E402

BRUT, SORTIE = RACINE + "/.cache/tours/", RACINE + ("/.cache/tours/essai/" if TOUR.essai else "/core/lighting/tours/")
POINTS = {q["id"]: q for q in json.load(open(RACINE + "/core/data/tours.json", encoding="utf-8"))["points"]}
FACES = dict(nord=(90, 0, 0), ouest=(90, 0, 90), sud=(90, 0, 180), est=(90, 0, 270), haut=(180, 0, 0), bas=(0, 0, 0))  # orientation de l'appareil, en degrés
BORD = 3 / 128  # débord de chaque face sur ses voisines, part du côté
VARIATION = 0.6  # part gardée des écarts d'exposition entre deux directions


def axes(face: str) -> np.ndarray:
    """droite, haut et arrière de l'appareil, en colonnes, dans le repère de la maison"""
    a, _, c = (math.radians(v) for v in FACES[face])
    return np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def rampe(valeurs: np.ndarray | None) -> None:
    """filtre des vitres selon la direction du regard : 32 valeurs, du sud au sud en passant par l'est, le nord et l'ouest ; None : filtre() reprend la main"""
    for nom, noeud, c, f in (("vitre-claire", "filtre", (0.96, 0.975, 0.965), lambda k: k), ("baie-ouverte", "filtre", (1, 1, 1), lambda k: k), ("vitre-givree-soleil", "givre-a", (0.92, 0.95, 0.95), lambda k: 0.45 * k), ("vitre-givree-soleil", "givre-b", (0.85, 0.89, 0.89), lambda k: 0.45 * k)):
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
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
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


def prend_tour(nom: str, cote: int, spp: int) -> dict:
    """six images linéaires, exposition du tour et hauteur de l'œil"""
    q = POINTS[nom]
    (x, y), z, dehors = q["lieu"], q["zone"], q["zone"] == "X"
    h0 = max((r[8] for r in ROOMS if r[0] == "X" and r[2] <= x <= r[4] and r[3] <= y <= r[5]), default=0) if dehors else 0
    rampe(None)
    R = adoucit(directions(*tour_d_horizon(x, y, z, h0, dehors), dehors))
    if dehors:
        filtre(1.0)
    else:
        D = np.interp(np.arange(360) / 30, np.arange(13), [*DEHORS, DEHORS[0]])
        f = np.minimum(1, D / 2 ** R[:, 0])
        rampe(f[np.round(np.linspace(180, 540, 32)).astype(int) % 360])  # Incoming va du mur vers l'œil : ARCTAN2(x, -y) donne l'angle du regard, de -180 à 180 degrés
    o = appareil((x, y, h0), (x, y + 3, h0), dict(oeil=1.62, champ=70, bas=0), z, dehors)
    o.data.dof.use_dof = False
    L = {}
    for f in FACES:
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


def developpe_tour(B: dict) -> tuple:
    """faces prêtes à afficher, avec leur débord : exposition selon la direction, halo des fenêtres, courbe, netteté"""
    R, faces, dirs = B["reglages"], {}, {}
    for f in FACES:
        a = B[f].astype("f4")
        s = a.shape[0]
        n = round(s / (1 + 2 * BORD))
        u, v = grille(s, s / n)
        d = np.stack([u, v, -np.ones_like(u)], -1) @ axes(f).T
        faces[f], dirs[f] = np.maximum(a, 0) * reglage(R, d), d
    W = 2048  # halo : flou de trois largeurs, sur tout l'horizon à la fois
    lon, lat = np.meshgrid((np.arange(W) + 0.5) / W * 2 * np.pi - np.pi, np.pi / 2 - (np.arange(W // 2) + 0.5) / (W // 2) * np.pi)
    clair = np.minimum(np.maximum(assemble(faces, np.stack([np.sin(lon) * np.cos(lat), np.cos(lon) * np.cos(lat), np.sin(lat)], -1)) - 1.6, 0), 6)
    large = np.concatenate([clair[:, -W // 4 :], clair, clair[:, : W // 4]], 1)
    halo = sum(cv2.GaussianBlur(large, (0, 0), W / (2 * np.pi) * e) * q for e, q in ((0.0079, 0.10), (0.0276, 0.05), (0.0887, 0.030)))
    for f, d in dirs.items():
        d = d / np.linalg.norm(d, axis=-1, keepdims=True)
        u = ((np.arctan2(d[..., 0], d[..., 1]) + np.pi) / (2 * np.pi) * W + W // 4 - 0.5).astype("f4")
        v = ((0.5 - np.arcsin(np.clip(d[..., 2], -1, 1)) / np.pi) * (W // 2) - 0.5).astype("f4")
        s = courbe(faces[f] + cv2.remap(halo, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        faces[f] = (s + (s - cv2.GaussianBlur(s, (0, 0), 1.0)) * NETTETE).clip(0, 1).astype("f4")
    return faces


def assemble(faces: dict, d: np.ndarray) -> np.ndarray:
    """couleur dans les directions d, faces voisines fondues l'une dans l'autre sur leur débord"""
    som, poids = np.zeros((*d.shape[:-1], 3), "f4"), np.zeros(d.shape[:-1], "f4")
    for f, a in faces.items():
        c = d @ axes(f)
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


def cube(faces: dict, n: int) -> np.ndarray:
    """six faces d'une texture cubique WebGL, l'une sous l'autre ; axes de l'application : x est, y haut, z sud"""
    t = (np.arange(n) + 0.5) / n * 2 - 1
    s, t = np.meshgrid(t, t)
    un = np.ones_like(s)
    L = [(un, -t, -s), (-un, -t, s), (s, un, t), (s, -un, -t), (s, -t, un), (-s, -t, -un)]
    return np.concatenate([assemble(faces, np.stack([x, -z, y], -1)) for x, y, z in L])


def vue(faces: dict, vers: tuple, w: int, h: int, champ: float = 60, bas: float = 0.0) -> np.ndarray:
    """vue ordinaire tirée du tour, champ vertical en degrés, tournée vers l'angle « vers » (0 au nord, vers l'ouest) et penchée de « bas » degrés"""
    f = math.tan(math.radians(champ / 2))
    x, z = np.meshgrid(((np.arange(w) + 0.5) / w * 2 - 1) * f * w / h, (1 - (np.arange(h) + 0.5) / h * 2) * f)
    y, (a, b) = np.ones_like(x), (math.radians(vers), math.radians(bas))
    y, z = y * math.cos(b) + z * math.sin(b), z * math.cos(b) - y * math.sin(b)
    return assemble(faces, np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z], -1))


def ecrit(img: np.ndarray, f: str, q: int) -> int:
    """image à peine grenée, contre les paliers dans les murs unis"""
    g = np.random.default_rng(5).normal(0, 0.0035, img.shape[:2]).astype("f4")[..., None]
    Image.fromarray(((img + g).clip(0, 1) * 255 + 0.5).astype("uint8")).save(f, quality=q, method=6)
    return os.path.getsize(f) // 1024


if __name__ == "__main__":
    os.makedirs(BRUT + "essai", exist_ok=True)
    os.makedirs(SORTIE, exist_ok=True)
    noms = TOUR.points or list(POINTS)
    brut = BRUT + ("essai/" if TOUR.essai else "")
    if not TOUR.redeveloppe:
        from raccourci import raccourci

        raccourci({k: v.get("moy") for k, v in MAT.items()})
        sans_coupes()
        rebonds_simples()
        for t in TAPIS if not TOUR.essai else ():
            if any(POINTS[n]["zone"] == t[0] for n in noms):
                poils(*t[1:])
    for nom in noms:
        t0, q = time.time(), POINTS[nom]
        if not TOUR.redeveloppe:
            B = prend_tour(nom, 384 if TOUR.essai else TOUR.cote, 12 if TOUR.essai else TOUR.spp)
            np.savez(brut + nom + ".npz", **B)
        B = np.load(brut + nom + ".npz")
        F = developpe_tour(B)
        ko = ecrit(cube(F, int(B["cote"])), SORTIE + nom + ".webp", 86)
        (x, y), (u, v) = q["lieu"], q["vers"]
        ecrit(vue(F, math.degrees(math.atan2(x - u, v - y)), 400, 225, 62, 6), SORTIE + nom + "-p.webp", 80)
        f = SORTIE + "tours.json"
        J = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
        J[nom] = [x, y, round(float(B["oeil"]), 3), B["reglages"][::30].round(3).tolist()]
        with open(f + ".neuf", "w", encoding="utf-8") as h:
            h.write("{\n" + ",\n".join(f'  "{a}": {json.dumps(b)}' for a, b in sorted(J.items())) + "\n}\n")
        os.replace(f + ".neuf", f)
        print("TOUR", nom, round(time.time() - t0), "s", ko, "Ko, exposition", B["reglages"][::60, 0].round(2).tolist(), flush=True)
