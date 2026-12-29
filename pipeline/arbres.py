"""Arbres modélisés par le calcul : épicéa, mélèze, pin sylvestre, feuillu. Aucune source extérieure.

Un arbre = un tronc, des branches en étages, des rameaux, et des aiguilles une par une (de petits triangles). Il est fait à 1 m de haut, puis agrandi à la
pose. Trois finesses : 0 au premier plan, 1 à partir d'une centaine de mètres, 2 pour les forêts lointaines. Utilisé par pipeline/paysage.py (panorama) et
pipeline/photos.py (images). Usage : python pipeline/arbres.py --planche [ete|hiver]   arbres isolés de l'application ; python pipeline/arbres.py <image.jpg>   essai
"""
import bpy  # avant numpy
import math
import os
import sys

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")

ESSENCES = ("epicea", "meleze", "pin", "feuillu")
HAUT = dict(epicea=17.0, meleze=16.0, pin=13.0, feuillu=10.5)  # taille de fabrication, m : elle fixe la proportion des aiguilles
HIVER = dict(epicea=(0.026, 0.042, 0.020), meleze=(0.115, 0.082, 0.052), pin=(0.036, 0.055, 0.028), feuillu=(0.110, 0.088, 0.070))  # mélèzes et feuillus : rameaux nus
FEUILLE = dict(epicea=(0.022, 0.046, 0.016), meleze=(0.075, 0.125, 0.028), pin=(0.036, 0.062, 0.028), feuillu=(0.062, 0.110, 0.022))  # couleurs linéaires d'été
SURFACE = dict(epicea=250.0, meleze=150.0, pin=150.0, feuillu=130.0)  # m² de feuillage d'un arbre de cette taille : la largeur des aiguilles s'en déduit, à toutes les finesses
ECORCE = dict(epicea=(0.085, 0.062, 0.046), meleze=(0.115, 0.080, 0.060), pin=(0.150, 0.082, 0.050), feuillu=(0.125, 0.112, 0.094))


def _norme(a: np.ndarray) -> np.ndarray:
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


