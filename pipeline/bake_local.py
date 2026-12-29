"""Lumière d'un endroit précis, à partir des cartes enregistrées dans core/lighting : les sorties brutes de bake.py ne sont pas nécessaires.
Usage : python3 pipeline/bake_local.py piece G 0.25,-3.9,5.65,0.0 256
            refait la lumière des faces planes tout entières dans une pièce (emprise x0,y0,x1,y1 en mètres, puis si besoin z0,z1), quand une modification ne touche qu'elle, sans changer
            ni le nombre ni la taille des faces. Meubles et objets gardent la leur.
        python3 pipeline/bake_local.py portes GABC 128
            lumière autour de chaque porte dans son autre position -> core/lighting/portes.npz. La lumière précalculée vaut pour les portes dans leur
            position de départ : sans ce complément, une porte que l'on ouvre laisse au sol la ligne noire de son ombre, et une porte que l'on ferme
            laisse sur le mur celle de son vantail. L'application passe d'une lumière à l'autre quand le vantail bouge. Une demi-minute par porte.
            Une porte de placard donne aussi leur lumière aux objets qu'elle cache (core/lighting/D*.npz), réglette LED allumée (reglette()) : à refaire après lumiere.py.
Avec --affine, les rebonds viennent de la lumière déjà calculée (raccourci.py, qui demande .cache/bk) : plus rapide et moins de grain. Pas pour une porte qui laisse entrer le
soleil (tout le rez-de-chaussée, ea) ni pour un placard (la, ma, lb, mb) : cette lumière est celle de la porte dans sa position de départ, et la tache de soleil au sol n'éclairerait
rien autour d'elle. On nomme alors ces portes, sans --affine : python3 pipeline/bake_local.py portes A 64 ea la ma ; les autres portes de l'étage gardent leur lumière.
"""
import contextlib
import os
import sys
import time

MODE, ZONES, *RESTE = [a for a in sys.argv[1:] if a != "--affine"]
sys.argv = [sys.argv[0], "", "0", "0", "0"] + ["--affine"] * ("--affine" in sys.argv)  # bake.py fournit la scène et ses fonctions, sans rien calculer
from bake import *  # noqa: E402,F403

import cv2  # noqa: E402
from mathutils import Matrix  # noqa: E402
from lumiere import PLAGES, denoise, l2s, lisse  # noqa: E402
from sortie import bouts_de_metal, empreinte_lumiere, lire_geometrie, npz  # noqa: E402

G_ = lire_geometrie()
CARTES = RACINE + "/core/lighting/"
LED = 0.14  # clarté des réglettes des placards, à l'échelle des cartes : un mur éclairé d'une salle de bains y vaut environ 0,1


def lire(z: str) -> np.ndarray:
    """carte enregistrée, première ligne en bas comme dans l'application"""
    return np.asarray(Image.open(CARTES + f"L{z}.webp").convert("RGB"))[::-1].copy()


class Ilot:
    """une face plane, son rectangle dans la carte et la correspondance entre les points de la carte et la maison"""

    def __init__(self, p: dict, R: int) -> None:
        self.P, self.T = np.array(p["P"], "f8"), p["T"]
        self.uv, self.u1 = np.array(p["uv"], "f8"), np.array(p["u1"], "f8")
        U, un = self.u1 * R, np.ones((len(self.P), 1))
        self.vers = np.linalg.lstsq(np.hstack([U, un]), self.P, rcond=None)[0]
        self.plan = np.abs(np.hstack([U, un]) @ self.vers - self.P).max() < 2e-3 and not p.get("lisse")
        inv = np.linalg.pinv(np.hstack([self.P, un]))
        self.vers_u1, self.vers_uv = inv @ self.u1, inv @ self.uv
        (self.x0, self.y0), (self.x1, self.y1) = np.floor(U.min(0)).astype(int), np.ceil(U.max(0)).astype(int)

    def points(self) -> np.ndarray:
        """position dans la maison du centre de chaque point du rectangle"""
        x, y = np.meshgrid(np.arange(self.x0, self.x1) + 0.5, np.arange(self.y0, self.y1) + 0.5)
        return np.stack([x, y, np.ones_like(x)], 2) @ self.vers


