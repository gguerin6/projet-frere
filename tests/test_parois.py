"""Aucune paroi manquante : depuis chaque pièce, le premier objet rencontré doit montrer sa face avant.

L'application n'affiche que la face avant des surfaces : une face oubliée ou retournée laisse voir au travers.
Deux passes : portes fermées, puis portes retirées (vues d'une pièce à l'autre).
Aucune face non plus ne doit en recouvrir une autre dans le même plan : les images calculées y font une tache noire, l'application scintille.
Usage : python tests/test_parois.py [pièce…]   (toutes par défaut, une minute environ)
"""
import collections
import os
import sys

import numpy as np
import shapely

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [R + "/pipeline", R + "/core/model"]
import bpy  # noqa: F401  (rend mathutils disponible)
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from sortie import lire_geometrie

DEUX_FACES = {"voile"}  # matières affichées des deux côtés dans l'application
VISIBLES = dict(G="GX", A="AX", B="BCX", C="BCX", X="GABCX")  # étages affichés pendant la visite (standalone/src/app.js, montre)
RAYONS, SEUIL = 1500, 10  # rayons par point de vue ; nombre de rayons fautifs à partir duquel un défaut est signalé
RECOUVRE = 2e-3  # m² ; plus petit, un recouvrement ne se voit pas
SOUPLES, PLIS = {"linblanc", "linvert", "linocre", "lin", "sofa", "sofa2", "teddy", "tartan", "bleu", "rouge"}, 0.01  # tissus simulés : au creux d'un pli serré, l'envers peut toucher ; toléré jusqu'à 1 % des rayons reçus


def direction(n: int) -> np.ndarray:
    """n directions réparties sur la sphère (spirale de Fibonacci)"""
    i = np.arange(n) + 0.5
    z, a = 1 - 2 * i / n, np.pi * (1 + 5**0.5) * i
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def scene(G: dict, zones: str, portes: bool) -> tuple[BVHTree, np.ndarray, list]:
    """arbre de tous les triangles affichés, vitrages compris ; portes : vantaux présents, en position fermée"""
    V, T, src, n = [], [], [], 0
    for k, o in G["obj"].items():
        d = G["dyns"].get(k[1:]) if k[0] == "D" else None
        z = d["zone"] if d else k[1]
        if z not in zones or d and not portes:
            continue
        P = np.asarray(o["P"], float) + (np.array(d["pivot"]) if d else 0)
        ok = np.ones(len(o["T"]), bool)
        if o["grp"] is not None:
            ok &= np.asarray(o["grp"])[o["tp"]] != "cap"
        t = np.asarray(o["T"])[ok]
        V.append(P)
        T.append(t + n)
        n += len(P)
        mi, ob = np.asarray(o["mi"])[o["tp"]][ok], np.asarray(o["ob"])[o["tp"]][ok]
        src += [(int(b), o["mats"][int(a)]) for a, b in zip(mi, ob)]
    for s in G["specials"]:
        if s["zone"] not in zones or s.get("dyn") and not portes:
            continue
        V.append(np.asarray(s["P"], float))
        T.append(np.array([[0, 1, 2], [0, 2, 3]]) + n)
        n += 4
        src += [(-1, "vitre")] * 2
    V, T = np.concatenate(V), np.concatenate(T)
    N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True), N, src, V[T]


def superposees(G: dict, zones: str) -> dict:
    """faces qui se recouvrent dans le même plan et du même côté, là où on peut les voir : {paire d'objets et de matières : [m², endroit]}.
    Les maisons voisines, vues de loin, ne comptent pas"""
    A, N, src, Q = scene(G, zones, True)
    s = np.linalg.norm(N, axis=1)
    i = np.flatnonzero(s > 1.6e-4)  # les triangles de moins d'un centimètre carré ne comptent pas
    n = N[i] / s[i][:, None]
    plan = np.c_[np.round(n * 400), np.round((n * Q[i, 0]).sum(1) * 4000)].astype("i8") @ np.array([73856093, 19349663, 83492791, 2654435761])  # même plan au quart de millimètre
    ordre = np.argsort(plan)
    bornes = np.flatnonzero(np.r_[True, np.diff(plan[ordre]) != 0, True])
    vues = collections.defaultdict(lambda: [0.0, None])
    for a, b in zip(bornes, bornes[1:]):
        if b - a < 2:
            continue
        k, m = i[ordre[a:b]], n[ordre[a]]
        U = np.cross(m, (0, 0, 1.0) if abs(m[2]) < 0.9 else (1.0, 0, 0))
        U /= np.linalg.norm(U)
        X = np.stack([Q[k] @ U, Q[k] @ np.cross(m, U)], -1)
        F = shapely.polygons(np.concatenate([X, X[:, :1]], 1))
        u, v = shapely.STRtree(F).query(F, predicate="intersects")
        u, v = u[u < v], v[u < v]
        C = shapely.intersection(F[u], F[v])
        for x, y, c in zip(k[u], k[v], C):
            if c.area < 1e-5 or "vitre" in (src[x][1], src[y][1]) or any(G["noms"][src[q][0]].startswith(("ext-environs", "ext-neige", "ext-voisin")) for q in (x, y)):
                continue
            g = c.representative_point()
            p = Vector(U * g.x + np.cross(m, U) * g.y + m * (m @ Q[x, 0] + 3e-4))
            if any(N[t] @ m < 0 for _p, _n, t, _d in A.find_nearest_range(p, 2e-3)):  # au contact d'une autre surface
                continue
            libre = False  # ou dans l'épaisseur d'un mur ou d'un meuble : personne ne la voit
            for d in (m, m + U, m - U, m + np.cross(m, U), m - np.cross(m, U)):
                _q, _n, t, loin = A.ray_cast(p, Vector(d))
                libre |= t is None or N[t] @ d < 0 and loin > 0.03
            if libre:
                w = vues[tuple(sorted(f"{G['noms'][src[q][0]]} / {src[q][1]}" for q in (x, y)))]
                w[0] += c.area
                w[1] = w[1] or tuple(np.round(p, 2))
    return {q: w for q, w in vues.items() if w[0] > RECOUVRE}