class Bois:
    """assemble les tiges (tubes) et le feuillage (triangles) d'un arbre"""

    def __init__(s, graine: int) -> None:
        s.r = np.random.default_rng(graine)
        s.V, s.F, s.m, s.n = [], [], [], 0  # sommets, faces (triangles), matière : 0 écorce, 1 feuillage
        s.Vf, s.Va = [], []

    def tube(s, P: np.ndarray, R: np.ndarray, c: int = 5) -> None:
        P = np.asarray(P, float)
        T = _norme(np.gradient(P, axis=0))
        a = np.cross(T, (0.31, 0.17, 0.93))
        a = _norme(np.where(np.linalg.norm(a, axis=1, keepdims=True) < 0.05, np.cross(T, (1.0, 0, 0)), a))
        b = np.cross(T, a)
        q = np.arange(c) / c * 2 * math.pi
        V = P[:, None] + (a[:, None] * np.cos(q)[None, :, None] + b[:, None] * np.sin(q)[None, :, None]) * np.asarray(R)[:, None, None]
        n = len(P)
        i, k = np.meshgrid(np.arange(n - 1), np.arange(c), indexing="ij")
        A, B, C_, D = i * c + k, i * c + (k + 1) % c, (i + 1) * c + (k + 1) % c, (i + 1) * c + k
        F = np.r_[np.stack([A, B, C_], -1).reshape(-1, 3), np.stack([A, C_, D], -1).reshape(-1, 3)]
        s.V.append(V.reshape(-1, 3))
        s.F.append(F + s.n)
        s.m.append(np.zeros(len(F), "u1"))
        s.n += n * c

    def aiguilles(s, A: np.ndarray, D: np.ndarray, L: np.ndarray, par_m: float, long_: float, ouvre: float = 0.9, plat: float = 0.0, chute: float = 0.0) -> None:
        """aiguilles le long de rameaux droits (départ A, sens D, longueur L) ; ouvre : angle avec le rameau, plat : 0 en brosse, 1 à plat ; chute : fléchissement du rameau"""
        r = s.r
        n = np.maximum(1, np.round(L * par_m)).astype(int)
        i = np.repeat(np.arange(len(L)), n)
        t = r.random(len(i))
        d = D[i]
        X = A[i] + d * (t * L[i])[:, None]
        X[:, 2] -= chute * (t * L[i]) ** 2
        d = d.copy()
        d[:, 2] -= 2 * chute * t * L[i]
        d = _norme(d)
        u = _norme(np.cross(d, (0.02, 0.03, 1.0)))
        v = np.cross(u, d)
        q = r.uniform(0, 2 * math.pi, len(i))
        w = u * np.cos(q)[:, None] + v * (np.sin(q) * (1 - plat))[:, None]
        o = ouvre * r.uniform(0.7, 1.3, len(i))
        e = _norme(d * np.cos(o)[:, None] + _norme(w) * np.sin(o)[:, None])
        l = (long_ * r.uniform(0.7, 1.15, len(i)))[:, None]
        s.Va.append((X, e * l, _norme(np.cross(e, r.normal(0, 1, (len(i), 3))))))

    def feuilles(s, X: np.ndarray, taille: float) -> None:
        """feuilles larges : un losange plié, deux triangles"""
        r = s.r
        e, c = _norme(r.normal(0, 1, X.shape) + (0, 0, -0.35)), None
        c = _norme(np.cross(e, r.normal(0, 1, X.shape)))
        l = taille * r.uniform(0.7, 1.2, (len(X), 1))
        a, b, d, f = X, X + e * l * 0.5 + c * l * 0.38, X + e * l, X + e * l * 0.5 - c * l * 0.38
        s.Vf.append(np.stack([a, b, d, a, d, f], 1).reshape(-1, 3))

    def fin(s, H: float, surface: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        if s.Va:
            X, e, c = (np.concatenate([q[k] for q in s.Va]) for k in range(3))
            w = surface / np.linalg.norm(e, axis=1).sum()  # demi-largeur
            s.Vf.append(np.stack([X - c * w, X + c * w, X + e], 1).reshape(-1, 3))
        f = np.concatenate(s.Vf) if s.Vf else np.zeros((0, 3))
        k = len(f) // 3
        V = np.concatenate([*s.V, f]) / H
        F = np.concatenate([*s.F, np.arange(3 * k).reshape(-1, 3) + s.n])
        return V, F, np.concatenate([*s.m, np.ones(k, "u1")])


def _branche(b: Bois, z: float, az: float, L: float, e0: float, chute: float, releve: float, rayon: float, n: int = 7, x0: np.ndarray | None = None) -> np.ndarray:
    """branche maîtresse : part du tronc à la hauteur z, monte de e0, ploie sous son poids, se redresse au bout"""
    t = np.linspace(0, 1, n)
    h = L * t * math.cos(e0)
    y = z + L * (math.sin(e0) * t - chute * t**1.7 + releve * t**3.2)
    w = L * 0.05 * np.sin(t * 4 + az * 7) * t
    P = np.stack([h * math.cos(az) - w * math.sin(az), h * math.sin(az) + w * math.cos(az), y], 1)
    if x0 is not None:
        P[:, :2] += x0[:2]
    if rayon > 0:
        b.tube(P, np.linspace(rayon, rayon * 0.22, n), 4 if rayon > 0.02 else 3)
    return P


def _rameaux(b: Bois, P: np.ndarray, L: float, pas: float, part: float, angle: float, pend: float, debut: float = 0.10, mini: float = 0.05) -> tuple:
    """rameaux des deux côtés d'une branche P : départs, sens, longueurs"""
    r = b.r
    n = max(2, int(L * (1 - debut) / pas))
    t = debut + (1 - debut) * (np.arange(n) + r.uniform(0, 0.8, n)) / n
    s = np.where(np.arange(n) % 2, 1, -1)
    u = t * (len(P) - 1)
    i = np.minimum(u.astype(int), len(P) - 2)
    A = P[i] + (P[i + 1] - P[i]) * (u - i)[:, None]
    T = _norme(P[i + 1] - P[i])
    c = _norme(np.cross(T, (0, 0, 1.0))) * s[:, None]
    a = angle * r.uniform(0.75, 1.2, n)
    D = _norme(T * np.cos(a)[:, None] + c * np.sin(a)[:, None] + np.array((0, 0, -1.0)) * (pend * r.uniform(0.6, 1.4, n))[:, None])
    l = np.maximum(mini, part * L * (1 - t) ** 0.75 * r.uniform(0.65, 1.2, n) + mini)
    return A, D, l


def arbre(essence: str, graine: int = 0, finesse: int = 0, isole: bool = False) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """sommets, triangles et matière (0 écorce, 1 feuillage) d'un arbre de 1 m de haut, pied à l'origine"""
    b, H = Bois(graine * 7 + ESSENCES.index(essence)), HAUT[essence]
    r = b.r
    g = (1.0, 2.1, 5.0)[finesse]  # aiguilles plus grosses et moins nombreuses de loin
    pas = (0.085, 0.15, 0.30)[finesse]
    tr = np.linspace(0, 1, 14)
    pen = r.normal(0, 0.012, 2) * H
    axe = np.stack([pen[0] * tr**2 + 0.03 * np.sin(tr * 5 + 1), pen[1] * tr**2 + 0.03 * np.sin(tr * 4), tr * H], 1)
    au = lambda z: np.array([np.interp(z, axe[:, 2], axe[:, k]) for k in range(3)])
    RA, RD, RL = [], [], []

    def garnit(P: np.ndarray, L: float, part: float, angle: float, pend: float, debut: float, tiers: float, mini: float = 0.05) -> None:
        A, D, l = _rameaux(b, P, L, pas, part, angle, pend, debut, mini)
        RA.append(A), RD.append(D), RL.append(l)
        if finesse == 2 or tiers <= 0:
            return
        for a, d, q in zip(A, D, l):  # rameaux de rameaux
            if q > 0.22:
                A2, D2, l2 = _rameaux(b, np.stack([a, a + d * q * 0.5, a + d * q + (0, 0, -0.10 * q * q)]), q, pas * 0.95, tiers, 0.85, pend * 1.2, 0.12, 0.05)
                RA.append(A2), RD.append(D2), RL.append(l2)

    if essence == "epicea":
        b.tube(axe, 0.0125 * H * (1 - tr * 0.96) ** 0.9 + 0.004, 9)
        z = (0.03 if isole else 0.13) * H
        while z < H * 0.985:
            h = z / H
            for k in range(int(r.integers(6, 10))):
                L = (0.215 if isole else 0.175) * H * (1 - h) ** 0.86 * r.uniform(0.66, 1.12) + 0.10
                if not isole and h < 0.30:
                    L *= 0.45 + 0.55 * (h / 0.30)
                P = _branche(b, z + r.uniform(-0.10, 0.10), r.uniform(0, 6.283), L, np.interp(h, [0, 0.5, 1], [-0.12, 0.10, 0.95]), np.interp(h, [0, 0.6, 1], [0.30, 0.24, 0.05]), 0.17, 0.008 + 0.010 * L if finesse < 2 or L > 1 else 0, x0=au(z))
                garnit(P, L, 0.38, 0.95, 0.42, 0.06, 0.34)
                RA.append(P[-2:-1]), RD.append(_norme(P[-1:] - P[-2:-1])), RL.append(np.array([np.linalg.norm(P[-1] - P[-2])]))
            z += np.interp(h, [0, 1], [0.36, 0.17]) * (1 if finesse < 2 else 1.35)
        RA.append(axe[-1:] - (0, 0, 0.35)), RD.append(np.array([[0, 0, 1.0]])), RL.append(np.array([0.42]))
        b.aiguilles(np.concatenate(RA), np.concatenate(RD), np.concatenate(RL), (105, 30, 11)[finesse], 0.036 * g**0.75, 0.85, 0.25, 0.16)
    elif essence == "meleze":
        b.tube(axe, 0.0130 * H * (1 - tr * 0.97) ** 0.9 + 0.004, 9)
        z = (0.08 if isole else 0.24) * H
        while z < H * 0.985:
            h = z / H
            L = (0.215 if isole else 0.180) * H * (1 - h) ** 0.72 * r.uniform(0.55, 1.12) + 0.12
            P = _branche(b, z, r.uniform(0, 6.283), L, np.interp(h, [0, 0.6, 1], [0.02, 0.22, 0.95]), np.interp(h, [0, 1], [0.24, 0.10]), 0.24, 0.007 + 0.009 * L if finesse < 2 or L > 1 else 0, x0=au(z))
            garnit(P, L, 0.32, 1.0, 0.75, 0.08, 0.28)
            RA.append(P[-2:-1]), RD.append(_norme(P[-1:] - P[-2:-1])), RL.append(np.array([np.linalg.norm(P[-1] - P[-2])]))
            z += r.uniform(0.02, 0.085) * (1 if finesse < 2 else 1.5)
        A, D, L = np.concatenate(RA), np.concatenate(RD), np.concatenate(RL)
        b.aiguilles(A, D, L, (105, 30, 11)[finesse], 0.036 * g**0.75, 1.15, 0.0, 0.45)
    elif essence == "pin":
        b.tube(axe * (1, 1, 0.94), 0.0150 * H * (1 - tr * 0.90) ** 0.8 + 0.006, 9)
        for z in np.sort(np.r_[r.uniform(0.40 if not isole else 0.28, 0.92, 46), r.uniform(0.78, 0.985, 22)]) * H:
            h = z / H
            L = 0.23 * H * (1 - max(0, h - 0.42) / 0.60) ** 0.55 * r.uniform(0.45, 1.1) + 0.2
            P = _branche(b, z * 0.97, r.uniform(0, 6.283), L, np.interp(h, [0.4, 1], [0.12, 0.95]), 0.05, 0.16, 0.012 + 0.014 * L, 8, au(z))
            A, D, l = _rameaux(b, P, L, 0.13, 0.46, 0.80, -0.28, 0.26, 0.16)
            RA.append(P[-3:-1]), RD.append(_norme(P[-2:] - P[-3:-1])), RL.append(np.linalg.norm(P[-2:] - P[-3:-1], axis=1))
            for a, d, q in zip(A, D, l):
                Q = np.stack([a, a + d * q * 0.55, a + d * q + (0, 0, 0.10 * q)])
                if finesse < 2:
                    b.tube(Q, np.array([0.008, 0.006, 0.004]), 3)
                m = max(3, int(q / (0.075, 0.10, 0.20)[finesse]))
                a2 = Q[0] + (Q[-1] - Q[0]) * r.uniform(0.35, 1.0, (m, 1))
                RA.append(a2), RD.append(_norme(np.repeat(d[None], m, 0) * 0.8 + r.normal(0, 0.55, (m, 3)) + (0, 0, 0.5))), RL.append(r.uniform(0.10, 0.22, m))
        b.aiguilles(np.concatenate(RA), np.concatenate(RD), np.concatenate(RL), (260, 80, 26)[finesse], 0.066 * g**0.7, 0.75)
    else:
        # feuillu : un houppier de bouquets de feuilles, chacun porté par sa branche
        zc, rx, rz = 0.60 * H, 0.265 * H * (1.15 if isole else 0.9), 0.375 * H
        b.tube(axe * (1, 1, 0.80), 0.0135 * H * (1 - tr * 0.85) ** 0.8 + 0.006, 8)
        n = (230, 130, 60)[finesse]
        d = _norme(r.normal(0, 1, (n, 3)))
        c = np.array((0, 0, zc)) + d * (r.uniform(0.25, 1.0, n) ** 0.45)[:, None] * (rx, rx, rz) * (1 + 0.16 * np.sin(d @ r.normal(0, 3.2, (3, 3)) + r.uniform(0, 6, 3)).sum(1) / 1.5)[:, None]
        c[:, :2] *= np.interp(c[:, 2], [zc - rz, zc, zc + rz], [0.75, 1.05, 0.80])[:, None]
        for k in range(n):
            z0 = min(0.78 * H, max(0.20 * H, c[k, 2] - 0.55 * np.linalg.norm(c[k, :2]) - r.uniform(0.02, 0.12) * H))
            p0 = au(z0 / 0.80) * (1, 1, 0.80)
            if finesse < 2 and k < 110:
                m = (p0 + c[k]) / 2 + (0, 0, -0.03 * H) + r.normal(0, 0.012 * H, 3)
                t = np.linspace(0, 1, 6)[:, None]
                b.tube((1 - t) ** 2 * p0 + 2 * t * (1 - t) * m + t * t * c[k], np.linspace(0.0042, 0.0010, 6) * H, 4)
        m = (150, 62, 24)[finesse]
        X = np.repeat(c, m, 0) + r.normal(0, 1, (n * m, 3)) * (0.040 * H, 0.040 * H, 0.030 * H)
        b.feuilles(X, math.sqrt(SURFACE["feuillu"] / len(X) / 0.38 / 0.90))
        V, F, m = b.fin(H, 0)
        return V, F, m
    return b.fin(H, SURFACE[essence] * (1.35 if isole else 1.0))


def matieres(nom: str, neige: bool = False):
    """écorce et feuillage d'une essence pour Cycles : nuance propre à chaque arbre, lumière qui traverse les aiguilles"""

    out = []
    for k, (col, tr) in enumerate(((ECORCE[nom], 0.0), ((HIVER if neige else FEUILLE)[nom], 0.15 if neige else 0.42))):
        m = bpy.data.materials.new(f"arbre-{nom}-{k}")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        N, K = nt.nodes.new, nt.links.new
        o, d = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfDiffuse")
        inf = N("ShaderNodeObjectInfo")
        hsv = N("ShaderNodeHueSaturation")
        hsv.inputs["Color"].default_value = (*col, 1)
        for prise, a, b_ in (("Hue", 0.485, 0.512), ("Value", 0.70, 1.35), ("Saturation", 0.80, 1.15)):
            mr = N("ShaderNodeMapRange")
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = a, b_
            mm = N("ShaderNodeMath")
            mm.operation = "FRACT"
            mu = N("ShaderNodeMath")
            mu.operation = "MULTIPLY"
            mu.inputs[1].default_value = dict(Hue=1.0, Value=7.31, Saturation=13.7)[prise]
            K(inf.outputs["Random"], mu.inputs[0]), K(mu.outputs[0], mm.inputs[0]), K(mm.outputs[0], mr.inputs["Value"]), K(mr.outputs[0], hsv.inputs[prise])
        coul = hsv.outputs[0]
        if neige:  # neige accrochée par paquets, plus épaisse sur les conifères
            c3, no = N("ShaderNodeTexCoord"), N("ShaderNodeTexNoise")
            no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 26, 3
            mr, mx = N("ShaderNodeMapRange"), N("ShaderNodeMixRGB")
            fort = 0.75 if nom in ("epicea", "pin") else 0.35
            for q, v in zip(mr.inputs[1:5], (0.50, 0.66, 0.0, fort)):
                q.default_value = v
            mx.inputs[2].default_value = (0.80, 0.83, 0.88, 1)
            K(c3.outputs["Object"], no.inputs["Vector"]), K(no.outputs[0], mr.inputs[0]), K(mr.outputs[0], mx.inputs[0]), K(coul, mx.inputs[1])
            coul = mx.outputs[0]
        K(coul, d.inputs[0])
        s = d
        if tr:
            t, mx = N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader")
            g = N("ShaderNodeMixRGB")
            g.blend_type = "MULTIPLY"
            g.inputs[0].default_value = 1
            g.inputs[2].default_value = (1.25, 1.35, 0.55, 1)
            K(coul, g.inputs[1]), K(g.outputs[0], t.inputs[0])
            mx.inputs[0].default_value = tr
            K(d.outputs[0], mx.inputs[1]), K(t.outputs[0], mx.inputs[2])
            s = mx
        K(s.outputs[0], o.inputs[0])
        out.append(m)
    return out


_FAITS: dict = {}


def modele(nom: str, graine: int, finesse: int, isole: bool = False, neige: bool = False):
    """maillage Blender d'un arbre de 1 m, fabriqué une fois"""

    c = (nom, graine, finesse, isole, neige)
    if c not in _FAITS:
        V, F, m = arbre(nom, graine, finesse, isole)
        me = bpy.data.meshes.new(f"arbre-{nom}{graine}-{finesse}")
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype("f4").ravel())
        me.loops.add(len(F) * 3)
        me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 3, 3, dtype="i4"))
        me.polygons.foreach_set("material_index", m.astype("i4"))
        me.update()
        if (nom, neige) not in _FAITS:
            _FAITS[nom, neige] = matieres(nom, neige)
        for x in _FAITS[nom, neige]:
            me.materials.append(x)
        _FAITS[c] = me
    return _FAITS[c]