def coupe(Q: np.ndarray, B: tuple) -> tuple:
    """polygone convexe découpé par une boîte : partie intérieure (ou None) et morceaux extérieurs"""
    dehors = []
    for a in range(3):
        for c, s in ((B[a], 1), (B[a + 3], -1)):
            d = (Q[:, a] - c) * s
            if (d >= -1e-6).all():
                continue
            if (d <= 1e-6).all():
                return None, [*dehors, Q]
            dans, hors = [], []
            for i in range(len(Q)):
                j = (i + 1) % len(Q)
                if d[i] >= 0:
                    dans.append(Q[i])
                if d[i] <= 0:
                    hors.append(Q[i])
                if d[i] * d[j] < 0:
                    m = Q[i] + (Q[j] - Q[i]) * d[i] / (d[i] - d[j])
                    dans.append(m)
                    hors.append(m)
            dehors.append(np.array(hors))
            Q = np.array(dans)
    return Q, dehors


class Etage:
    """étage dont on ne calcule que les faces comprises dans des boîtes ; le reste ne sert qu'aux ombres et aux rebonds.
    relief : calcule aussi les surfaces en relief (sol de la cour) qui tiennent tout entières dans une boîte"""

    def __init__(self, z: str, relief: bool = False) -> None:
        self.relief, self.z, self.R, self.o, ps = relief, z, RES[z], ARCH[z][0], ARCH[z][1]
        self.ilots, self.mats = [Ilot(p, self.R) for p in ps], [m.name for m in self.o.data.materials]
        self.mi, self.doux = [self.mats.index(p["mat"]) for p in ps], [bool(p.get("lisse")) for p in ps]
        self.entier = self.o.data

    def maillage(self, L: list, nom: str) -> object:
        Vs, Fs, mi, u0, u1, u2, li, base = [], [], [], [], [], [], [], {}
        for i, Q in L:
            q = self.ilots[i]
            if isinstance(Q, tuple):  # triangle d'une surface en relief : ses sommets restent partagés avec ses voisins
                if i not in base:
                    base[i] = len(Vs)
                    Vs += q.P.tolist()
                Fs.append([base[i] + k for k in Q])
                u0.append(q.uv[list(Q)])
                u1.append(q.u1[list(Q)])
            else:
                k = np.hstack([Q, np.ones((len(Q), 1))])
                Fs.append(range(len(Vs), len(Vs) + len(Q)))
                Vs += Q.tolist()
                u0.append(k @ q.vers_uv)
                u1.append(k @ q.vers_u1)
            mi.append(self.mi[i])
            li.append(self.doux[i])
            u2.append(rc.vers_atlas(self.z, u1[-1]))
        me = bpy.data.meshes.new(nom)
        me.from_pydata(Vs, [], [list(f) for f in Fs])
        for m in self.mats:
            me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set("use_smooth", li)
        for n, u in (("u0", u0), ("u1", u1), ("u2", u2)):
            me.uv_layers.new(name=n).data.foreach_set("uv", np.concatenate(u).astype("f4").ravel())
        me.update()
        return me

    def __call__(self, boites: list) -> "Etage":
        self.boites = boites
        return self

    def __enter__(self) -> "Etage":
        dans, hors = [], []
        for i, q in enumerate(self.ilots):
            if self.relief and not q.plan and any((q.P.min(0) > np.array(B[:3])).all() and (q.P.max(0) < np.array(B[3:])).all() for B in self.boites):
                dans += [(i, tuple(t)) for t in q.T]
                continue
            for t in q.T:
                M = [q.P[list(t)]]
                for B in self.boites if q.plan else ():
                    if (q.P.max(0) > np.array(B[:3]) - 1e-6).all() and (q.P.min(0) < np.array(B[3:]) + 1e-6).all():
                        N = []
                        for Q in M:
                            d, h = coupe(Q, B)
                            N += h
                            dans += [(i, d)] if d is not None and len(d) > 2 else []
                        M = N
                hors += [(i, Q) for Q in M if len(Q) > 2]
        self.o.data = self.maillage(dans, "dans")
        self.reste = bpy.data.objects.new("reste", self.maillage(hors, "reste"))
        sc.collection.objects.link(self.reste)
        self.touches = sorted({i for i, _ in dans})
        return self

    def __exit__(self, *_: object) -> None:
        a, b_ = self.o.data, self.reste.data
        self.o.data = self.entier
        bpy.data.objects.remove(self.reste)
        bpy.data.meshes.remove(a)
        bpy.data.meshes.remove(b_)

    def lumiere(self, n: int) -> tuple:
        """lumière des faces retenues, sans le soleil direct que l'application dessine elle-même ; et points couverts"""
        a = carte(self.z, n, 1, 0)
        soleil_seul(True)
        s = carte(self.z, max(min(n, 32), n // 4), 3, 0)
        soleil_seul(False)
        vu = a[..., 3] > 0.5
        self.direct = np.maximum(np.nan_to_num(s[..., :3]), 0)
        a = np.maximum(np.nan_to_num(a[..., :3]) - self.direct, 0)
        return self.debruite(np.minimum(a, 12), vu), vu

    def debruite(self, a: np.ndarray, vu: np.ndarray) -> np.ndarray:
        """débruitage face par face, bords prolongés en miroir : pas de mélange entre surfaces voisines"""
        out = np.zeros_like(a)
        for i in self.touches:
            q = self.ilots[i]
            k = vu[q.y0 : q.y1, q.x0 : q.x1]
            if not k.any():
                continue
            ys, xs = np.nonzero(k)
            s = np.s_[q.y0 + ys.min() : q.y0 + ys.max() + 1, q.x0 + xs.min() : q.x0 + xs.max() + 1]
            c, k = prolonge(a[s], vu[s]), vu[s]
            h, w = k.shape
            if min(h, w) >= 14:
                p = min(24, h - 1, w - 1)
                c = denoise(cv2.copyMakeBorder(c.astype("f4"), p, p, p, p, cv2.BORDER_REFLECT_101))[p : p + h, p : p + w]
            elif max(h, w) > 3:
                c = cv2.GaussianBlur(c.astype("f4"), (0, 0), 1.0, borderType=cv2.BORDER_REPLICATE)
            out[s] = np.where(k[..., None], c, out[s])
        return out


def prolonge(a: np.ndarray, k: np.ndarray) -> np.ndarray:
    """valeur du point couvert le plus proche là où k est faux"""
    if k.all():
        return a
    _, lab = cv2.distanceTransformWithLabels((~k).astype("u1"), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(k)
    lut = np.zeros((lab.max() + 1, 2), int)
    lut[lab[ys, xs]] = np.c_[ys, xs]
    p = lut[lab]
    return a[p[..., 0], p[..., 1]]


def code(z: str, a: np.ndarray, x0: int, y0: int) -> np.ndarray:
    """lumière -> 8 bits, avec la même trame contre les paliers que lumiere.py"""
    y, x = np.mgrid[y0 : y0 + a.shape[0], x0 : x0 + a.shape[1]]
    return (l2s(np.clip(a / PLAGES[z], 0, 1)) * 255 + np.array([[-0.375, 0.125], [0.375, -0.125]])[y % 2, x % 2][..., None] + 0.5).clip(0, 255).astype("u1")


def decode(z: str, a: np.ndarray) -> np.ndarray:
    a = a.astype("f4") / 255
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) * PLAGES[z]


def sans_grain(z: str, a: np.ndarray, b_: np.ndarray, m: np.ndarray) -> np.ndarray:
    """écart entre deux lumières d'une même face, en niveaux de la carte, sans points isolés ni grain ; les ombres nettes, bien plus marquées que le grain, gardent leur bord"""
    niveau = lambda x: l2s(np.clip(x / PLAGES[z], 0, 1)) * 255  # noqa: E731
    d = prolonge((niveau(b_) - niveau(a)).astype("f4"), m)
    if min(d.shape[:2]) < 3:
        return d
    d = cv2.medianBlur(np.ascontiguousarray(d), 3)
    return cv2.bilateralFilter(d, 9, 9.0, 2.2, borderType=cv2.BORDER_REPLICATE)


def rampe(x: np.ndarray, a: float, b_: float) -> np.ndarray:
    t = np.clip((x - a) / (b_ - a), 0, 1)
    return t * t * (3 - 2 * t)


def piece(z: str, n: int, x0: float, y0: float, x1: float, y1: float, z0: float = -1e3, z1: float = 1e3) -> None:
    D, f = lire(z), BK + f"T{z}.npy"
    total = np.load(f) if os.path.exists(f) else None  # lumière totale, celle des rebonds de --affine : tenue à jour aussi
    with Etage(z, relief=True)([(x0 - 1e-3, y0 - 1e-3, z0, x1 + 1e-3, y1 + 1e-3, z1)]) as e:
        L, vu = e.lumiere(n)
        for i in e.touches:
            q = e.ilots[i]
            s = np.s_[q.y0 : q.y1, q.x0 : q.x1]
            deborde = min((q.P.min(0) - (x0, y0, z0)).min(), ((x1, y1, z1) - q.P.max(0)).min()) < -0.02
            if not vu[s].any() or deborde or MAT.get(e.mats[e.mi[i]], {}).get("metal", 0) > 0.5:  # celles-là gardent leur lumière ; un métal se mesure à part (bake.py --metaux)
                continue
            avant, neuf = decode(z, D[s])[vu[s]].mean(), prolonge(L[s], vu[s])
            if total is not None:
                total[s] = np.where(vu[s][..., None], neuf + e.direct[s], total[s])
            print(f"  face de {np.ptp(q.P, 0).round(2)} m à {q.P.mean(0).round(2)} : {avant:.3f} -> {neuf[vu[s]].mean():.3f}", flush=True)
            g = code(z, cv2.copyMakeBorder(neuf, 1, 1, 1, 1, cv2.BORDER_REPLICATE), q.x0 - 1, q.y0 - 1)
            D[max(q.y0 - 1, 0) : q.y1 + 1, max(q.x0 - 1, 0) : q.x1 + 1] = g[int(q.y0 == 0) :, int(q.x0 == 0) :][: D.shape[0] - max(q.y0 - 1, 0), : D.shape[1] - max(q.x0 - 1, 0)]
    # comme lumiere.py : exact dedans, compressé dehors, où la carte pèserait sinon cinq fois plus
    Image.fromarray(D[::-1]).save(CARTES + f"L{z}.webp", **(dict(lossless=True, quality=100, method=5) if z in "GABC" else dict(quality=94, method=6)))
    if total is not None:
        np.save(f + ".neuf.npy", total.astype("f2"))
        os.replace(f + ".neuf.npy", f)


def vantaux(k: str) -> list:
    return [k, dyns[k]["paire"]] if dyns[k].get("paire") else [k]


def pose(k: str, ouvert: bool) -> None:
    for q in vantaux(k):
        d, o = dyns[q], DENSE[q]
        gl = d.get("glisse")
        o.location = V(d["pivot"]) + (V((*gl, 0)) if gl and ouvert else V())
        o.rotation_euler[2] = math.radians(d["ang"]) if ouvert and not gl else 0
    bpy.context.view_layer.update()


def marge(k: str) -> float:
    """mètres recalculés autour du vantail : une porte donnant dehors (p, e, f) laisse entrer le jour, qui porte plus loin qu'une ombre"""
    return 1.5 if k[0] in "pef" else 0.6


def vers_fond(k: str) -> tuple:
    """placard : emprise du vantail fermé, axe qui traverse la porte et sens (1 ou -1) où se trouve le contenu"""
    pose(k, False)
    P = np.array([DENSE[k].matrix_world @ V(c) for c in DENSE[k].bound_box])
    a, b_, q = P.min(0), P.max(0), G_["obj"]["D" + dyns[k]["zone"]]
    dedans = [i for i, m in enumerate(G_["noms"]) if m.split("--")[0] == dyns[k]["dedans"]]
    i = 0 if b_[0] - a[0] < b_[1] - a[1] else 1
    fond = q["P"][np.unique(q["T"][np.isin(q["ob"][q["tp"]], dedans)])].mean(0)
    return a, b_, i, 1 if fond[i] > (a[i] + b_[i]) / 2 else -1


def boite(k: str) -> tuple:
    """emprise du vantail dans ses deux positions, élargie ; toute la hauteur de l'étage ; un placard, jusqu'à son fond"""
    P, m = [], marge(k)
    for ouvert in (True, False):
        pose(k, ouvert)
        P += [DENSE[q].matrix_world @ V(c) for q in vantaux(k) for c in DENSE[q].bound_box]
    pose(k, dyns[k]["open"])
    if dyns[k].get("dedans"):
        a, b_, i, s = vers_fond(k)
        P += [(a if s < 0 else b_) + np.eye(3)[i] * s * 0.7]
        pose(k, dyns[k]["open"])
    P, h = np.array(P), ZH[dyns[k]["zone"]]
    return (P[:, 0].min() - m, P[:, 1].min() - m, h - 0.3, P[:, 0].max() + m, P[:, 1].max() + m, h + 2.9)


def reglette(k: str) -> object:
    """placard : une réglette LED court dans l'encadrement et s'allume avec la porte, comme dans un vrai placard à linge ; sans elle, la lumière de la pièce n'y entre presque pas
    et l'on ne voit pas ce qu'il contient. Ici, une lampe dans tout le cadre, tournée vers le fond : même clarté de haut en bas, sans tache sur ce qui la touche"""
    a, b_, i, s = vers_fond(k)
    vers = np.zeros(3)
    vers[i] = s
    centre = (a + b_) / 2
    centre[i] = b_[i] if s > 0 else a[i]  # la face intérieure du vantail
    l = bpy.data.lights.new("reglette-" + k, "AREA")
    l.shape, l.size, l.size_y = "RECTANGLE", b_[1 - i] - a[1 - i] - 0.04, b_[2] - a[2] - 0.04
    l.color, l.energy = (1.0, 0.86, 0.70), LED * math.pi * l.size * l.size_y  # blanc chaud ; énergie = clarté x pi x surface
    e = bpy.data.objects.new("reglette-" + k, l)
    bpy.context.scene.collection.objects.link(e)
    z, y = -vers, np.array([0.0, 0.0, 1.0])
    x = np.cross(y, z)
    e.matrix_world = Matrix([[*map(float, (x[j], y[j], z[j], centre[j]))] for j in range(3)] + [[0, 0, 0, 1]])
    return e


def lumiere_vantail(q: str, n: int) -> np.ndarray:
    """une valeur par coin de face, lissée comme dans lumiere.py"""
    o, r = DENSE[q], []
    for soleil, m in ((False, n), (True, max(min(n, 32), n // 4))):
        soleil_seul(soleil)
        sel(o)  # à chaque tour : pans() change d'objet actif
        o.data.color_attributes.active_color = o.data.color_attributes.get("L") or o.data.color_attributes.new("L", "FLOAT_COLOR", "CORNER")
        C.samples = m
        bpy.ops.object.bake(type="DIFFUSE", target="VERTEX_COLORS")
        a = np.empty(len(o.data.loops) * 4, "f4")
        o.data.color_attributes["L"].data.foreach_get("color", a)
        a = pans(q, np.nan_to_num(a.reshape(-1, 4)[:, :3]), m)
        i, p = points_metal(q)  # cadre de laiton : un métal n'a pas de couleur diffuse, sa lumière se mesure à part
        if len(i):
            a[i] = mates(p[:, :3], p[:, 3:], m, 0)
        r.append(a)
    soleil_seul(False)
    return bouts_de_metal(G_["obj"]["D" + q], lisse(G_["obj"]["D" + q], np.minimum(np.maximum(r[0] - r[1], 0), 12)), MAT).astype("f4")


def contenu(k: str, n: int) -> None:
    """contenu d'un placard : on ne le voit que porte ouverte, sa lumière est donc calculée ainsi, et écrite avec celle des autres objets de l'étage"""
    z = dyns[k]["zone"]
    o, f = G_["obj"]["D" + z], CARTES + f"D{z}.npz"
    t = o["T"][np.isin(o["ob"][o["tp"]], [i for i, m in enumerate(G_["noms"]) if m.split("--")[0] == dyns[k]["dedans"]])]
    v, r = np.unique(t), []
    for soleil in (False, True):
        soleil_seul(soleil)
        r.append(mates(o["P"][v].astype("f8"), o["N"][v].astype("f8"), n, 0))
    soleil_seul(False)
    with np.load(f) as q:
        tab = {c: q[c] for c in q}
    # lissée comme les autres ; un point caché derrière un hublot reprend la lumière de la façade autour
    tab["D" + z][v] = lisse(dict(P=o["P"][v], N=o["N"][v], T=np.searchsorted(v, t)), np.minimum(np.maximum(r[0] - r[1], 0), 12))
    npz(f, tab)
    print(f"{k} : {len(v)} points de {dyns[k]['dedans']}, lumière moyenne {tab['D' + z][v].mean():.3f}", flush=True)


def portes(zones: str, n: int, seules: list) -> None:
    f = CARTES + "portes.npz" if n >= 32 else RACINE + "/.cache/portes-essai.npz"  # au-dessous, un essai du calcul, pas une lumière à garder

    def enregistre(garder: bool) -> dict:
        """contenu du fichier, relu à chaque fois car un autre étage peut se calculer en même temps : cet étage, ou tout le reste"""
        with np.load(f) if os.path.exists(f) else contextlib.nullcontext({}) as q:
            return {c: q[c] for c in q if (c.split("|")[1 if c.startswith("empreinte") else 0] in (z, *(k for k in dyns if dyns[k]["zone"] == z))) == garder}

    for z in zones:
        e_, tab = np.frombuffer(empreinte_lumiere(z, G_).encode(), "u1"), enregistre(True)
        if not np.array_equal(tab.get(f"empreinte|{z}"), e_):  # carte changée depuis : ce qui reste de cet étage ne vaut plus rien
            tab = {}
        K = [k for k, d in dyns.items() if d["zone"] == z and not any(k == dyns[q].get("paire") and q < k for q in dyns) and (not seules or k in seules)]
        D, e, B, t = lire(z), Etage(z), {k: boite(k) for k in K}, time.time()
        clair = decode(z, D)
        with e(list(B.values())):
            depart, _ = e.lumiere(n)
        print(f"étage {z} : {len(K)} portes, position de départ {time.time() - t:.0f} s", flush=True)
        for k in K:
            t = time.time()
            led = reglette(k) if dyns[k].get("dedans") else None
            pose(k, not dyns[k]["open"])
            with e([B[k]]):
                L, vu = e.lumiere(n)
                touches = list(e.touches)
            for q in vantaux(k):
                tab[f"{q}|l"] = lumiere_vantail(q, n)
            if dyns[k].get("dedans"):
                contenu(k, 4 * n)
                bpy.data.lights.remove(led.data)
            pose(k, dyns[k]["open"])
            rects, pixels, ecart = [], [], []
            for i in touches:
                q = e.ilots[i]
                s = np.s_[q.y0 : q.y1, q.x0 : q.x1]
                m = vu[s]
                if not m.any():
                    continue
                a, b_, c = prolonge(depart[s], m), prolonge(L[s], m), clair[s]
                flou = lambda x: cv2.GaussianBlur(x.mean(2).astype("f4"), (0, 0), 1.5, borderType=cv2.BORDER_REPLICATE)  # noqa: E731
                d = np.abs(flou(b_) - flou(a)) / (np.maximum(flou(a), flou(b_)) + 0.01)
                w = q.points()
                bord = np.minimum.reduce([w[..., 0] - B[k][0], B[k][3] - w[..., 0], w[..., 1] - B[k][1], B[k][4] - w[..., 1]])
                g = cv2.GaussianBlur(cv2.dilate(rampe(d, 0.03, 0.09).astype("f4"), np.ones((3, 3))), (0, 0), 1.5, borderType=cv2.BORDER_REPLICATE)
                g = (g * rampe(bord, 0, 0.7 * marge(k)) * m)[..., None]
                ecart.append(((a - c)[m].mean(), c[m].mean(), m.sum()))
                # même tirage dans les deux calculs : leur différence a peu de grain, on l'ajoute à la carte enregistrée
                y, x = np.mgrid[q.y0 : q.y1, q.x0 : q.x1]
                trame = np.array([[-0.375, 0.125], [0.375, -0.125]])[y % 2, x % 2][..., None]
                neuf = np.where(g > 0.004, (D[s] + sans_grain(z, a, b_, m) * g + trame + 0.5).clip(0, 255).astype("u1"), D[s])
                change = np.abs(neuf.astype(int) - D[s]).max(2) >= 2
                if change.sum() < 4:
                    continue
                neuf = np.where(m[..., None], neuf, prolonge(neuf, m))
                ys, xs = np.nonzero(change)
                x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
                neuf = cv2.copyMakeBorder(neuf[y0:y1, x0:x1], 1, 1, 1, 1, cv2.BORDER_REPLICATE)
                x0, x1, y0, y1 = q.x0 + x0, q.x0 + x1, q.y0 + y0, q.y0 + y1
                X0, X1, Y0, Y1 = max(x0 - 1, 0), min(x1 + 1, e.R), max(y0 - 1, 0), min(y1 + 1, e.R)  # une face peut toucher le bord de la carte
                neuf = neuf[Y0 - y0 + 1 :, X0 - x0 + 1 :][: Y1 - Y0, : X1 - X0]
                S = np.s_[Y0:Y1, X0:X1]
                yy, xx = np.mgrid[S]
                dedans = (yy >= y0) & (yy < y1) & (xx >= x0) & (xx < x1)
                dedans |= (yy < q.y0) | (yy >= q.y1) | (xx < q.x0) | (xx >= q.x1)  # autour, seulement la marge de la face ; ailleurs la face garde sa lumière
                neuf = np.where(dedans[..., None], neuf, D[S])
                rects.append((X0, Y0, neuf.shape[1], neuf.shape[0]))
                pixels.append(neuf.reshape(-1, 3))
            tab[f"{k}|r"] = np.array(rects, "i4").reshape(-1, 4)
            tab[f"{k}|p"] = np.concatenate(pixels) if pixels else np.zeros((0, 3), "u1")
            ec = np.array(ecart)
            print(f"{k} : {len(rects)} faces retouchées, {len(tab[f'{k}|p'])} points ; écart avec la carte enregistrée {(ec[:, 0] * ec[:, 2]).sum() / (ec[:, 1] * ec[:, 2]).sum():+.1%} ; {time.time() - t:.0f} s", flush=True)
            tab[f"empreinte|{z}"] = e_
            npz(f, enregistre(False) | tab)
    print("PORTES", os.path.getsize(f) >> 10, "Ko", flush=True)


if MODE == "piece":
    piece(ZONES, int(RESTE[1]) if len(RESTE) > 1 else 256, *(float(v) for v in RESTE[0].split(",")))
else:
    portes(ZONES, int(RESTE[0]) if RESTE else 128, RESTE[1:])