def points(G: dict, z: str, id: str, rects: list) -> list[tuple]:
    """points de vue d'une pièce, là où l'on peut se tenir : au sol, hors des meubles, à hauteur d'œil"""
    S = [b for b in G["solids"] if isinstance(b, list)]
    h0, L = G["ZH"][z], []
    for x0, y0, x1, y1 in rects:
        for x in np.linspace(x0, x1, max(2, int((x1 - x0) / 0.8)) + 1):
            for y in np.linspace(y0, y1, max(2, int((y1 - y0) / 0.8)) + 1):
                x_, y_ = float(min(max(x, x0 + 0.22), x1 - 0.22)), float(min(max(y, y0 + 0.22), y1 - 0.22))
                h = max((altitude(f, x_, y_) for f in G["floors"] if f[0] <= x_ <= f[2] and f[1] <= y_ <= f[3] and (z == "X" or (-0.1 < f[5] - h0 < 2.95 if len(f) > 5 else abs(f[4] - h0) < 1))), default=None)
                if h is None:
                    continue
                e = min(h + 1.62, G["ridge"] - G["sl"] * abs(x_ - 5) - 0.13 if z == "C" else 99)
                if e - h > 1.0 and not any(b[0] - 0.12 < x_ < b[2] + 0.12 and b[1] - 0.12 < y_ < b[3] + 0.12 and b[4] < e and b[5] > h + 0.36 for b in S):
                    L.append((round(x_, 3), round(y_, 3), round(e, 3)))
    return sorted(set(L))


def enferme(A: BVHTree, p: tuple) -> bool:
    """vrai si le point est à l'intérieur d'un objet (gaine, poutre) : dans trois des six directions au moins, la première face tourne le dos"""
    dos = 0
    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        _q, n, t, _l = A.ray_cast(Vector(p), Vector(d))
        dos += t is not None and n @ Vector(d) > 0
    return dos >= 3


def altitude(f: list, x: float, y: float) -> float:
    """hauteur d'une surface praticable, rampe comprise (même calcul que l'application)"""
    if len(f) < 6:
        return f[4]
    t = {"x-": (f[2] - x) / (f[2] - f[0]), "x+": (x - f[0]) / (f[2] - f[0]), "y+": (y - f[1]) / (f[3] - f[1]), "y-": (f[3] - y) / (f[3] - f[1])}[f[6] if len(f) > 6 else "x-"]
    return f[4] + (f[5] - f[4]) * min(1, max(0, t))


def main(choix: list[str]) -> int:
    G = lire_geometrie()
    D = direction(RAYONS)
    pieces = collections.defaultdict(list)
    for r, i in zip(G["ROOMS"], G["ROOM_IDS"]):
        pieces[r[0], i].append(tuple(r[2:6]))
    fautes, n = 0, 0
    for zones in dict.fromkeys(VISIBLES.values()):
        L = [(z, i, points(G, z, i, q)) for (z, i), q in pieces.items() if VISIBLES[z] == zones and (not choix or i in choix)]
        for portes in (True, False) if L else ():
            A, N, src, _q = scene(G, zones, portes)
            for z, i, P in L:
                P = [p for p in P if not enferme(A, p)]
                vus, recus = collections.defaultdict(list), collections.Counter()
                n += len(P)
                for p in P:
                    o = Vector(p)
                    for d in D:
                        q, _n, t, _l = A.ray_cast(o, Vector(d))
                        if t is None:
                            if z != "X" and portes:
                                vus["(rien)", "vide"].append((p, tuple(d)))
                            continue
                        recus[src[t]] += 1
                        if N[t] @ d > 0 and src[t][1] not in DEUX_FACES and src[t][0] >= 0 and not src[t][1].startswith("ph:"):
                            vus[src[t]].append((p, tuple(np.round(q, 2))))
                for (ob, m), V in sorted(vus.items(), key=lambda q: -len(q[1])):
                    if len(V) >= SEUIL and (m not in SOUPLES or len(V) > PLIS * recus[ob, m]):
                        fautes += 1
                        Q = np.array([x[1] for x in V], float).round(2)
                        print(f"{i:22s} {'portes fermées' if portes else 'sans les portes'} | {G['noms'][ob] if isinstance(ob, int) else ob} / {m} : {len(V)} rayons sur {recus[ob, m]}, de {Q.min(0).tolist()} à {Q.max(0).tolist()}, vu de {V[0][0]}")
    for zones in ("GX", "AX", "BCX") if not choix else ():
        for (a, b), (aire, ou) in sorted(superposees(G, zones).items(), key=lambda q: -q[1][0]):
            fautes += 1
            print(f"faces superposées | {a} et {b} : {aire * 1e4:.0f} cm², vers {tuple(float(q) for q in ou)}")
    print(f"{n} points de vue, " + ("parois complètes" if not fautes else f"{fautes} défauts possibles"))
    return 1 if fautes else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