def plante(P: np.ndarray, nom: str, graine: int, finesse: int, collection, isole: bool = False, rnd=None, neige: bool = False) -> None:
    """pose un même modèle en chaque point de P (x, y, z, hauteur) : une facette horizontale par arbre, que Blender remplace par l'arbre tourné et mis à l'échelle"""

    if not len(P):
        return
    rnd = rnd or np.random.default_rng(graine)
    a = rnd.uniform(0, 6.283, len(P))
    d = P[:, 3:4] / 2
    c, s = np.cos(a)[:, None] * d, np.sin(a)[:, None] * d
    Z = P[:, 2:3]
    V = np.stack([np.c_[P[:, :1] + x * c - y * s, P[:, 1:2] + x * s + y * c, Z] for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3)
    me = bpy.data.meshes.new(f"pose-{nom}{graine}-{finesse}")
    me.from_pydata(V.tolist(), [], np.arange(len(V)).reshape(-1, 4).tolist())
    o = bpy.data.objects.new(me.name, me)
    collection.objects.link(o)
    e = bpy.data.objects.new(f"m-{nom}{graine}-{finesse}", modele(nom, graine, finesse, isole, neige))
    collection.objects.link(e)
    e.parent = o
    o.instance_type, o.use_instance_faces_scale, o.instance_faces_scale = "FACES", True, 1.0
    o.show_instancer_for_render = False


PRE = (0.083, 0.133, 0.034)  # vert moyen d'un brin d'été, linéaire : les brins se font de l'ombre, un pré entier est 40 % plus sombre


def touffes(graine: int, cote: float = 4.0, par_m2: float = 14, brins: int = 9, gros: float = 1.0):
    """carré de prairie à poser sur le sol : touffes d'herbe de hauteurs inégales, un brin = un ou deux triangles, quelques tiges sèches"""
    c = ("pre", graine, cote, par_m2, brins, gros)
    if c in _FAITS:
        return _FAITS[c]
    r = np.random.default_rng(graine)
    n = int(cote * cote * par_m2)
    p = r.uniform(-cote / 2, cote / 2, (n, 2))
    h = (0.09 + 0.16 * r.random(n) ** 2 + 0.05 * np.sin(p[:, 0] * 2.1 + graine) * np.sin(p[:, 1] * 1.7)) * gros**0.5
    i = np.repeat(np.arange(n), brins)
    a = r.uniform(0, 6.283, len(i))
    e = r.uniform(0, 0.055, len(i)) * gros
    X = np.c_[p[i, 0] + np.cos(a) * e, p[i, 1] + np.sin(a) * e, np.full(len(i), -0.01)]
    H = h[i] * r.uniform(0.55, 1.25, len(i))
    sec = r.random(len(i)) < 0.10
    H = np.where(sec, H * 1.6 + 0.08, H)
    b = r.uniform(0.15, 0.75, len(i))
    d = np.c_[np.cos(a), np.sin(a)] * (H * b)[:, None]
    l = np.where(sec, 0.0035, r.uniform(0.004, 0.009, len(i))) * gros
    t = a + r.uniform(0.8, 2.3, len(i))
    c2 = np.c_[np.cos(t), np.sin(t), np.zeros(len(i))] * l[:, None]
    m = X + np.c_[d * 0.35, H * 0.62]
    s = X + np.c_[d, H]
    V = np.stack([X - c2, X + c2, m + c2 * 0.7, m - c2 * 0.7, s], 1).reshape(-1, 3)
    k = np.arange(len(i))[:, None] * 5
    F = np.concatenate([k + (0, 1, 2), k + (0, 2, 3), k + (3, 2, 4)]).reshape(-1, 3)
    me = bpy.data.meshes.new("pre")
    me.vertices.add(len(V)), me.vertices.foreach_set("co", V.astype("f4").ravel())
    me.loops.add(F.size), me.loops.foreach_set("vertex_index", F.astype("i4").ravel())
    me.polygons.add(len(F)), me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3, dtype="i4"))
    me.update()
    me.materials.append(bpy.data.materials.get("brins") or brins_())
    _FAITS[c] = me
    return me


