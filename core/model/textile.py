"""Étoffes simulées une fois pour toutes : coussins, oreillers, assises, couettes et plaids.

Chaque forme est calculée par simulation de tissu à maille fine (8 à 14 mm), puis gardée dans assets/tissus.npz sous une clé tirée de sa recette : elle
n'est recalculée que si la recette change, et retombe donc au même millimètre sur toutes les machines. L'application en prend un point sur deux ou trois,
les images calculées (MAISON_FIN=1) les prennent tous. Aucune source extérieure.
"""
import hashlib
import math
import os
import time

import bpy  # avant bmesh, que ce module installe
import bmesh
import numpy as np
from mathutils import Vector as V

FICHIER = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/assets/tissus.npz"
FIN = os.environ.get("MAISON_FIN") == "1"
_T: dict = {}
SERVIES: set = set()  # formes demandées depuis le début du programme


def _table() -> dict:
    if not _T:
        _T["ok"] = True
        if os.path.exists(FICHIER):
            with np.load(FICHIER) as f:
                _T.update({k: f[k] for k in f.files})
    return _T


def range_(cle: str, P: np.ndarray) -> np.ndarray:
    """garde des points en entiers de 16 bits dans leur boîte : 0,03 mm près sur 2 m"""
    T = _table()
    a, b = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    T[cle + ".q"] = np.round((P - a) / np.maximum(b - a, 1e-9) * 65535).astype("u2")
    T[cle + ".b"] = np.array([a, b], "f4")
    t = f"{FICHIER}.{os.getpid()}.npz"
    np.savez_compressed(t, **{k: v for k, v in T.items() if k != "ok"})
    os.replace(t, FICHIER)
    return lit(cle)


def menage() -> None:
    """retire du fichier les formes que le modèle ne demande plus ; à n'appeler qu'une fois toute la maison construite"""
    T = _table()
    garde = {k: v for k, v in T.items() if k != "ok" and k.rsplit(".", 1)[0] in SERVIES}
    if garde and len(garde) < len(T) - 1:
        t = f"{FICHIER}.{os.getpid()}.npz"
        np.savez_compressed(t, **garde)
        os.replace(t, FICHIER)
        print("tissus :", (len(T) - 1 - len(garde)) // 2, "formes périmées retirées, reste", len(garde) // 2, flush=True)


def lit(cle: str) -> np.ndarray | None:
    SERVIES.add(cle)
    T = _table()
    if cle + ".q" not in T:
        return None
    a, b = T[cle + ".b"].astype(float)
    return T[cle + ".q"].astype(float) / 65535 * (b - a) + a


def cle(nom: str, *recette) -> str:
    return f"{nom}-{hashlib.sha1(repr(recette).encode()).hexdigest()[:10]}"


# ---------------------------------------------------------------- simulation
class Atelier:
    """scène vide, le temps d'une simulation : rien de ce qui s'y trouve ne touche au modèle en cours de construction"""

    def __enter__(s):
        s.avant = bpy.context.window.scene if bpy.context.window else bpy.context.scene
        s.sc = bpy.data.scenes.new("tissu")
        s.sc.render.fps = 24
        s.L = []
        return s

    def __exit__(s, *a) -> None:
        for o in s.L:
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
        bpy.data.scenes.remove(s.sc)

    def objet(s, P, F):
        me = bpy.data.meshes.new("t")
        me.from_pydata(np.asarray(P, float).tolist(), [], [list(map(int, f)) for f in F])
        o = bpy.data.objects.new("t", me)
        s.sc.collection.objects.link(o)
        s.L.append(o)
        return o

    def obstacle(s, P, F, ep: float = 0.004, frott: float = 20) -> None:
        o = s.objet(P, F)
        o.modifiers.new("c", "COLLISION")
        o.collision.thickness_outer, o.collision.thickness_inner, o.collision.cloth_friction, o.collision.damping = ep, 0.02, frott, 0.8

    def simule(s, P, F, images: int, raide: float, flexion: float, masse: float, retrait: float = 0.0, qualite: int = 7, air: float = 2, pes: float = 1.0, amorti: float = 5, pression: float = 0.0, volume: float = 0.0,
               ecart: float = 0.0, frott: float = 15, fixe=None, contact: bool = False) -> np.ndarray:
        o = s.objet(P, F)
        m = o.modifiers.new("k", "CLOTH")
        q, c = m.settings, m.collision_settings
        q.quality, q.mass, q.air_damping, q.shrink_min, q.effector_weights.gravity = qualite, masse, air, retrait, pes
        q.tension_stiffness = q.compression_stiffness = raide
        q.shear_stiffness, q.bending_stiffness = raide * 0.3, flexion
        q.tension_damping = q.compression_damping = q.shear_damping = amorti
        q.bending_damping = 0.6
        if pression or volume:  # pression relative ; avec volume, elle s'annule quand la pièce atteint (1 + pression) x volume (m³)
            q.use_pressure, q.uniform_pressure_force = True, pression
            if volume:
                q.use_pressure_volume, q.target_volume = True, volume
        c.use_collision, c.use_self_collision = ecart > 0, contact
        if ecart:
            c.distance_min, c.collision_quality, c.friction = ecart, 3, frott
        if contact:
            c.self_distance_min = max(ecart, 0.004)
        if fixe is not None and len(fixe):
            g = o.vertex_groups.new(name="p")
            g.add([int(i) for i in fixe], 1, "REPLACE")
            q.vertex_group_mass = "p"
        s.sc.frame_start, s.sc.frame_end, m.point_cache.frame_end = 1, images, images
        for f in range(1, images + 1):
            s.sc.frame_set(f)
        e = o.evaluated_get(s.sc.view_layers[0].depsgraph)
        me = e.to_mesh()
        Q = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", Q)
        e.to_mesh_clear()
        return Q.reshape(-1, 3)


def boite_ronde(w: float, l: float, h: float, r: float = 0.05) -> tuple[np.ndarray, list]:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = V((v.co.x * w, v.co.y * l, v.co.z * h + h / 2))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=4, profile=0.5, affect="EDGES")
    bm.verts.index_update()
    P, F = np.array([v.co for v in bm.verts]), [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return P, F


def grille(nx: int, ny: int) -> list:
    N = nx + 1
    return [(j * N + i, j * N + i + 1, j * N + N + i + 1, j * N + N + i) for j in range(ny) for i in range(nx)]


def normales(G: np.ndarray) -> np.ndarray:
    n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0))
    return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)


