"""Coussins, oreillers et assises gonflés par simulation de tissu (Blender), enregistrés une fois pour toutes dans assets/tissus.npz.

Aucune source extérieure. Chaque forme est centrée sur l'origine, à sa taille de fabrication ; le modèle la met à l'échelle (core/model/tissus.py).
Plusieurs variantes par forme : deux coussins voisins ne sont jamais identiques. Usage : python pipeline/tissus.py   (1 à 2 minutes)
"""
import math
import os
import sys
import time

import bpy
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sc = bpy.context.scene


def boite(w: float, d: float, h: float, pas: float, nz: int) -> tuple[np.ndarray, list, np.ndarray]:
    """boîte fermée quadrillée : sommets, faces, et les deux coutures (dessous, dessus) en suites de sommets"""
    nx, ny = max(4, round(w / pas)), max(4, round(d / pas))
    ix: dict[tuple, int] = {}
    F = []
    S = lambda i, j, k: ix.setdefault((i, j, k), len(ix))
    for k in (0, nz):
        for i in range(nx):
            for j in range(ny):
                q = [S(i, j, k), S(i + 1, j, k), S(i + 1, j + 1, k), S(i, j + 1, k)]
                F.append(q if k else q[::-1])
    for k in range(nz):
        for i in range(nx):
            F += [[S(i, 0, k), S(i + 1, 0, k), S(i + 1, 0, k + 1), S(i, 0, k + 1)], [S(i + 1, ny, k), S(i, ny, k), S(i, ny, k + 1), S(i + 1, ny, k + 1)]]
        for j in range(ny):
            F += [[S(0, j + 1, k), S(0, j, k), S(0, j, k + 1), S(0, j + 1, k + 1)], [S(nx, j, k), S(nx, j + 1, k), S(nx, j + 1, k + 1), S(nx, j, k + 1)]]
    c = np.array(list(ix), float)
    P = c / (nx, ny, nz) - 0.5
    # coins arrondis en plan
    r = 0.10
    u, v = np.abs(P[:, 0]) * w - (w / 2 - r * w), np.abs(P[:, 1]) * d - (d / 2 - r * w)
    P = P * (w, d, h)
    m = (u > 0) & (v > 0)
    f = np.maximum(u, v) / np.maximum(np.hypot(u, v), 1e-9)
    P[m, 0] = np.sign(P[m, 0]) * (w / 2 - r * w + u[m] * f[m])
    P[m, 1] = np.sign(P[m, 1]) * (d / 2 - r * w + v[m] * f[m])
    tour = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    return P, F, np.array([[ix[(i, j, k)] for i, j in tour] for k in (0, nz)])


def simule(P: np.ndarray, F: list, graine: int, images: int, pression: float, raideur: float, flexion: float, retrait: float, pesanteur: float, fixe: np.ndarray | None = None, bosses: float = 0.004) -> np.ndarray:
    rnd = np.random.default_rng(graine)
    k = rnd.normal(0, 1, (6, 3)) * (9, 9, 5)
    a = rnd.uniform(0, 6.28, 6)
    P = P + (np.sin(P @ k.T + a).sum(1) / 6 * bosses)[:, None] * rnd.normal(0, 1, 3)
    me = bpy.data.meshes.new("t")
    me.from_pydata(P.tolist(), [], F)
    o = bpy.data.objects.new("t", me)
    sc.collection.objects.link(o)
    m = o.modifiers.new("c", "CLOTH")
    s = m.settings
    s.quality, s.mass, s.air_damping = 7, 0.25, 3
    s.tension_stiffness = s.compression_stiffness = raideur
    s.shear_stiffness, s.bending_stiffness = raideur * 0.35, flexion
    s.tension_damping = s.compression_damping = s.shear_damping = 12
    s.use_pressure, s.uniform_pressure_force = True, pression
    s.shrink_min = retrait
    s.effector_weights.gravity = pesanteur
    m.collision_settings.use_self_collision = False
    m.collision_settings.use_collision = False
    if fixe is not None:
        g = o.vertex_groups.new(name="p")
        g.add(np.nonzero(fixe)[0].tolist(), 1, "REPLACE")
        s.vertex_group_mass, s.pin_stiffness = "p", 1.0
    sc.frame_start, sc.frame_end, m.point_cache.frame_end = 1, images, images
    for f in range(1, images + 1):
        sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    Q = np.empty(len(e.vertices) * 3)
    e.vertices.foreach_get("co", Q)
    bpy.data.objects.remove(o)
    sc.frame_set(1)
    return Q.reshape(-1, 3)


def main() -> None:
    #      largeur, profondeur, épaisseur, maille, rangs, images, pression, raideur, flexion, retrait, pesanteur, fond fixe, variantes
    FORMES = dict(
        assise=(0.60, 0.68, 0.135, 0.030, 5, 34, 2.6, 16, 0.6, -0.03, 0.15, True, 3),
        dossier=(0.60, 0.42, 0.115, 0.028, 5, 36, 2.6, 15, 0.45, -0.04, 0.5, False, 3),
        coussin=(0.45, 0.45, 0.022, 0.0165, 2, 40, 5.0, 9, 0.12, 0.0, 0.2, False, 3),
        oreiller=(0.62, 0.62, 0.026, 0.0225, 2, 40, 4.2, 9, 0.12, 0.0, 0.3, False, 2),
        couette=(0.92, 1.38, 0.040, 0.034, 2, 46, 1.5, 8, 0.45, -0.085, 0.25, True, 2),
        repli=(0.92, 0.30, 0.034, 0.030, 2, 40, 1.3, 8, 0.40, -0.075, 0.25, True, 2),
    )
    choix = sys.argv[1].split(",") if len(sys.argv) > 1 else list(FORMES)
    f = R + "/assets/tissus.npz"
    out = dict(np.load(f)) if os.path.exists(f) else {}
    for nom in choix:
        w, d, h, pas, nz, images, pression, raideur, flexion, retrait, pes, fond, n = FORMES[nom]
        for i in range(n):
            t = time.time()
            P, F, g = boite(w, d, h, pas, nz)
            Q = simule(P, F, 1798 + 13 * i, images, pression, raideur, flexion, retrait, pes, (P[:, 2] < -h / 2 + 1e-6) if fond else None)
            Q -= (Q.max(0) + Q.min(0)) / 2
            # v : sommets gonflés, r : les mêmes à plat (fil du tissu), f : faces, g : coutures
            out[f"{nom}{i}.v"], out[f"{nom}{i}.r"], out[f"{nom}{i}.f"], out[f"{nom}{i}.g"] = Q.astype("f4"), P.astype("f4"), np.array(F, "u2"), g.astype("u2")
            print(nom, i, len(Q), "sommets", np.round(np.ptp(Q, axis=0), 3), round(time.time() - t, 1), "s", flush=True)
    np.savez_compressed(f, **out)
    print(f, os.path.getsize(f) >> 10, "Ko")


if __name__ == "__main__":
    main()
