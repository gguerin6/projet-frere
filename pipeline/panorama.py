"""Panorama d'été et d'hiver vu de la maison, calculé par Cycles : relief, forêts d'arbres modélisés un par un, hameaux, routes.

Mêmes données et mêmes hypothèses que pipeline/paysage.py (qui en donne une version dessinée, sans Blender) : relief, forêts, bâtiments et routes de l'IGN ;
essences au pied près, fenêtres supposées. En été, la couleur du sol et les arbres isolés viennent de la photographie aérienne du dépôt (assets/ortho, IGN). Écrit assets/paysage/ete.jpg et hiver.jpg, fond de l'application et des images.
Usage : python pipeline/panorama.py [ete|hiver] [--large 9216] [--spp 48] [--essai] [--assemble] [--cadre 0.70,0.80,0.4,0.8] ; --essai : petite image dans .cache ;
--cadre : seulement une fenêtre de l'image (abscisses de gauche à droite, 0 = ouest, 0,25 = nord ; lignes de haut en bas), à pleine finesse ;
--assemble : reprend une image déjà calculée, sans la refaire, après un changement de brume, de ciel ou de développement.
La grande image se calcule par bandes, gardées dans .cache : un calcul interrompu reprend où il en était. 9 Go de mémoire au plus.
"""
import bpy  # avant tout le reste
import hashlib
import math
import os
import shutil
import sys
import time

import numpy as np

_args, sys.argv = sys.argv, ["paysage.py"]
from paysage import *  # noqa: E402,F403

import arbres as foret  # noqa: E402

sys.argv = _args
ESSAI = "--essai" in sys.argv
opt = lambda n, d: type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
LG = opt("--large", 2048 if ESSAI else 9216)
SPP = opt("--spp", 24 if ESSAI else 48)
BANDES, MARGE = 8, 48  # points de recouvrement, pour que le débruitage ne laisse pas de raccord
NEUVES = []  # bandes calculées depuis le démarrage
CADRE = [float(v) for v in opt("--cadre", "").split(",") if v]
HAUT_EL, BAS_EL = 50.0, -35.0  # bande calculée finement, degrés
VOISIN = 24.0  # plus près, rien : c'est la maquette
t0 = time.time()
rnd = np.random.default_rng(98)
dit = lambda *a: print(*a, round(time.time() - t0), "s", flush=True)


def maillage(nom: str, V: np.ndarray, F: np.ndarray, attributs: dict, matiere, lisse: bool = False):
    me = bpy.data.meshes.new(nom)
    k = F.shape[1]
    me.vertices.add(len(V)), me.vertices.foreach_set("co", V.astype("f4").ravel())
    me.loops.add(F.size), me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
    me.polygons.add(len(F)), me.polygons.foreach_set("loop_start", np.arange(0, F.size, k, dtype="i4"))
    if lisse:
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    for n, a in attributs.items():
        if a.shape[1] == 2:
            me.uv_layers.new(name=n).data.foreach_set("uv", a[F.ravel()].astype("f4").ravel() if len(a) == len(V) else a.astype("f4").ravel())
        else:
            me.attributes.new(n, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[a, np.ones(len(a))].astype("f4").ravel())
    me.update()
    me.materials.append(matiere)
    o = bpy.data.objects.new(nom, me)
    sc.collection.objects.link(o)
    return o


def plan_des_voies(demi: float, pas: float, iv: np.ndarray):
    """image vue de dessus : rouge = goudron, vert = terre ; bords adoucis"""
    import cv2

    m = np.stack([cv2.GaussianBlur((iv == k).astype("f4"), (0, 0), max(0.6, 0.35 / pas)) for k in (1, 2)], -1)
    n = len(iv)
    im = bpy.data.images.new(f"voies{demi:.0f}", n, n, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.concatenate([m, np.zeros((n, n, 1), "f4"), np.ones((n, n, 1), "f4")], -1).ravel())
    im.pack()
    return im