def envers(G: np.ndarray, bord: int, ep: tuple = (0.004, 0.030), marge: float = 0.06, pas: int = 1) -> np.ndarray:
    """face de dessous d'une étoffe épaisse, posée au-dessus de tous ses plis : jamais percée par la face de dessus.
    Le pli le plus haut est cherché en chaque point depuis une surface lissée ; épaisseur pleine à « bord » mailles du bord ;
    pas = 2 pour l'étoffe de l'application, qui ne garde qu'une maille sur deux"""
    from mathutils.bvhtree import BVHTree
    from scipy.ndimage import gaussian_filter

    def lisse(A: np.ndarray, r: float) -> np.ndarray:
        return np.stack([gaussian_filter(A[..., i], r, mode="nearest") for i in range(3)], -1)

    ny, nx = G.shape[0] - 1, G.shape[1] - 1
    S = lisse(G, 3.0 / pas)
    n = -lisse(normales(S), 1.5 / pas)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    j, i = np.mgrid[0:ny + 1, 0:nx + 1]
    bd = np.minimum(np.minimum(i, nx - i), np.minimum(j, ny - j))
    h = ((G - S) * n).sum(2)
    arbre = BVHTree.FromPolygons([tuple(v) for v in G.reshape(-1, 3)], grille(nx, ny))
    for a, b in np.argwhere(bd > 0):
        *_, f, d = arbre.ray_cast(V(S[a, b] + n[a, b] * marge), V(-n[a, b]), 2 * marge)
        if f is not None:
            h[a, b] = max(h[a, b], marge - d)
    haut = np.maximum.reduce([np.roll(np.roll(h, a, 0), b, 1) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    h = np.maximum(gaussian_filter(haut, 1.0, mode="nearest"), h)
    return np.where((bd > 0)[..., None], S + n * (h + ep[0] + ep[1] * np.sqrt(np.clip(bd / bord, 0, 1)))[..., None], G)


def repasse(G: np.ndarray, Vb, Fb, pli: float = 0.020, reste: float = 0.10, jeu: float = 0.005, marge: float = 0.035) -> np.ndarray:
    """laine épaisse : efface les plis de papier froissé que laisse la simulation (plus fins que 5 cm environ) et garde les grands ;
    l'étoffe est ensuite relevée là où le lissage la ferait entrer dans ce qui la porte"""
    from mathutils.bvhtree import BVHTree
    from scipy.ndimage import gaussian_filter, maximum_filter

    r = pli / float(np.median(np.linalg.norm(np.diff(G, axis=1), axis=2)))
    k = int(4 * r) + 1

    def flou(A: np.ndarray) -> np.ndarray:  # prolongé en miroir : les bords restent en place
        A = np.concatenate([2 * A[:1] - A[k:0:-1], A, 2 * A[-1:] - A[-2 : -k - 2 : -1]], 0)
        A = np.concatenate([2 * A[:, :1] - A[:, k:0:-1], A, 2 * A[:, -1:] - A[:, -2 : -k - 2 : -1]], 1)
        return np.stack([gaussian_filter(A[..., i], r) for i in range(3)], -1)[k:-k, k:-k]

    S = flou(G)
    S += reste * (G - S)
    n = flou(normales(S))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    if n[..., 2].mean() < 0:
        n = -n
    arbre = BVHTree.FromPolygons([tuple(map(float, v)) for v in Vb], [tuple(map(int, f)) for f in Fb])
    h = np.zeros(S.shape[:2])
    for a, b in np.ndindex(h.shape):
        _, m, _, d = arbre.ray_cast(V(S[a, b] + n[a, b] * marge), V(-n[a, b]), marge + jeu)
        if m is not None and m.dot(V(n[a, b])) > 0:  # une face vue de l'intérieur est celle d'un coussin posé dessus
            h[a, b] = marge - d + jeu
    return S + n * np.maximum(gaussian_filter(maximum_filter(h, 3), 1.2), h)[..., None]


def croisees(G: np.ndarray, loin: int = 3) -> np.ndarray:
    """numéros des mailles d'une grille qui en traversent une autre, distante d'au moins « loin » mailles"""
    from mathutils.bvhtree import BVHTree

    ny, nx = G.shape[0] - 1, G.shape[1] - 1
    arbre = BVHTree.FromPolygons([tuple(map(float, v)) for v in G.reshape(-1, 3)], [t for a, b, c, d in grille(nx, ny) for t in ((a, b, c), (a, c, d))])
    P = np.array(arbre.overlap(arbre), int).reshape(-1, 2) // 2
    j, i = P // nx, P % nx
    return np.unique(P[np.maximum(abs(j[:, 0] - j[:, 1]), abs(i[:, 0] - i[:, 1])) >= loin])


def denoue(Q: np.ndarray, rangs: int, w: float, l: float, h: float, maille: float, tours: int = 14) -> np.ndarray:
    """coins du pied d'une couette : là où l'étoffe, gonflée, se traverse en se repliant, elle est détendue jusqu'à ne plus se croiser, sans entrer dans
    le matelas w × l × h. Seuls les « rangs » premiers rangs comptent : le revers, posé sur la couette, la touche par nature"""
    from scipy.ndimage import distance_transform_edt, gaussian_filter

    G = Q.copy()
    C = G[:rangs]
    nx, k = C.shape[1] - 1, 10
    j, i = np.mgrid[0:rangs, 0 : nx + 1]
    libre = 0.010 + 0.035 * np.clip(np.minimum(np.minimum(i, nx - i), j) * maille / 0.13, 0, 1)
    r, demi, vu = min(0.055, h * 0.3), np.array([w / 2, l / 2, h / 2]), np.zeros(C.shape[:2], bool)

    def flou(A: np.ndarray) -> np.ndarray:  # prolongé en miroir : les bords restent en place
        A = np.concatenate([2 * A[:1] - A[k:0:-1], A, 2 * A[-1:] - A[-2 : -k - 2 : -1]], 0)
        A = np.concatenate([2 * A[:, :1] - A[:, k:0:-1], A, 2 * A[:, -1:] - A[:, -2 : -k - 2 : -1]], 1)
        return np.stack([gaussian_filter(A[..., q], 2.5) for q in range(3)], -1)[k:-k, k:-k]

    for _ in range(tours):
        f = croisees(C)
        if not len(f):
            break
        for a in (0, 1):
            for b in (0, 1):
                vu[f // nx + a, f % nx + b] = True
        m = np.clip(1.6 - distance_transform_edt(~vu) / 7, 0, 1)[..., None]
        m = m * m * (3 - 2 * m)
        for _ in range(3):
            C += m * (flou(C) - C)
            p = C - np.array([0, 0, h / 2])
            q = np.abs(p) - (demi - r)
            e = np.maximum(q, 0)
            lg = np.linalg.norm(e, axis=2)
            n = np.where(lg[..., None] > 1e-6, e / np.maximum(lg, 1e-6)[..., None], (q == q.max(2, keepdims=True)).astype(float)) * np.sign(p)
            C += np.minimum(1, m * 2) * n * np.maximum(libre - (lg + np.minimum(q.max(2), 0) - r), 0)[..., None]
    return G


def adoucit(G: np.ndarray, k: int, f: float = 0.6) -> np.ndarray:
    for _ in range(k):
        I = G.copy()
        I[1:-1, 1:-1] = (G[:-2, 1:-1] + G[2:, 1:-1] + G[1:-1, :-2] + G[1:-1, 2:]) / 4
        for a in (0, -1):
            I[a, 1:-1] = (G[a, :-2] + G[a, 2:]) / 2
            I[1:-1, a] = (G[:-2, a] + G[2:, a]) / 2
        G = G * (1 - f) + I * f
    return G


def echantillonne(G: np.ndarray, ny: int, nx: int) -> np.ndarray:
    """la même surface sur une autre maille (cubique)"""
    from scipy.ndimage import map_coordinates

    j, i = np.meshgrid(np.linspace(0, G.shape[0] - 1, ny + 1), np.linspace(0, G.shape[1] - 1, nx + 1), indexing="ij")
    return np.stack([map_coordinates(G[..., c], [j, i], order=3, mode="nearest") for c in range(3)], -1)


# ---------------------------------------------------------------- coussins : treillis (i, j, k)
def treillis(nx: int, ny: int, nz: int, cousu: bool) -> tuple[dict, list, list]:
    """boîte quadrillée. cousu : deux panneaux réunis bord à bord (coussin, oreiller) ; sinon une bande de nz rangs entre les deux (assise). Rend rangs, faces et coutures"""
    ix: dict = {}
    bord = lambda i, j: i in (0, nx) or j in (0, ny)
    S = lambda i, j, k: ix.setdefault((i, j, 0 if cousu and bord(i, j) else k), len(ix))
    F = []
    for k in (0, nz):
        for i in range(nx):
            for j in range(ny):
                q = (S(i, j, k), S(i + 1, j, k), S(i + 1, j + 1, k), S(i, j + 1, k))
                F.append(q if k else q[::-1])
    if not cousu:
        for k in range(nz):
            for i in range(nx):
                F += [(S(i, 0, k), S(i + 1, 0, k), S(i + 1, 0, k + 1), S(i, 0, k + 1)), (S(i + 1, ny, k), S(i, ny, k), S(i, ny, k + 1), S(i + 1, ny, k + 1))]
            for j in range(ny):
                F += [(S(0, j + 1, k), S(0, j, k), S(0, j, k + 1), S(0, j + 1, k + 1)), (S(nx, j, k), S(nx, j + 1, k), S(nx, j + 1, k + 1), S(nx, j, k + 1))]
    tour = [(i, 0) for i in range(nx)] + [(nx, j) for j in range(ny)] + [(i, ny) for i in range(nx, 0, -1)] + [(0, j) for j in range(ny, 0, -1)]
    return ix, F, [[S(i, j, k) for i, j in tour] for k in ((0,) if cousu else (0, nz))]


def a_plat(ix: dict, nx: int, ny: int, nz: int, w: float, d: float, h: float, r: float) -> np.ndarray:
    """la pièce avant gonflage, coins arrondis en plan (rayon r)"""
    P = (np.array(list(ix), float) / (nx, ny, nz) - 0.5) * (w, d, h)
    u, v = np.abs(P[:, 0]) - (w / 2 - r), np.abs(P[:, 1]) - (d / 2 - r)
    m = (u > 0) & (v > 0)
    f = np.maximum(u, v) / np.maximum(np.hypot(u, v), 1e-9)
    P[m, 0], P[m, 1] = np.sign(P[m, 0]) * (w / 2 - r + u[m] * f[m]), np.sign(P[m, 1]) * (d / 2 - r + v[m] * f[m])
    return P


FORMES = dict(  # largeur, profondeur, épaisseur, mailles, cousu, rayon des coins, variantes, réglages
    coussin=(0.47, 0.47, 0.008, (56, 56, 1), True, 0.040, 4, dict(volume=0.0122, pression=0.5, raide=26, flexion=0.14, images=60, retrait=-0.006)),
    oreiller=(0.68, 0.52, 0.008, (72, 56, 1), True, 0.050, 4, dict(volume=0.0210, pression=0.35, raide=22, flexion=0.10, images=60, retrait=-0.022)),
    assise=(0.62, 0.70, 0.140, (44, 50, 8), False, 0.050, 3, dict(pression=2.5, raide=20, flexion=0.22, images=40, retrait=-0.030, pes=0.15, amorti=8)),
    dossier=(0.62, 0.46, 0.120, (44, 34, 8), False, 0.055, 3, dict(pression=2.6, raide=18, flexion=0.16, images=44, retrait=-0.045, pes=0.15, amorti=8)),
)


LISSE = dict(dossier=2)  # passes d'adoucissement après la simulation : un dossier garni garde ses creux, pas ses petits plis


def detend(Q: np.ndarray, F: list, n: int) -> np.ndarray:
    """efface les plis courts sans toucher au volume : moyenne répétée avec les points voisins"""
    F = np.asarray(F)
    a, b = np.concatenate([F, np.roll(F, 1, 1)]).ravel(), np.concatenate([np.roll(F, -1, 1), F]).ravel()
    nb = np.maximum(np.bincount(a, minlength=len(Q)), 1)[:, None]
    for _ in range(n):
        Q = Q + 0.5 * (np.stack([np.bincount(a, Q[b, i], len(Q)) for i in range(3)], 1) / nb - Q)
    return Q


def forme(nom: str, k: int, pas: int = 0) -> tuple:
    """coussin n° k d'une famille : points gonflés, points à plat, faces, coutures ; pas = un point sur pas (2 dans l'application, 1 pour les images)"""
    w, d, h, (nx, ny, nz), cousu, r, _n, reg = FORMES[nom]
    c = cle(nom, FORMES[nom][:6], sorted(reg.items()), k)
    ix, F, g = treillis(nx, ny, nz, cousu)
    R_ = a_plat(ix, nx, ny, nz, w, d, h, r)
    if cousu:
        R_[:, 2] *= np.array([0.0 if i in (0, nx) or j in (0, ny) else 1.0 for i, j, _k in ix])
    Q = lit(c)
    if Q is None:
        t, rnd = time.time(), np.random.default_rng(1798 + 13 * k)
        a, f = rnd.normal(0, 1, (8, 3)) * (15, 15, 6), rnd.uniform(0, 6.28, 8)
        P = R_ + (np.sin(R_ @ a.T + f).sum(1) / 8 * 0.0018)[:, None] * np.array((0.3, 0.3, 1)) + rnd.normal(0, 0.0002, R_.shape)
        with Atelier() as A:
            Q = A.simule(P, F, masse=0.25, fixe=None if cousu else np.nonzero(R_[:, 2] < -h / 2 + 1e-6)[0], **{"pes": 0.2, **reg})
        Q = range_(c, Q - (Q.max(0) + Q.min(0)) / 2)
        print("étoffe", c, len(Q), "points", np.round(np.ptp(Q, axis=0), 3), round(time.time() - t, 1), "s", flush=True)
    if nom in LISSE:
        Q = detend(Q, F, LISSE[nom])
    pas = pas or (1 if FIN else 2)
    if pas > 1:
        nz2 = max(1, nz // pas)
        iy, F, g = treillis(nx // pas, ny // pas, nz2, cousu)
        s = [ix[(i * pas, j * pas, k_ * (nz // nz2))] for i, j, k_ in iy]
        Q, R_ = Q[s], R_[s]
    return Q, R_, F, g


# ---------------------------------------------------------------- couettes
def froisse(x: np.ndarray, y: np.ndarray, rnd, plis: int = 12, onde: tuple = (0.055, 0.15), haut: float = 0.0068) -> np.ndarray:
    """plis d'un lin lavé avant que la simulation ne les détende : crêtes de sens et de largeur variés, sinueuses, groupées par endroits"""
    def lent(l: float) -> np.ndarray:
        k, a = rnd.normal(0, 1, (4, 2)) * 6.28 / l / 1.6, rnd.uniform(0, 6.28, 4)
        return sum(np.sin(x * k[i, 0] + y * k[i, 1] + a[i]) for i in range(4)) / 2
    h = np.zeros_like(x)
    for _ in range(plis):
        q, l = rnd.uniform(0, math.pi), rnd.uniform(*onde)
        p = 6.28 / l * (x * math.cos(q) + y * math.sin(q)) + 2.2 * lent(0.45) + rnd.uniform(0, 6.28)
        h += (0.5 + 0.5 * np.cos(p)) ** 3 * np.clip(lent(0.55) * 0.9 + 0.05, 0, 1) * (l / onde[1]) ** 0.7
    return haut * np.tanh(h * 0.8)


def couette(w: float, l: float, h: float, bord: float = 0.24, haut: float = 0.60, repli: float = 0.24, gras: float = 0.050, graine: int = 0) -> tuple[np.ndarray, int]:
    """couette posée sur un matelas w × l × h, tête vers +y. bord : retombée ; haut : de la tête du matelas au haut de la couette ; repli : revers rabattu.
    Deux temps, comme dans la réalité : une couette épaisse et molle, puis sa housse, 4 % trop grande, qui prend les petits plis. Rend la grille (rangs du pied
    vers la tête, puis revers) et le nombre de rangs du revers"""
    maille, fine = 0.036, 0.0125
    rec = (w, l, h, bord, haut, repli, gras, graine, 5)
    c = cle("couette", rec)
    W_, L_ = w + 2 * bord, l - haut + bord
    nx, ny, nX, nY, nR = round(W_ / maille), round(L_ / maille), 2 * round(W_ / fine / 2), 2 * round(L_ / fine / 2), 2 * round((repli + 0.05) / fine / 2) if repli else 0
    Q = lit(c)
    fini = lambda Q: denoue(Q, nY - 5, w, l, h, fine) if bord > 0.05 else Q
    if Q is not None:
        return fini(Q.reshape(nY + 1 + nR, nX + 1, 3)), nR
    t0, rnd = time.time(), np.random.default_rng(graine)
    M, FM = boite_ronde(w, l, h, min(0.055, h * 0.3))
    x, y = np.linspace(-W_ / 2, W_ / 2, nx + 1), np.linspace(-l / 2 - bord, l / 2 - haut, ny + 1)
    X, Y = np.meshgrid(x, y)
    k, a = rnd.normal(0, 1, (7, 2)) * (5.5, 4.5), rnd.uniform(0, 6.28, 7)
    Z = h + 0.05 + 0.035 * np.sin(np.stack([X, Y], -1) @ k.T + a).sum(-1) / 3
    X2, Y2 = X * 0.955 + 0.02 * np.sin(Y * 5 + a[0]) * (1 - (Y - y[0]) / L_), Y + 0.012 * np.sin(X * 6 + a[1])  # posée d'un geste, un peu de travers, avec du mou
    G = np.stack([X2, Y2, Z], -1).reshape(-1, 3)
    if bord > 0.05:  # coins du pied arrondis : un coin carré pendrait en pointe
        r = bord + 0.04
        cx, cy = W_ / 2 - r, -l / 2 - bord + r
        p, q = (np.abs(G[:, 0] / 0.955) - cx) / r, (cy - G[:, 1]) / r
        m, p, q = (p > 0) & (q > 0), np.clip(p, 0, 1), np.clip(q, 0, 1)
        G[m, 0], G[m, 1] = (np.sign(G[:, 0]) * (cx + r * p * np.sqrt(1 - q * q / 2)))[m] * 0.955, (cy - r * q * np.sqrt(1 - p * p / 2))[m]
    with Atelier() as A:
        A.obstacle(M, FM, 0.004, 30)
        G = A.simule(G, grille(nx, ny), 64, 16, 3.2, 0.55, -0.02, 6, ecart=0.008, frott=20, fixe=[ny * (nx + 1) + i for i in range(int(nx * 0.2), int(nx * 0.8))], amorti=6)
    G = adoucit(G.reshape(ny + 1, nx + 1, 3), 2, 0.5)
    # garnissage : plein à 13 cm des bords, avec les bosses molles du duvet
    rampe = lambda n: np.sqrt(np.clip(np.minimum(np.arange(n + 1), n - np.arange(n + 1)) * maille / 0.13, 0, 1) * (2 - np.clip(np.minimum(np.arange(n + 1), n - np.arange(n + 1)) * maille / 0.13, 0, 1)))
    e = rampe(nx)[None, :] * np.maximum(rampe(ny), 0.75 * (np.arange(ny + 1) > ny / 2) if repli else 0)[:, None]
    k, a = rnd.normal(0, 1, (12, 2)) * (17, 15), rnd.uniform(0, 6.28, 12)
    bosses = np.sin(np.stack([X, Y], -1) @ k.T + a).sum(-1) / 12 ** 0.5
    H = G + normales(G) * (gras * e * (1 + 0.20 * bosses))[..., None]
    if repli:  # le haut est rabattu : la surface tourne au bord, puis revient vers le pied
        nr = round((repli + 0.05) / maille)
        n_, bout = normales(H), H[-1]
        L = []
        for i in range(1, nr + 1):
            s = i * maille - 0.05
            if s <= 0:  # l'arrondi du pli
                q = (1 + s / 0.05) * math.pi
                L.append(bout + (H[-1] - H[-2]) / maille * 0.030 * math.sin(q) + n_[-1] * 0.030 * (1 - math.cos(q)))
            else:
                j = ny - s / maille
                j0 = int(j)
                f = j - j0
                L.append((H[j0] * (1 - f) + H[min(j0 + 1, ny)] * f) + (n_[j0] * (1 - f) + n_[min(j0 + 1, ny)] * f) * (0.060 - 0.028 * max(0, (s - repli + 0.08) / 0.08) ** 2 + 0.006 * np.sin(np.linspace(0, W_, nx + 1) * 21 + a[2] + s * 9))[:, None])
        H = np.concatenate([H, np.array(L)])
    K = echantillonne(H, nY + nR, nX)
    jj, ii = np.meshgrid(np.arange(nY + nR + 1) * fine, np.arange(nX + 1) * fine, indexing="ij")
    K0 = K + normales(K) * (0.0055 + froisse(ii, jj, rnd))[..., None]
    N = nX + 1
    bords = [j * N + i for j in range(nY + nR + 1) for i in range(N) if i in (0, nX) or j in (0, nY + nR)]
    with Atelier() as A:
        A.obstacle((H - normales(H) * 0.002).reshape(-1, 3), grille(nx, H.shape[0] - 1), 0.003, 12)
        Q = A.simule(K0.reshape(-1, 3), grille(nX, nY + nR), 26, 14, 0.010, 0.22, -0.030, 5, air=3, pes=0.9, ecart=0.0035, frott=10, fixe=bords, amorti=7)
    Q = range_(c, Q).reshape(nY + 1 + nR, nX + 1, 3)
    print("étoffe", c, Q.shape, round(time.time() - t0, 1), "s", flush=True)
    return fini(Q), nR


# ---------------------------------------------------------------- plaids et jetés
def plaid(recette: tuple, P0: np.ndarray, Vb, Fb, images: int = 70) -> np.ndarray:
    """tissu lâché depuis la grille P0 (rangs, colonnes, 3) sur les objets Vb, Fb. recette : tout ce qui décrit le plaid et le meuble ; elle seule décide d'un
    nouveau calcul, pour que l'application et les images, dont les meubles sont plus ou moins finement découpés, montrent le même drapé"""
    c = cle("plaid", recette, P0.shape, images, 3)
    Q = lit(c)
    if Q is None:
        t0 = time.time()
        with Atelier() as A:
            A.obstacle(Vb, Fb, 0.006, 26)
            Q = A.simule(P0.reshape(-1, 3), grille(P0.shape[1] - 1, P0.shape[0] - 1), images, 14, 0.05, 0.30, 0.0, 8, air=2, ecart=0.006, frott=22, amorti=5, contact=True)
        Q = range_(c, Q)
        print("étoffe", c, P0.shape[:2], round(time.time() - t0, 1), "s", flush=True)
    return repasse(Q.reshape(P0.shape), Vb, Fb)


# ---------------------------------------------------------------- vêtements
def _contour_veste(l: float) -> list:
    """demi-patron à plat (x >= 0, z vers le haut, base du col à 0) : (point, cousu jusqu'au point suivant)"""
    a, m, col = math.radians(66), 0.57, 0.055
    d, n = np.array([math.cos(a), -math.sin(a)]), np.array([-math.sin(a), -math.cos(a)])
    S, A = np.array([0.222, -0.052]), np.array([0.250, -0.285])
    P = S + d * m
    return [((0, col), 0), ((0.078, col), 1), ((0.084, 0.004), 1), ((0.150, -0.022), 1), (S, 1), (S + d * 0.05 - n * 0.006, 1), (P, 0), (P + n * 0.128, 1), (A + (0.012, -0.05), 1), (A, 1), ((0.252, -0.33), 1), ((0.250, -0.50), 1), ((0.262, -l), 0), ((0, -l - 0.008), 0)]


def patron_veste(l: float, pas: float) -> dict:
    """devant et dos taillés ensemble : points à plat, faces du devant et du dos (les points cousus sont communs), bords ouverts (col, poignets, bas)"""
    from mathutils.geometry import delaunay_2d_cdt

    C = _contour_veste(l)
    n = len(C)
    tour = [(np.array(p, float), c) for p, c in C] + [(np.array(C[i][0], float) * (-1, 1), C[i - 1][1]) for i in range(n - 2, 0, -1)]
    B, K = [], []
    for i, (p, c) in enumerate(tour):
        q = tour[(i + 1) % len(tour)][0]
        k = max(1, round(float(np.linalg.norm(q - p)) / pas))
        B += [p + (q - p) * j / k for j in range(k)]
        K += [(c, j == 0) for j in range(k)]
    B, nb = np.array(B), len(B)
    cousu = np.array([bool(K[i][0] or (K[i][1] and K[i - 1][0])) for i in range(nb)])
    r, h = np.random.default_rng(2), pas * 0.93
    G = np.array([(s * x, z) for j, z in enumerate(np.arange(-1.1, 0.1, h * 0.866)) for x in np.arange(0, 0.7, h) + (h / 2 if j % 2 else 0) for s in ((1, -1) if x > 1e-9 else (1,))])
    G = G + r.normal(0, pas * 0.05, G.shape) * (np.abs(G[:, :1]) > 1e-9)
    dedans, loin = np.zeros(len(G), bool), np.full(len(G), 9.0)
    for p, q in zip(B, np.roll(B, -1, 0)):
        t = (G[:, 1] - p[1]) / ((q[1] - p[1]) or 1e-12)
        dedans ^= ((p[1] > G[:, 1]) != (q[1] > G[:, 1])) & (G[:, 0] < p[0] + t * (q[0] - p[0]))
        w = q - p
        loin = np.minimum(loin, np.linalg.norm(G - p - np.clip((G - p) @ w / (w @ w), 0, 1)[:, None] * w, axis=1))
    P = np.r_[B, G[dedans & (loin > pas * 0.6)]]
    v, _, f, *_ = delaunay_2d_cdt([V(p) for p in P], [(i, (i + 1) % nb) for i in range(nb)], [], 1, 1e-6)
    P, N = np.array([tuple(x) for x in v]), len(P)
    F = np.array([tuple(x) for x in f])
    a, b = P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]
    F = np.where((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0] > 0)[:, None], F, F[:, ::-1])  # devant tourné vers -y
    libre = np.setdiff1d(np.arange(N), np.flatnonzero(cousu))
    dos = np.arange(N)
    dos[libre] = N + np.arange(len(libre))
    ouvert = [(i, (i + 1) % nb) for i in range(nb) if not (K[i][0])]
    return dict(P=P, devant=F, dos=dos[F[:, ::-1]], rang_dos=dos, libre=libre, bord=[(b, a) for a, b in ouvert] + [(int(dos[a]), int(dos[b])) for a, b in ouvert], nb=nb)


def veste(l: float, graine: int, flexion: float = 10.0) -> tuple[dict, np.ndarray]:
    """veste pendue par l'attache du col, origine à la patère ; mur à 62 mm derrière (+y), planche des patères à 37 mm. Rend le patron fin et ses points"""
    D = patron_veste(l, 0.0125)
    P, N, nb, libre = D["P"], len(D["P"]), D["nb"], D["libre"]
    c = cle("veste", l, graine, flexion, 3)
    Q = lit(c)
    if Q is None:
        t0, r = time.time(), np.random.default_rng(graine)
        e = 0.004 + 0.012 * np.sqrt(np.clip(np.min(np.linalg.norm(P[:, None] - P[None, :nb], axis=2), 1) / 0.07, 0, 1))
        k, a = r.normal(0, 1, (6, 2)) * (10, 5), r.uniform(0, 6.28, 6)
        o = 0.005 * np.sin(P @ k.T + a).sum(1) / 2 * np.clip(-P[:, 1] / 0.2, 0, 1)
        X = np.r_[np.c_[P[:, 0], o - e, P[:, 1]], np.c_[P[:, 0], o + e, P[:, 1]][libre]]
        S = np.setdiff1d(np.arange(N), libre)
        X[S, 1] = o[S]
        X[:, 2] -= 0.055
        col = [N + i for i, j in enumerate(libre) if j < nb and P[j, 1] > 0.05 and abs(P[j, 0]) < 0.0135]
        with Atelier() as A:
            A.obstacle([(-1, 0.062, -1.6), (1, 0.062, -1.6), (1, 0.062, 0.5), (-1, 0.062, 0.5)], [(0, 1, 2, 3)], 0.004, 12)
            A.obstacle(*_planche(0.037, 0.070, -0.048, 0.072), 0.003, 12)
            Q = range_(c, A.simule(X, [*D["devant"].tolist(), *D["dos"].tolist()], 64, 38, flexion, 0.55, 0.0, 9, air=2.0, ecart=0.004, frott=10, fixe=col, amorti=8, contact=True))
        print("étoffe", c, len(Q), "points,", round(time.time() - t0), "s", flush=True)
    return D, Q


def _planche(y0: float, y1: float, z0: float, z1: float) -> tuple[list, list]:
    P = [(x, y, z) for x in (-1, 1) for y in (y0, y1) for z in (z0, z1)]
    return P, [(0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5)]


def adoucie(D: dict, Q: np.ndarray, n: int = 7) -> np.ndarray:
    """même veste, sans les plis plus serrés que la maille de la visite, qui y donneraient des bords en dents de scie ; ses bords ouverts ne se retirent pas"""
    F = np.r_[D["devant"], D["dos"]]
    e = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0)
    b = np.zeros(len(Q), bool)
    b[np.unique(D["bord"])] = True
    a, c = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]
    k = ~b[a] | b[c]  # un point du bord ne suit que ses voisins du bord
    a, c = a[k], c[k]
    d = np.maximum(np.bincount(a, minlength=len(Q)), 1)[:, None]
    for _ in range(n):
        m = np.stack([np.bincount(a, Q[c, i], len(Q)) for i in range(3)], 1) / d
        Q = np.where(d > 1, (Q + m) / 2, Q)
    return Q


def sur_veste(D: dict, Q: np.ndarray, p: np.ndarray, dos: bool = False) -> np.ndarray:
    """points de la veste pendue qui répondent aux points p du patron à plat"""
    from mathutils.bvhtree import BVHTree

    if "arbre" not in D:
        D["arbre"] = BVHTree.FromPolygons([(x, z, 0) for x, z in D["P"].tolist()], D["devant"].tolist(), all_triangles=True)
    R = []
    for x, z in np.asarray(p, float):
        q, _, i, _ = D["arbre"].find_nearest((x, z, 0))
        f = D["devant"][i]
        a, b, c = D["P"][f]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        u = ((q[0] - a[0]) * (c[1] - a[1]) - (q[1] - a[1]) * (c[0] - a[0])) / d
        v = ((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])) / d
        A = Q[D["rang_dos"][f] if dos else f]
        R.append(A[0] * (1 - u - v) + A[1] * u + A[2] * v)
    return np.array(R)