def brins_():
    """herbe : chaque brin a sa nuance, du vert à la paille ; la lumière le traverse"""
    m = bpy.data.materials.new("brins")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, K = nt.nodes.new, nt.links.new
    g, q, d, t, x, o = N("ShaderNodeNewGeometry"), N("ShaderNodeValToRGB"), N("ShaderNodeBsdfDiffuse"), N("ShaderNodeBsdfTranslucent"), N("ShaderNodeMixShader"), N("ShaderNodeOutputMaterial")
    e = q.color_ramp.elements
    e[0].position, e[0].color, e[1].position, e[1].color = 0.0, (PRE[0] * 0.75, PRE[1] * 0.80, PRE[2] * 0.8, 1), 1.0, (0.30, 0.245, 0.120, 1)
    for p, c in ((0.55, (PRE[0] * 1.1, PRE[1] * 1.12, PRE[2] * 1.05, 1)), (0.86, (PRE[0] * 1.9, PRE[1] * 1.6, PRE[2] * 1.6, 1))):
        k = e.new(p)
        k.color = c
    K(g.outputs["Random Per Island"], q.inputs[0]), K(q.outputs[0], d.inputs[0]), K(q.outputs[0], t.inputs[0])
    x.inputs[0].default_value = 0.40
    K(d.outputs[0], x.inputs[1]), K(t.outputs[0], x.inputs[2]), K(x.outputs[0], o.inputs[0])
    return m