def matiere(nom: str, fenetres: bool = False, herbe: bool = False, voies: bool = False, hiver: bool = False):
    """couleur donnée point par point (attribut « c ») ; herbe : grain fin au premier plan ; voies : routes et chemins ; fenetres : trame de baies vitrées sur les murs"""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    N, K = nt.nodes.new, nt.links.new
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Roughness"].default_value, p.inputs["Specular IOR Level"].default_value = 0.95, 0.15
    a = N("ShaderNodeAttribute")
    a.attribute_name = "c"
    col = a.outputs["Color"]
    if herbe:
        g = N("ShaderNodeNewGeometry")
        tot = None
        for e, f in ((0.10, 0.20), (0.55, 0.16), (4.0, 0.22), (17.0, 0.30)):
            n = N("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = e, 5
            K(g.outputs["Position"], n.inputs["Vector"])
            mr = N("ShaderNodeMapRange")
            mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = 0.25, 0.75, 1 - f, 1 + f
            K(n.outputs[0], mr.inputs[0])
            if tot is None:
                tot = mr.outputs[0]
            else:
                q = N("ShaderNodeMath")
                q.operation = "MULTIPLY"
                K(tot, q.inputs[0]), K(mr.outputs[0], q.inputs[1])
                tot = q.outputs[0]
        v = N("ShaderNodeVectorMath")
        v.operation = "SCALE"
        K(col, v.inputs[0]), K(tot, v.inputs["Scale"])
        col = v.outputs[0]
        b = N("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 0.35, 0.05
        K(tot, b.inputs["Height"]), K(b.outputs[0], p.inputs["Normal"])
    if voies and hiver:  # la neige n'est jamais plane : vagues du vent, puis grain fin au premier plan ; hauteurs en mètres
        g, vent, tot = N("ShaderNodeNewGeometry"), N("ShaderNodeMapping"), None
        vent.inputs["Rotation"].default_value, vent.inputs["Scale"].default_value = (0, 0, 0.6), (1, 0.42, 1)
        K(g.outputs["Position"], vent.inputs[0])
        for e, h in ((0.08, 0.50), (0.35, 0.17), (1.5, 0.045), (8.0, 0.009)):
            n, q, t = N("ShaderNodeTexNoise"), N("ShaderNodeMath"), N("ShaderNodeMath")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = e, 2
            q.operation, q.inputs[1].default_value = "MULTIPLY", h
            K(vent.outputs[0], n.inputs["Vector"]), K(n.outputs[0], q.inputs[0])
            if tot is not None:
                K(tot, t.inputs[0]), K(q.outputs[0], t.inputs[1])
            tot = q.outputs[0] if tot is None else t.outputs[0]
        b = N("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = 1.0, 1.0
        K(tot, b.inputs["Height"]), K(b.outputs[0], p.inputs["Normal"])
    if voies:
        g = N("ShaderNodeNewGeometry")
        for (demi, pas, _, iv), couche in list(zip(CARTES, (0, 1)))[::-1]:
            mp, tx, sep = N("ShaderNodeMapping"), N("ShaderNodeTexImage"), N("ShaderNodeSeparateColor")
            mp.inputs["Scale"].default_value, mp.inputs["Location"].default_value = (1 / (2 * demi),) * 3, (0.5, 0.5, 0)
            tx.image, tx.extension = plan_des_voies(demi, pas, iv), "CLIP"
            K(g.outputs["Position"], mp.inputs[0]), K(mp.outputs[0], tx.inputs[0]), K(tx.outputs[0], sep.inputs[0])
            for i, c in enumerate(((0.120, 0.119, 0.122), (0.255, 0.205, 0.140)) if not hiver else ((0.36, 0.37, 0.39), (0.74, 0.76, 0.80))):
                m1 = N("ShaderNodeMixRGB")
                m1.inputs[2].default_value = (*c, 1)
                K(sep.outputs[i], m1.inputs[0]), K(col, m1.inputs[1])
                col = m1.outputs[0]
    if fenetres:
        uv = N("ShaderNodeUVMap")
        uv.uv_map = "f"
        x = N("ShaderNodeSeparateXYZ")
        K(uv.outputs[0], x.inputs[0])

        def op(o, u, w):
            q = N("ShaderNodeMath")
            q.operation = o
            for i, h in enumerate((u, w)):
                if hasattr(h, "links"):
                    K(h, q.inputs[i])
                else:
                    q.inputs[i].default_value = h
            return q.outputs[0]
        fu, fz = op("FRACT", x.outputs[0], 0), op("FRACT", x.outputs[1], 0)
        baie = op("MULTIPLY", op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", fu, 0.5), 0), 0.17), op("MULTIPLY", op("GREATER_THAN", fz, 0.34), op("LESS_THAN", fz, 0.80)))
        baie = op("MULTIPLY", baie, op("GREATER_THAN", x.outputs[1], 0.0))
        cadre = op("MULTIPLY", op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", fu, 0.5), 0), 0.215), op("MULTIPLY", op("GREATER_THAN", fz, 0.30), op("LESS_THAN", fz, 0.84)))
        m1, m2 = N("ShaderNodeMixRGB"), N("ShaderNodeMixRGB")
        m1.inputs[2].default_value, m2.inputs[2].default_value = (0.24, 0.15, 0.09, 1), (0.02, 0.028, 0.036, 1)
        K(cadre, m1.inputs[0]), K(col, m1.inputs[1]), K(baie, m2.inputs[0]), K(m1.outputs[0], m2.inputs[1])
        col = m2.outputs[0]
        r = N("ShaderNodeMapRange")
        r.inputs[3].default_value, r.inputs[4].default_value = 0.9, 0.12
        K(baie, r.inputs[0]), K(r.outputs[0], p.inputs["Roughness"])
    K(col, p.inputs["Base Color"])
    return m


def altitude(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """hauteur du sol dans le repère de la maquette, courbure de la terre comprise"""
    d = np.hypot(x - CX, y - CY)
    a = np.arctan2(y - CY, x - CX)
    z = relief(x, y, d, a, "z")[0]
    return z - SOL - d**2 * 0.87 / (2 * 6371000)


def lisse_masque(a: np.ndarray, m: np.ndarray, r: float) -> np.ndarray:
    """remplace les points masqués par la couleur moyenne de ce qui les entoure"""
    k = 1 - m.astype(f4)
    return np.where(m[..., None], cv2.GaussianBlur(a * k[..., None], (0, 0), r) / np.maximum(cv2.GaussianBlur(k, (0, 0), r), 1e-3)[..., None], a)


def photo(nom: str, demi: float, pas: float) -> np.ndarray:
    """photographie aérienne IGN du dépôt, ramenée dans le repère de la maison : couleur linéaire, sans le voile bleuté de l'air, réglée pour qu'une route soit grise, à 0,17 de clarté.
    Première ligne au nord"""
    import json

    J, G = json.load(open(R + f"/assets/ortho/{nom}.json")), json.load(open(R + "/core/data/building.json", encoding="utf-8"))["georeference"]
    u = np.arange(-demi, demi, pas) + pas / 2
    X, Y = np.meshgrid(u, -u)
    t, (ce, cn) = math.radians(G["rotation_deg"]), J["centre_l93"]
    e, n = G["origine_est"] + X * math.cos(t) - Y * math.sin(t), G["origine_nord"] + X * math.sin(t) + Y * math.cos(t)
    im, k = cv2.imread(R + f"/assets/ortho/{nom}.jpg")[..., ::-1], J["px"] / (2 * J["demi"])
    if pas * k > 1.5:
        im = cv2.GaussianBlur(im, (0, 0), pas * k / 2.4)
    a = cv2.remap(im, ((e - ce + J["demi"]) * k - 0.5).astype("f4"), ((cn + J["demi"] - n) * k - 0.5).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(f4) / 255
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return (np.maximum(a - C(0.017, 0.022, 0.030), 0.002) * C(0.405, 0.45, 0.505)).astype(f4)


def ombres(a: np.ndarray) -> np.ndarray:
    """ombres portées et feuillages sombres : bien plus foncés que ce qui les entoure à 20 m"""
    L_ = (np.sqrt(np.clip(a @ C(0.2126, 0.7152, 0.0722), 0, 1)) * 255).astype("u1")
    return L_ < cv2.medianBlur(L_, 41) * 0.74


PRES = []  # photographie à 1 m et ombres, jusqu'à 1120 m


def pres() -> tuple:
    if not PRES:
        a = photo("moyen", 1120, 1.0)
        PRES.extend((a, ombres(a)))
    return PRES


def sol_photo(x: np.ndarray, y: np.ndarray, gx: np.ndarray, gy: np.ndarray) -> np.ndarray:
    """couleur propre du sol en été : prés, chemins, éboulis tels qu'ils sont ; ombres effacées, pentes redressées (soleil de la photographie : est, 38 degrés)"""
    from scipy.ndimage import map_coordinates

    d = np.hypot(x - CX, y - CY)
    a, m = pres()
    a = lisse_masque(a, cv2.dilate(m.astype("u1"), np.ones((3, 3), "u1")) > 0, 9.0)
    lit = lambda im, demi, pas: np.stack([map_coordinates(im[..., k], [(demi - y) / pas - 0.5, (x + demi) / pas - 0.5], order=1, mode="nearest") for k in range(3)], -1).astype(f4)
    t = pente_douce(250, 700, d)[..., None]
    c = lit(a, 1120, 1.0) * (1 - t) + lit(cv2.GaussianBlur(a, (0, 0), 3.0), 1120, 1.0) * t
    t = pente_douce(900, 1080, d)[..., None]
    c = c * (1 - t) + lit(photo("loin", 11800, 8.0), 11800, 8.0) * t
    c = c / (0.35 + 0.65 * np.clip((1 - 1.28 * gx) / np.sqrt(1 + gx * gx + gy * gy), 0.25, 1.7))[..., None]
    Y = (c @ C(0.2126, 0.7152, 0.0722))[..., None]
    sec = np.clip((c[..., :1] / np.maximum(c[..., 1:2], 1e-4) - 0.79) / 0.22, 0, 1)  # 0 : herbe verte, 1 : terre, route, roche
    return np.clip(Y * C(0.65, 1.18, 0.27) * (1 - sec) + c * sec, 0.004, 0.6)


def isoles() -> tuple:
    """arbres isolés de la photographie, entre 115 m et 1,1 km : le soleil y est à l'est, chaque ombre finit au pied d'un arbre et sa longueur donne la hauteur.
    Les ombres des maisons et des bois, déjà dessinés, sont écartées"""
    m = pres()[1]
    out = []
    for i in range(0, len(m), 5):
        q = np.r_[0, m[i : i + 3].any(0).astype(int), 0]
        a, b = np.flatnonzero(np.diff(q) == 1), np.flatnonzero(np.diff(q) == -1)
        k = (b - a >= 5) & (b - a <= 32)
        out.append(np.c_[b[k] - 1120.0, np.full(k.sum(), 1120.0 - i - 1.5), (b - a)[k] * 0.68])
    x, y, h = np.concatenate(out).T
    r = np.random.default_rng(7).random((len(x), 4))
    x, y, h = x - 0.2 * h, y + (r[:, 0] - 0.5) * 3, h * (0.85 + 0.3 * r[:, 1])
    d, k = np.hypot(x - CX, y - CY), vegetation(x, y) & 7
    ok = (d > 118) & (d < 1100) & ((k == 0) | (k == 7))
    for u in range(-2, 17, 2):
        ok &= carte(x + u, y, np.hypot(x + u - CX, y - CY), 2) == 0
    ok &= carte(x, y, d, 3) == 0
    return x[ok], y[ok], h[ok], np.where(r[:, 2] < np.where(h > 8, 0.72, 0.35), 0, 3)[ok], d[ok], r[ok]


def terrain(hiver: bool) -> dict:
    """sol en anneaux de plus en plus larges ; rend aussi l'horizon, pour ne pas planter les arbres cachés"""
    na = 1200 if ESSAI else 3600
    rr = np.r_[np.linspace(1.0, 58, 24), np.geomspace(60, RAYONS[-1], 420 if ESSAI else 900)]
    a = np.arange(na) / na * 2 * np.pi
    R_, A_ = np.meshgrid(rr, a, indexing="ij")
    x, y = CX + R_ * np.cos(A_), CY + R_ * np.sin(A_)
    z = altitude(x, y)
    gx, gy = relief(x, y, R_, A_, "g")
    rug = pente_douce(0.45, 1.0, np.hypot(gx, gy)) * pente_douce(300, 1500, R_)
    z = z + ((br(x, y, 420) - 0.5) * 30 + (br(x, y, 110) - 0.5) * 12) * rug
    veg = vegetation(x, y)
    k = veg & 7
    foretloin = np.where(R_ < 11900, (k > 0) & (k < 7), (z + SOL < 1950 + 300 * (br(x, y, 900) - 0.5)) & (br(x + 700, y, 1300) + 0.25 * np.sign(gy) > 0.5)) & (R_ > 2600)
    q = dict(x=x, y=y, z=z + SOL, r=R_, gx=gx, gy=gy, veg=veg, voie=np.zeros(x.shape, np.int16))
    q = {n: (w.astype(f4) if w.dtype.kind == "f" else w) for n, w in q.items()}
    q["r"] = q["r"] + 300  # le grain fin de la version dessinée ne tient pas sur ce maillage : c'est la matière et l'herbe qui le donnent
    c = np.concatenate([sol_nu({n: w[i : i + 60] for n, w in q.items()}, hiver)[0] for i in range(0, len(rr), 60)])
    if not hiver:
        vu = (1 - pente_douce(11000, 11700, R_))[..., None]
        c = c * (1 - vu) + sol_photo(x, y, gx, gy) * vu
    c = np.where(foretloin[..., None], (0.018, 0.030, 0.012) if not hiver else (0.10, 0.11, 0.12), c)  # sous-bois sombre
    N = na
    i, j = np.meshgrid(np.arange(len(rr) - 1), np.arange(N), indexing="ij")
    F = np.stack([i * N + j, (i + 1) * N + j, (i + 1) * N + (j + 1) % N, i * N + (j + 1) % N], -1).reshape(-1, 4)
    maillage("terrain", np.stack([x, y, z], -1).reshape(-1, 3), F, {"c": c.reshape(-1, 3)}, matiere("terrain", herbe=not hiver, voies=True, hiver=hiver), True)
    dit("terrain", x.shape)
    return dict(rr=rr, na=na, H=np.maximum.accumulate((z - OEIL) / R_, 0))


def visibles(P: np.ndarray, h: np.ndarray, hz: dict) -> np.ndarray:
    """arbres dont la cime dépasse le relief qui les précède"""
    d = np.hypot(P[:, 0] - CX, P[:, 1] - CY)
    a = np.mod(np.arctan2(P[:, 1] - CY, P[:, 0] - CX), 2 * np.pi)
    i = np.clip(np.searchsorted(hz["rr"], d * 0.985) - 1, 0, len(hz["rr"]) - 1)
    j = np.round(a / (2 * np.pi) * hz["na"]).astype(int) % hz["na"]
    return (P[:, 2] + h - OEIL) / d > hz["H"][i, j] - 0.0006


def semis(hz: dict) -> list:
    """(x, y, z, hauteur, essence, distance) de tous les arbres visibles : mêmes pieds que le panorama dessiné jusqu'à 2,8 km, forêts plus loin"""
    out = []

    def lot(px, py, q, seuil, taille):
        c = vegetation(px, py)
        k = (c & 7).astype(int)
        d = np.hypot(px - CX, py - CY)
        T = TAILLE[k] * (0.55 + 0.7 * q[..., 2]) * taille
        m = (q[..., 3] < np.where(c > 7, 0.34, seuil)) & (T > 0) & (d > VOISIN)
        return px[m], py[m], T[m], k[m], d[m], q[m]
    n = int(2800 / MAILLE) + 1
    ci, cj = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing="ij")
    q = HASARD[ci & 511, cj & 511]
    L = [lot((ci + 0.15 + 0.7 * q[..., 0]) * MAILLE, (cj + 0.15 + 0.7 * q[..., 1]) * MAILLE, q, 0.93, 1.0)]
    L[0] = tuple(v[L[0][4] < 2800] for v in L[0])
    for r0, r1, pas, taille in ((2800, 6200, 10.0, 1.0), (6200, 12000, 17.0, 1.5)):
        n = int(r1 / pas) + 1
        for bloc in range(-n, n + 1, 200):
            ci, cj = np.meshgrid(np.arange(bloc, min(bloc + 200, n + 1)), np.arange(-n, n + 1), indexing="ij")
            q = rnd.random((*ci.shape, 4))
            x, y = (ci + q[..., 0]) * pas, (cj + q[..., 1]) * pas
            d = np.hypot(x - CX, y - CY)
            m = (d >= r0) & (d < r1)
            if m.any():
                L.append(lot(x[m], y[m], q[m], 0.96, taille))
    x, y, T, k, d, q = (np.concatenate([l[i] for l in L]) for i in range(6))
    z = np.concatenate([altitude(x[i : i + 200000], y[i : i + 200000]) for i in range(0, len(x), 200000)])
    P = np.stack([x, y, z - 0.15, T], 1)
    m = visibles(P, T, hz)
    b = np.zeros(len(P), bool)
    p = d < 1480
    b[p] = carte(x[p], y[p], d[p], 2) > 0
    m &= ~b
    P, k, d, q = P[m], k[m], d[m], q[m]
    x, y, T, ei, di, qi = isoles()
    Pi = np.stack([x, y, altitude(x, y) - 0.15, T], 1)
    m = visibles(Pi, T, hz)
    dit("arbres isolés", int(m.sum()), "sur", len(m))
    h = np.mod(q[:, 3] * 97.31, 1)  # essences mêlées : le code 5 est un mélange d'épicéas et de feuillus, le 6 de pins et de mélèzes
    e = np.select([k == 1, k == 2, k == 3, k == 4, k == 5], [np.where(h < 0.88, 0, 2), np.where(h < 0.90, 1, 0), np.where(h < 0.85, 2, 0), np.where(h < 0.9, 3, 0), np.where(h < 0.55, 0, 3)], np.where(h < 0.6, 2, 1))
    P, e, d, q = np.concatenate([P, Pi[m]]), np.concatenate([e, ei[m]]), np.concatenate([d, di[m]]), np.concatenate([q, qi[m]])
    dit("arbres visibles", len(P), {foret.ESSENCES[i]: int((e == i).sum()) for i in range(4)})
    return P, e, d, q


def plante_tout(P: np.ndarray, e: np.ndarray, d: np.ndarray, q: np.ndarray, hiver: bool) -> None:
    for i, nom in enumerate(foret.ESSENCES):
        for f, (a, b) in enumerate(((0, 330), (330, 1300), (1300, 1e9))):
            for g in range((2, 3, 3)[f]):
                m = (e == i) & (d >= a) & (d < b) & (np.floor(np.mod(q[:, 2] * 53.7, 1) * (2, 3, 3)[f]) == g)
                foret.plante(P[m], nom, 1 + g, f, sc.collection, False, rnd, hiver)


def prairie(hz: dict) -> None:
    """touffes d'herbe jusqu'à 420 m, hors des routes, des maisons et des bois"""
    for r0, r1, cote, dens, gros in ((44.0, 130.0, 4.0, 16, 1.0), (130.0, 420.0, 8.0, 7, 1.9)):
        n = int(r1 / cote) + 2
        i, j = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1), indexing="ij")
        x, y = CX + (i.ravel() + rnd.uniform(-0.15, 0.15, i.size)) * cote, CY + (j.ravel() + rnd.uniform(-0.15, 0.15, i.size)) * cote
        d = np.hypot(x - CX, y - CY)
        m = (d > r0) & (d < r1)
        x, y, d = x[m], y[m], d[m]
        libre = np.ones(len(x), bool)
        for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            u, v = x + a * cote * 0.55, y + b * cote * 0.55
            libre &= (carte(u, v, np.hypot(u - CX, v - CY), 2) == 0) & (carte(u, v, np.hypot(u - CX, v - CY), 3) == 0)
        k = vegetation(x, y)
        libre &= ~((k > 0) & (k < 7))
        x, y, d = x[libre], y[libre], d[libre]
        z = altitude(x, y)
        P = np.stack([x, y, z], 1)
        P = P[visibles(P, np.full(len(P), 1.5), hz)]
        e = 1.5
        N_ = np.stack([altitude(P[:, 0] - e, P[:, 1]) - altitude(P[:, 0] + e, P[:, 1]), altitude(P[:, 0], P[:, 1] - e) - altitude(P[:, 0], P[:, 1] + e), np.full(len(P), 2 * e)], 1)
        g = rnd.integers(0, 4, len(P))
        for q in range(4):
            foret.pose(P[g == q], N_[g == q], foret.touffes(q, cote * 1.08, dens, 9, gros), sc.collection, rnd)
        dit("herbe", len(P), "carrés de", cote, "m")


def maisons(hiver: bool) -> None:
    V, F, C_, U, n = [], [], [], [], 0
    for i, p in enumerate(PB):
        cx, cy, c, s, hw, hd, bas, haut, sol = map(float, p)
        d = math.hypot(cx - CX, cy - CY)
        if d > 2600:
            continue
        ch = d * d * 0.87 / (2 * 6371000)
        z0, z1, z2 = sol - SOL - ch - 2.5, bas - SOL - ch, haut - SOL - ch
        f = lambda u, v, z: (cx + u * c - v * s, cy + u * s + v * c, z)
        mur = np.array(MURS[(i + 1) % 6])
        hd_ = hd - 0.3
        zs = sol - SOL - ch
        lim = zs + 2.75 * max(1, math.floor((z1 - zs - 1.6) / 2.75))
        bois = (i + 1) % 5 < 2 and 4 * hw * hd_ < 150 and z1 > zs + 4.4  # bois au dernier étage et au pignon des petites maisons, jamais sur un immeuble
        coins = [(-hw, -hd_), (hw, -hd_), (hw, hd_), (-hw, hd_)]
        for j in range(4):
            (u0, v0), (u1, v1) = coins[j], coins[(j + 1) % 4]
            l = math.hypot(u1 - u0, v1 - v0)
            for za, zb, col in ((z0, min(z1, lim), mur), (lim, z1, np.array(MURS[3]) if bois else mur)):
                if zb - za < 0.1:
                    continue
                V += [f(u0, v0, za), f(u1, v1, za), f(u1, v1, zb), f(u0, v0, zb)]
                nb = max(1, round(l / 2.9))
                ok = zb - zs > 2.2
                U += [(0, (za - zs) / 2.75 if ok else -1), (nb, (za - zs) / 2.75 if ok else -1), (nb, (zb - zs) / 2.75 if ok else -1), (0, (zb - zs) / 2.75 if ok else -1)]
                C_ += [col] * 4
                F.append((n, n + 1, n + 2, n + 3))
                n += 4
        for s_ in (-1, 1):  # pignons
            V += [f(s_ * hw, -hd_ * s_, z1), f(s_ * hw, hd_ * s_, z1), f(s_ * hw, 0, z2), f(s_ * hw, 0, z2)]
            U += [(0, -1)] * 4
            C_ += [np.array(MURS[3]) if bois else mur] * 4
            F.append((n, n + 1, n + 2, n + 3))
            n += 4
        t = np.array((0.80, 0.82, 0.86)) if hiver else np.array(TOITS[(i + 1) % 4])
        k = (z2 - z1) / hd_
        ep = 0.45 if hiver else 0.0
        for s_ in (-1, 1):
            a = [f(-(hw + 0.6) * s_, -(hd + 0.4) * s_, z1 - 0.7 * k + ep), f((hw + 0.6) * s_, -(hd + 0.4) * s_, z1 - 0.7 * k + ep), f((hw + 0.6) * s_, 0, z2 + 0.05 + ep), f(-(hw + 0.6) * s_, 0, z2 + 0.05 + ep)]
            b_ = [(x, y, z - 0.22 - ep) for x, y, z in a]
            V += a + b_
            U += [(0, -1)] * 8
            C_ += [t] * 4 + [np.array((0.12, 0.08, 0.05))] * 4
            F += [(n, n + 1, n + 2, n + 3), (n + 7, n + 6, n + 5, n + 4), (n, n + 4, n + 5, n + 1), (n + 1, n + 5, n + 6, n + 2), (n + 3, n + 7, n + 4, n)]
            n += 8
    maillage("maisons", np.array(V), np.array(F), {"c": np.array(C_), "f": np.array(U, float)}, matiere("maison", True))
    dit("maisons", len(PB))


def lumiere(hiver: bool) -> None:
    w, h = 1024, 512
    el, th = (np.arange(h) + 0.5) / h * np.pi - np.pi / 2, (np.arange(w) + 0.5) / w * 2 * np.pi
    D_ = np.stack([np.cos(el)[:, None] * np.sin(th - np.pi), -np.cos(el)[:, None] * -np.cos(th - np.pi), np.repeat(np.sin(el)[:, None], w, 1)], -1)
    # équirectangulaire de Blender : u = 0,5 vers -y ; seule la lumière diffuse du ciel en dépend
    c = ciel(D_.astype(f4), hiver)
    g = np.arccos(np.clip(D_ @ SOLEIL, -1, 1))[..., None]
    c = np.where(g < 0.25, np.minimum(c, 0.9), c)
    c[: h // 2] = c[h // 2 : h // 2 + 6].mean(0) * 0.5
    im = bpy.data.images.new("ciel", w, h, float_buffer=True)
    im.pixels.foreach_set(np.concatenate([c, np.ones((h, w, 1))], 2).astype("f4").ravel())
    im.pack()
    W = bpy.data.worlds.new("w")
    sc.world = W
    W.use_nodes = True
    e = W.node_tree.nodes.new("ShaderNodeTexEnvironment")
    e.image = im
    b = next(n for n in W.node_tree.nodes if n.type == "BACKGROUND")
    W.node_tree.links.new(e.outputs[0], b.inputs[0])
    b.inputs[1].default_value = 1.35
    l = bpy.data.lights.new("s", "SUN")
    l.energy, l.angle, l.color = 11.0, 0.009, (1, 0.925, 0.80)
    o = bpy.data.objects.new("s", l)
    sc.collection.objects.link(o)
    import mathutils

    o.rotation_euler = mathutils.Vector(SOLEIL.tolist()).to_track_quat("Z", "Y").to_euler()


def camera() -> None:
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    sc.collection.objects.link(o)
    sc.camera = o
    c.type, c.clip_start, c.clip_end = "PANO", 0.5, 60000
    p = c if hasattr(c, "panorama_type") else c.cycles
    p.panorama_type = "EQUIRECTANGULAR"
    p.latitude_min, p.latitude_max, p.longitude_min, p.longitude_max = math.radians(BAS_EL), math.radians(HAUT_EL), -math.pi, math.pi
    o.location, o.rotation_euler = (CX, CY, OEIL), (math.pi / 2, 0, 0)  # centre de l'image vers +y


def rendu(f: str, spp: int, debruite: bool = True) -> np.ndarray:
    """bande utile, couleur et couverture, première ligne en haut"""
    r, C_ = sc.render, sc.cycles
    r.engine, r.film_transparent, r.threads_mode, r.threads = "CYCLES", True, "FIXED", int(os.environ.get("MAISON_THREADS", 0)) or 4
    r.resolution_x, r.resolution_y, r.resolution_percentage = LG, round(LG * (HAUT_EL - BAS_EL) / 360), 100
    C_.samples, C_.use_adaptive_sampling, C_.adaptive_threshold, C_.max_bounces, C_.diffuse_bounces, C_.transmission_bounces, C_.glossy_bounces = spp, debruite, 0.03, 3, 2, 2, 1
    C_.use_denoising, C_.denoiser, C_.denoising_input_passes = debruite, "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL"
    if CADRE:
        c0, c1 = ((c + 0.25) % 1 for c in CADRE[:2])
        r.use_border, r.use_crop_to_border, r.border_min_x, r.border_max_x, r.border_max_y, r.border_min_y = True, True, c0, c1, 1 - CADRE[2], 1 - CADRE[3]
    r.filepath, r.image_settings.file_format, r.image_settings.color_depth, r.image_settings.color_mode = f, "OPEN_EXR", "32", "RGBA"
    r.use_persistent_data = True

    def vue() -> np.ndarray:
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(f)
        im.alpha_mode = "PREMUL"
        a = np.empty(im.size[0] * im.size[1] * 4, "f4")
        im.pixels.foreach_get(a)
        a = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
        bpy.data.images.remove(im)
        os.remove(f)
        return a

    if CADRE or LG <= 4096:
        return vue()
    sources = [R + "/" + q for q in ("pipeline/panorama.py", "pipeline/paysage.py", "pipeline/arbres.py", "assets/paysage/donnees.npz")]
    d = f[:-4] + "-bandes/" + hashlib.md5(b"".join(open(q, "rb").read() for q in sources)).hexdigest()[:8]
    os.makedirs(d, exist_ok=True)
    B = []
    for i in range(BANDES):
        g = f"{d}/{LG}-{spp}-{i}.npy"
        if not os.path.exists(g):
            x0, x1 = LG * i // BANDES, LG * (i + 1) // BANDES
            m0, m1 = max(0, x0 - MARGE), min(LG, x1 + MARGE)
            r.use_border, r.use_crop_to_border, r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = True, True, (m0 + 0.25) / LG, min(1, (m1 + 0.25) / LG), 0, 1
            a = vue()
            assert a.shape[1] == m1 - m0, (a.shape, m0, m1)
            np.save(g + ".neuf.npy", a[:, x0 - m0 : x1 - m0].astype("f2" if debruite else "f4"))
            os.replace(g + ".neuf.npy", g)
            NEUVES.append(g)
            dit("bande", i + 1, "sur", BANDES)
        B.append(np.load(g).astype("f4"))
    r.use_border = False
    return np.concatenate(B, 1)


def brume() -> np.ndarray:
    """transparence de l'air sur 2,5, 10 et 40 km, mesurée sur la distance de ce que montre chaque point de l'image"""
    m = bpy.data.materials.new("brume")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, K = nt.nodes.new, nt.links.new
    d, e, o, c = N("ShaderNodeCameraData"), N("ShaderNodeEmission"), N("ShaderNodeOutputMaterial"), N("ShaderNodeCombineColor")
    for i, D in enumerate((2500.0, 10000.0, 40000.0)):
        q, x = N("ShaderNodeMath"), N("ShaderNodeMath")
        q.operation, x.operation = "DIVIDE", "EXPONENT"
        q.inputs[1].default_value = -D
        K(d.outputs["View Distance"], q.inputs[0]), K(q.outputs[0], x.inputs[0]), K(x.outputs[0], c.inputs[i])
    K(c.outputs[0], e.inputs[0]), K(e.outputs[0], o.inputs[0])
    vl = sc.view_layers[0]
    vl.material_override = m
    a = rendu(R + "/.cache/pano_brume.exr", 16, False)
    vl.material_override = None
    return a


# ---------------------------------------------------------------- assemblage : air, ciel, développement
def assemble(hiver: bool, a: np.ndarray, b: np.ndarray, L: int) -> np.ndarray:
    """couleur linéaire du panorama complet, large de L points, au format de l'application (LIGNES de paysage.py)"""
    import cv2

    H, k = round(L * HAUT / LARG), max(1, round(a.shape[1] / L))
    a, b = (cv2.blur(im, (k, k), borderType=cv2.BORDER_REPLICATE) if k > 1 else im for im in (a, b))
    img = np.empty((H, L, 3), f4)
    for r in range(0, H, 128):  # par tranches : d'un seul coup, les valeurs intermédiaires prendraient 6 Go
        img[r : r + 128] = tranche(hiver, a, b, L, np.radians(np.interp((np.arange(r, min(r + 128, H)) + 0.5) / H, *LIGNES)))
    return img


def tranche(hiver: bool, a: np.ndarray, b: np.ndarray, L: int, el: np.ndarray) -> np.ndarray:
    """quelques lignes du panorama, aux hauteurs angulaires el"""
    import cv2

    th = ((np.arange(L) + 0.5) / L - 0.5) * 2 * np.pi
    dirs = np.stack([np.cos(el)[:, None] * np.cos(th), -np.cos(el)[:, None] * np.sin(th), np.repeat(np.sin(el)[:, None], L, 1)], -1).astype(f4)
    h, w = a.shape[:2]
    u = np.mod((np.arange(L) + 0.5) / L + 0.25, 1) * w - 0.5
    v = (HAUT_EL - np.degrees(el)) / (HAUT_EL - BAS_EL) * h - 0.5
    U, V_ = np.meshgrid(u.astype("f4"), np.clip(v, 0, h - 1).astype("f4"))
    prend = lambda im: cv2.remap(im, U, V_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    a, b = prend(a), prend(b)
    cou = np.clip(a[..., 3:], 0, 1)
    T = np.clip(b[..., :3] / np.maximum(b[..., 3:], 1e-3), 1e-6, 1)
    # diffusion : le bleu se perd plus vite ; visibilité d'une belle journée en montagne
    x = -np.log(T[..., 1:2]) * 10000  # distance équivalente
    x = np.where(T[..., 1:2] < 0.02, -np.log(T[..., 2:3]) * 40000, x)
    portee = np.array((62000.0, 41000.0, 25000.0)) if not hiver else np.array((90000.0, 60000.0, 36000.0))
    tr = np.exp(-x / portee)
    s = ciel(dirs, hiver)
    hz = dirs.copy()
    hz[..., 2] = 0.035
    hz /= np.linalg.norm(hz, axis=-1, keepdims=True)
    air = ciel(hz, hiver) * np.array((0.78, 0.86, 0.98))
    t = (np.asarray(el)[:, None, None] > np.radians(HAUT_EL - 0.5))
    img = np.where(t, s, a[..., :3] * tr + air * (1 - tr) * cou + s * (1 - cou))
    return img.astype(f4)


def enregistre(I: np.ndarray, f: str) -> None:
    """image de l'application : hautes lumières tassées, 8 bits avec trame (pas de bandes dans le ciel)"""
    import cv2

    I = np.where(I > 0.55, 0.55 + 0.45 * (1 - np.exp(-(I - 0.55) / 0.45)), np.maximum(I, 0))
    s = np.where(I <= 0.0031308, I * 12.92, 1.055 * np.maximum(I, 1e-9) ** (1 / 2.4) - 0.055)
    s = np.clip(s * 255 + rnd.random(s.shape[:2])[..., None] - 0.5, 0, 255).round().astype("u1")
    cv2.imencode(".jpg", s[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 86, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])[1].tofile(f)
    dit(f, os.path.getsize(f) >> 10, "Ko")


def finit(hiver: bool, n: str) -> None:
    """air, ciel et développement : l'image de l'application, puis celle, plus fine et en valeurs complètes, des images calculées"""
    with np.load(R + f"/.cache/pano_{n}.npz") as q:
        a, b = q["a"].astype(f4), q["b"].astype(f4)
    if not ESSAI:
        enregistre(assemble(hiver, a, b, LARG) * PAYSAGE[n], R + f"/assets/paysage/{n}.jpg")
    img = assemble(hiver, a, b, 3072 if ESSAI else max(LARG, min(a.shape[1], 11264)))
    np.save(R + f"/.cache/pano_{n}.npy", img.astype("f2"))
    dit("assemblage", img.shape, float(img.mean()))


if __name__ == "__main__":
    sc = bpy.context.scene
    SAISONS = [s == "hiver" for s in ("ete", "hiver") if s in sys.argv] or [False, True]
    nom = lambda h: ("hiver" if h else "ete") + ("_essai" if ESSAI else "")

    def repart(saisons: list) -> None:
        """la suite dans un programme neuf : la mémoire de ce qui est déjà enregistré est rendue"""
        sys.stdout.flush()
        os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), *["hiver" if h else "ete" for h in saisons], *[q for q in sys.argv[1:] if q not in ("ete", "hiver")]])

    if "--assemble" in sys.argv:  # images déjà calculées : seulement l'air, le ciel et le développement
        for hiver in SAISONS:
            finit(hiver, nom(hiver))
        sys.exit()
    hiver = SAISONS[0]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    hz = terrain(hiver)
    plante_tout(*semis(hz), hiver)
    if not hiver:
        prairie(hz)
    maisons(hiver)
    lumiere(hiver)
    camera()
    n = nom(hiver)
    a = rendu(R + f"/.cache/pano_{n}.exr", SPP)
    dit("rendu")
    if CADRE:
        import cv2

        v = 1 - np.exp(-1.25 * np.maximum(a[..., :3] + (1 - a[..., 3:]) * np.array((0.3, 0.42, 0.6)), 0))
        cv2.imwrite(R + "/.cache/pano_cadre.jpg", (np.clip(v, 0, 1)[..., ::-1] ** (1 / 2.2) * 255).astype("u1"), [1, 92])
        sys.exit()
    if NEUVES:  # la brume demanderait autant de mémoire en plus : on repart à neuf, l'image est enregistrée
        repart(SAISONS)
    b = brume()
    np.savez(R + f"/.cache/pano_{n}.npz", a=a.astype("f2"), b=b.astype("f4"))
    del a, b
    bpy.ops.wm.read_factory_settings(use_empty=True)
    finit(hiver, n)
    for q in (f"pano_{n}", "pano_brume"):
        shutil.rmtree(R + f"/.cache/{q}-bandes", ignore_errors=True)
    if SAISONS[1:]:
        repart(SAISONS[1:])
