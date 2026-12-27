"""Aucune paroi manquante : depuis chaque pièce, le premier objet rencontré doit montrer sa face avant.

L'application n'affiche que la face avant des surfaces : une face oubliée ou retournée laisse voir au travers.
Deux passes : portes fermées, puis portes retirées (vues d'une pièce à l'autre).
Usage : python tests/test_parois.py [pièce…]   (toutes par défaut, moins d'une minute)
"""
import collections
import os
import sys

import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [R + "/pipeline", R + "/core/model"]
import bpy  # noqa: F401  (rend mathutils disponible)
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from sortie import lire_geometrie

DEUX_FACES = {"voile"}  # matières affichées des deux côtés dans l'application
VISIBLES = dict(G="GX", A="AX", B="BCX", C="BCX", X="GABCX")  # étages affichés pendant la visite (standalone/src/app.js, montre)
RAYONS, SEUIL = 1500, 10  # rayons par point de vue ; nombre de rayons fautifs à partir duquel un défaut est signalé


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
    return BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True), N, src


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
            A, N, src = scene(G, zones, portes)
            for z, i, P in L:
                P = [p for p in P if not enferme(A, p)]
                vus = collections.defaultdict(list)
                n += len(P)
                for p in P:
                    o = Vector(p)
                    for d in D:
                        q, _n, t, _l = A.ray_cast(o, Vector(d))
                        if t is None:
                            if z != "X" and portes:
                                vus["(rien)", "vide"].append((p, tuple(d)))
                        elif N[t] @ d > 0 and src[t][1] not in DEUX_FACES and src[t][0] >= 0 and not src[t][1].startswith("ph:"):
                            vus[src[t]].append((p, tuple(np.round(q, 2))))
                for (ob, m), V in sorted(vus.items(), key=lambda q: -len(q[1])):
                    if len(V) >= SEUIL:
                        fautes += 1
                        Q = np.array([x[1] for x in V], float).round(2)
                        print(f"{i:22s} {'portes fermées' if portes else 'sans les portes'} | {G['noms'][ob] if isinstance(ob, int) else ob} / {m} : {len(V)} rayons, de {Q.min(0).tolist()} à {Q.max(0).tolist()}, vu de {V[0][0]}")
    print(f"{n} points de vue, " + ("parois complètes" if not fautes else f"{fautes} défauts possibles"))
    return 1 if fautes else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