def pose(P: np.ndarray, N_: np.ndarray, me, collection, rnd, taille: float = 1.0) -> None:
    """pose un même maillage aux points P, debout sur les normales N_, tourné au hasard"""
    if not len(P):
        return
    a = rnd.uniform(0, 6.283, len(P))
    n = _norme(N_)
    u = _norme(np.cross(np.c_[-np.sin(a), np.cos(a), 0 * a], n))
    v = np.cross(n, u)
    q = taille / 2
    V = np.stack([P + (x * u + y * v) * q for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3)
    m = bpy.data.meshes.new("pose")
    m.from_pydata(V.tolist(), [], np.arange(len(V)).reshape(-1, 4).tolist())
    o, e = bpy.data.objects.new("pose", m), bpy.data.objects.new("pose-m", me)
    collection.objects.link(o), collection.objects.link(e)
    e.parent = o
    o.instance_type, o.use_instance_faces_scale, o.instance_faces_scale = "FACES", True, 1.0
    o.show_instancer_for_render = False


def planche(hiver: bool, S: int = 224) -> None:
    """quatre épicéas et quatre feuillus vus de la maison, un par colonne (IMAGES_ARBRES), fond transparent : assets/textures/projet_arbres/<saison>.webp. Vus vers le sud,
    où est la plupart des arbres. Même soleil et même ciel que pipeline/scene.py ; valeurs divisées par 2,07, l'échelle du panorama (LOIN dans app.js et photos.py, PAYSAGE dans sortie.py)"""
    import cv2
    import mathutils
    from PIL import Image

    sys.path.insert(0, RACINE + "/core/model")
    sys.path.insert(0, RACINE + "/pipeline")
    from arbres_proches import HAUTEUR, IMAGES_ARBRES, LARGEUR
    from sortie import PAYSAGE

    sc, n = bpy.context.scene, len(IMAGES_ARBRES)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    eclaire(sc, (0.80, 0.83, 0.88) if hiver else (0.075, 0.110, 0.030))
    out = np.zeros((2 * S, n * S, 4), "f4")
    q = sc.render
    q.engine, sc.cycles.samples, sc.cycles.use_denoising, q.threads_mode, q.threads, q.film_transparent = "CYCLES", 24, True, "FIXED", int(os.environ.get("MAISON_THREADS", 4)), True
    q.resolution_x, q.resolution_y, q.image_settings.file_format, q.image_settings.color_depth, q.image_settings.color_mode = round(S * 3 * LARGEUR / HAUTEUR), S * 3, "OPEN_EXR", "32", "RGBA"
    for i, (essence, graine) in enumerate(IMAGES_ARBRES):
        h = 12.0 if essence == "epicea" else 7.0
        col = bpy.data.collections.new(f"a{i}")
        sc.collection.children.link(col)
        plante(np.array([[0, 0, 0, h]]), essence, graine, 0, col, True, np.random.default_rng(i), hiver)
        d = mathutils.Vector((0, 1, 0))
        c = bpy.data.cameras.new("c")
        o = bpy.data.objects.new("c", c)
        col.objects.link(o)
        sc.camera = o
        c.type, c.ortho_scale, c.clip_end = "ORTHO", HAUTEUR * h, 500
        o.location, o.rotation_euler = d * 100 + mathutils.Vector((0, 0, (HAUTEUR / 2 - 0.02) * h)), d.to_track_quat("Z", "Y").to_euler()
        q.filepath = RACINE + f"/.cache/arbre{i}.exr"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(q.filepath)
        a = np.empty(im.size[0] * im.size[1] * 4, "f4")
        im.pixels.foreach_get(a)
        a = cv2.resize(a.reshape(3 * S, -1, 4)[::-1], (S, 2 * S), interpolation=cv2.INTER_AREA)
        bpy.data.images.remove(im)
        os.remove(q.filepath)
        out[:, i * S : (i + 1) * S] = a
        sc.collection.children.unlink(col)
    al = out[..., 3:]
    c = out[..., :3] / np.maximum(al, 1e-3) / 2.07 * PAYSAGE["hiver" if hiver else "ete"]
    # couleur prolongée sous les bords transparents : pas de liseré noir dans les réductions
    for r in (1.5, 6, 25):
        g = cv2.GaussianBlur(al[..., 0], (0, 0), r)[..., None]
        c = np.where(al > 0.02, c, np.where(g > 1e-3, cv2.GaussianBlur(c * al, (0, 0), r) / np.maximum(g, 1e-3), c))
    c = np.clip(np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055), 0, 1)
    os.makedirs(RACINE + "/assets/textures/projet_arbres", exist_ok=True)
    f = RACINE + f"/assets/textures/projet_arbres/{'hiver' if hiver else 'ete'}.webp"
    Image.fromarray((np.concatenate([c, al], 2).clip(0, 1) * 255 + 0.5).astype("u1")).save(f, quality=90, method=6, exact=True)
    print(f, os.path.getsize(f) >> 10, "Ko")


def eclaire(sc, sol: tuple) -> None:
    """ciel uni, soleil de scene.py et grand sol de la couleur des prés ou de la neige"""
    import mathutils

    me = bpy.data.meshes.new("sol")
    me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("sol")
    m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*sol, 1)
    me.materials.append(m)
    o = bpy.data.objects.new("sol", me)
    o.visible_camera = False
    sc.collection.objects.link(o)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    b.inputs[0].default_value, b.inputs[1].default_value = (0.72, 0.98, 1.42, 1), 1.0
    l = bpy.data.lights.new("s", "SUN")
    l.energy, l.angle, l.color = 22, 0.02, (1, 0.93, 0.82)
    o = bpy.data.objects.new("s", l)
    sc.collection.objects.link(o)
    e, a = math.radians(33), math.radians(22)
    o.rotation_euler = mathutils.Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))).to_track_quat("Z", "Y").to_euler()


def essai(f: str) -> None:
    """toutes les essences, isolées et en forêt, côte à côte"""
    import mathutils

    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    x = -21.0
    for nom in ESSENCES:
        for g, iso in ((0, True), (0, False), (1, False)):
            plante(np.array([[x, 0, 0, HAUT[nom]]]), nom, 1 + iso, g, sc.collection, iso)
            x += 5.0 if nom != "feuillu" else 6.5
    eclaire(sc, (0.075, 0.110, 0.030))
    sc.objects["sol"].visible_camera = True
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    sc.collection.objects.link(o)
    sc.camera = o
    o.location, c.lens = (8, -62, 3.0), 32
    o.rotation_euler = (mathutils.Vector((8, 0, 8.0)) - o.location).to_track_quat("-Z", "Y").to_euler()
    q = sc.render
    q.engine, sc.cycles.samples, sc.cycles.use_denoising, q.threads_mode, q.threads = "CYCLES", 48, True, "FIXED", 4
    q.resolution_x, q.resolution_y, q.filepath, q.image_settings.file_format = 1600, 620, f, "JPEG"
    sc.view_settings.view_transform, sc.view_settings.exposure = "AgX", -0.6
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if sys.argv[1] == "--planche":
        for s_ in [q for q in ("ete", "hiver") if q in sys.argv] or ("ete", "hiver"):
            planche(s_ == "hiver")
    else:
        essai(sys.argv[1])
