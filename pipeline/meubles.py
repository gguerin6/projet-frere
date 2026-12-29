"""Meubles éclairés comme les murs : une seconde carte de lumière par étage (M<étage>.webp), pour les formes douces.

Les murs ont une carte de lumière d'un point par centimètre. Les lits, canapés, tapis, plateaux de table, piles de linge et machines n'avaient qu'une valeur par
sommet : assez pour un pied de chaise, trop peu pour l'ombre d'un coussin sur une assise. Ce module choisit les surfaces qui en valent la peine, les découpe en
morceaux presque plats, les range dans une image carrée et donne à chaque coin sa place dans cette image. bake.py y calcule la lumière, lumiere.py la débruite,
web.py l'envoie, app.js la lit. Sans son fichier, ou si la géométrie a changé depuis, tout marche comme avant : une valeur par sommet.

Usage : python3 pipeline/meubles.py ABCG   écrit core/geometry/meubles-<étage>.npz (moins d'une minute par étage, même résultat à chaque fois). Rien à lancer d'ordinaire :
                                           bake.py le fait pour les étages qu'il calcule, quand le fichier manque ou que la géométrie a changé
        MAISON_FIN=1 python3 pipeline/meubles.py ABC --plis   à tout moment ensuite : relief des étoffes, core/lighting/R<étage>.webp (tissu fin des photos, déjà simulé)"""
import hashlib
import json
import math
import os
import sys

import numpy as np

import sortie

FICHIER, SIGNES = sortie.RACINE + "/core/geometry/meubles-{}.npz", sortie.RACINE + "/core/lighting/meubles.json"  # la découpe ; pour quelle découpe chaque image a été faite
COTE, MARGE = 2048, 2  # côté de l'image, et points libres autour de chaque morceau
AIRE, LARGE = 0.05, 0.07  # surface (m2) et largeur (m) à partir desquelles un objet d'un seul tenant entre dans la carte ; en dessous, une valeur par sommet suffit
FINS = ("appareillage", "thermostats", "detecteur")  # interrupteurs et prises, à hauteur des yeux : leurs sommets sont au fond des joints, leur face en paraîtrait grise
PETIT, CREUX = 0.006, 0.45  # un morceau plus petit rejoint son voisin (m2) ; un morceau qui remplit moins de cette part de son rectangle est coupé en deux


def empreinte(o: dict) -> str:
    """résume un tableau de formes : la carte ne vaut que pour lui"""
    return hashlib.sha256(o["P"].tobytes() + o["T"].tobytes()).hexdigest()[:16]


def _signature(uv: np.ndarray) -> str:
    return hashlib.sha256(uv.tobytes()).hexdigest()[:16]


def _relie(a: np.ndarray, b: np.ndarray, n: int) -> np.ndarray:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    return connected_components(coo_matrix((np.ones(len(a), "i1"), (a, b)), (n, n)), directed=False)[1]


def _norme(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _moyennes(p: np.ndarray, v: np.ndarray, w: np.ndarray, n: int) -> np.ndarray:
    return np.stack([np.bincount(p, w * v[:, i], n) for i in range(v.shape[1])], 1)


def _etendue(p: np.ndarray, X: np.ndarray, w: np.ndarray, n: int) -> tuple:
    """covariance des points de chaque groupe, pondérée"""
    s = np.maximum(np.bincount(p, w, n), 1e-12)
    D = X - (_moyennes(p, X, w, n) / s[:, None])[p]
    return np.stack([_moyennes(p, D, w * D[:, i], n) / s[:, None] for i in range(3)], 1)


def permis(m: str, MAT: dict) -> bool:
    """matières dont la lumière mate compte : ni verre, ni voilage, ni feuillage, ni lampe, ni métal (mesuré à part, bake.py), ni noir, dont on ne voit que les reflets"""
    q = MAT.get(m, {})
    return not (q.get("kind") or q.get("emit") or q.get("metal", 0) > 0.5 or m.startswith("ph:") and "leaves" in m) and max(q.get("col", (1, 1, 1))[:3]) > 0.02


def ranges(G: dict, o: dict) -> np.ndarray:
    """faces de ce qu'un placard fermé cache. La carte est calculée portes fermées, elles y seraient noires : elles gardent la lumière de leurs sommets, calculée porte ouverte
    (bake_local.py, contenu())"""
    L = {d["dedans"] for d in G["dyns"].values() if d.get("dedans")}
    return np.array([n.split("--")[0] in L for n in G["noms"]])[o["ob"]]


def deplie(G: dict, z: str) -> dict:
    """étage z : faces retenues (tri, un booléen par triangle), place de chaque coin dans l'image (uv, deux entiers de 16 bits par coin), points par mètre"""
    from scipy.sparse import coo_matrix, csr_matrix

    o = G["obj"]["D" + z]
    P, T, tp, noms = o["P"].astype("f8"), o["T"], o["tp"], np.array(G["noms"])
    # tout se fait par face entière : un coin n'a qu'une place dans l'image. Points confondus réunis
    K = (np.round(P * 20000).astype("i8") * np.array([73856093, 19349663, 83492791])).sum(1)
    V = np.unique(K, return_inverse=True)[1].ravel()
    W = V[T]
    A3 = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    nf = len(o["mi"])
    NF = _moyennes(tp, A3 / 2, np.ones(len(T)), nf)
    aire, n = np.bincount(tp, np.linalg.norm(A3, axis=1) / 2, nf), _norme(NF)
    corps = _relie(np.r_[W[:, 0], W[:, 1]], np.r_[W[:, 1], W[:, 2]], V.max() + 1)
    prem = np.full(nf, len(T))
    np.minimum.at(prem, tp, np.arange(len(T)))
    corps = np.unique(corps[W[np.minimum(prem, len(T) - 1), 0]], return_inverse=True)[1]
    nc = corps.max() + 1
    milieu = _moyennes(tp, P[T].mean(1), np.linalg.norm(A3, axis=1) / 2, nf) / np.maximum(aire, 1e-12)[:, None]
    large = np.sqrt(np.maximum(np.linalg.eigvalsh(_etendue(corps, milieu, aire, nc)), 0) * 12)[:, 1]
    bonne = np.array([permis(m, G["MAT"]) for m in o["mats"]])[o["mi"]]
    dehors = np.char.startswith(noms.astype(str), "ext-")[o["ob"]]  # abri, voitures : plein jour, déjà juste
    fin = np.array([any(f in n for f in FINS) for n in noms])[o["ob"]]
    g = bonne & ~dehors & ~ranges(G, o) & (np.bincount(corps, aire, nc)[corps] >= np.where(fin, 0.0015, AIRE)) & (large[corps] >= np.where(fin, 0.02, LARGE)) & (aire > 1e-9)

    # faces voisines, par leurs bords communs
    E = np.sort(np.r_[W[:, [0, 1]], W[:, [1, 2]], W[:, [2, 0]]], 1)
    L = np.linalg.norm(P[T][:, [0, 1, 2]] - P[T][:, [1, 2, 0]], axis=2).T.ravel()
    fa = np.tile(tp, 3)
    k = np.lexsort((fa, E[:, 1], E[:, 0]))
    E, fa, L = E[k], fa[k], L[k]
    s = (E[1:] == E[:-1]).all(1) & (fa[1:] != fa[:-1])
    x, y, l = fa[:-1][s], fa[1:][s], L[1:][s]

    I = np.flatnonzero(g)
    ou = np.full(nf, -1)
    ou[I] = np.arange(len(I))
    s = g[x] & g[y]
    x, y, l, f, a, N = ou[x[s]], ou[y[s]], l[s], len(I), aire[I], n[I]
    corps = np.unique(corps[I], return_inverse=True)[1]

    # découpe : six directions par objet, dans son propre repère ; une face suit ses voisines quand elle hésite
    B = np.transpose(np.linalg.eigh(_etendue_normales(corps, N, a, corps.max() + 1))[1], (0, 2, 1))
    S = np.einsum("kij,kj->ki", np.concatenate([B, -B], 1)[corps], N)
    A = csr_matrix((np.r_[l, l], (np.r_[x, y], np.r_[y, x])), (f, f))
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1e-9)
    lab = S.argmax(1)
    for _ in range(12):
        lab = np.where(S > -0.05, S + 0.9 * np.stack([np.asarray(A @ (lab == i)).ravel() / deg for i in range(6)], 1), -9).argmax(1)
    s = lab[x] == lab[y]
    p = _relie(x[s], y[s], f)
    for _ in range(8):  # un petit morceau rejoint le voisin avec lequel il partage le plus long bord, si leurs pentes le permettent
        m = p.max() + 1
        ap, mp = np.bincount(p, a, m), _norme(_moyennes(p, N, a, m))
        s = p[x] != p[y]
        b = coo_matrix((np.r_[l[s], l[s]], (np.r_[p[x[s]], p[y[s]]], np.r_[p[y[s]], p[x[s]]])), (m, m)).tocsr().tocoo()
        r, c = b.row, b.col
        s = (ap[r] < PETIT) & (np.einsum("ij,ij->i", mp[r], mp[c]) > 0.25) & ((ap[c] > ap[r]) | (ap[c] == ap[r]) & (c > r))
        if not s.any():
            break
        k = np.lexsort((c[s], -b.data[s], r[s]))
        r, c = r[s][k], c[s][k]
        i = np.unique(r, return_index=True)[1]
        vers = np.arange(m)
        vers[r[i]] = c[i]
        for _ in range(20):
            vers = vers[vers]
        p = np.unique(vers[p], return_inverse=True)[1]

    # mise à plat, tournée au plus serré ; un morceau en couronne ou en équerre est coupé en deux tant qu'il gâche son rectangle
    t = np.flatnonzero(g[tp])
    ft, XT = ou[tp[t]], P[T[t]]
    p, plat, fils = _fil(o["u0"][T[t]].astype("f8"), W[t], ft, XT, p, corps, a, np.array([m.startswith(ETOFFES) for m in o["mats"]])[o["mi"][I]])
    UV, dims, lots, k = np.zeros((len(t), 3, 2)), [], [], np.argsort(p[ft], kind="stable")
    bornes = np.searchsorted(p[ft][k], np.arange(p.max() + 2))
    mp = _norme(_moyennes(p, N, a, p.max() + 1))
    for i in range(p.max() + 1):
        for s in _coupe(k[bornes[i] : bornes[i + 1]], ft, XT, mp[i], UV, plat if fils[i] else None):
            lots.append(s)
            dims.append(UV[s].reshape(-1, 2).max(0))
    dims = np.array(dims)
    bas, haut = 20.0, 600.0
    for _ in range(20):
        d = (bas + haut) / 2
        bas, haut = (d, haut) if _range(dims, d) else (bas, d)
    pos = _range(dims, bas)[0]
    uv, tri = np.zeros((len(P), 2), "u2"), np.zeros(len(T), bool)
    tri[t] = True
    for s, q in zip(lots, pos):
        uv[T[t[s]]] = np.round((UV[s] * bas + q + MARGE + 0.5) / COTE * 65535)
    rempli = np.abs(_det(UV)).sum() / 2 * bas**2 / COTE**2
    print(f"{z} : {int(tri.sum())} triangles sur {len(T)}, {aire[I].sum():.0f} m2 en {len(lots)} morceaux, dont {int(fils.sum())} étoffes selon leur fil, {bas:.0f} points par mètre, image remplie à {100 * rempli:.0f} %", flush=True)
    return dict(tri=tri, uv=uv, densite=np.array(bas))


def _etendue_normales(p: np.ndarray, N: np.ndarray, w: np.ndarray, n: int) -> np.ndarray:
    return np.stack([_moyennes(p, N, w * N[:, i], n) for i in range(3)], 1) / np.maximum(np.bincount(p, w, n), 1e-12)[:, None, None]


def _det(q: np.ndarray) -> np.ndarray:
    return (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])


def _fil(u: np.ndarray, W: np.ndarray, ft: np.ndarray, X: np.ndarray, p: np.ndarray, corps: np.ndarray, a: np.ndarray, etoffe: np.ndarray) -> tuple:
    """une étoffe suit son propre fil : les coordonnées de sa trame (u, trois coins par triangle) la mettent à plat sans l'étirer, et ses morceaux s'arrêtent aux vraies coutures,
    au lieu de se couper au milieu d'un coussin. Seulement si le morceau ne se déforme guère ni ne se recouvre, et s'il est grand ou que l'objet n'en a pas plus qu'avec la
    découpe par direction (p).
    Rend les morceaux, la mise à plat en mètres, et ceux qui suivent leur fil"""
    import cv2

    f, D, e = len(corps), _det(u), [(0, 1), (1, 2), (2, 0)]
    sens = np.sign(np.bincount(ft, D, f))
    A, U = np.concatenate([W[:, q] for q in e]), np.concatenate([u[:, q] for q in e])
    i = A[:, 0] > A[:, 1]
    A[i], U[i] = A[i][:, ::-1], U[i][:, ::-1]
    F = np.tile(ft, 3)
    k = np.lexsort((F, A[:, 1], A[:, 0]))
    A, U, F = A[k], U[k], F[k]
    s = (A[1:] == A[:-1]).all(1) & (np.abs(U[1:] - U[:-1]).max((1, 2)) < 1e-4) & (sens[F[1:]] == sens[F[:-1]]) & etoffe[F[1:]] & etoffe[F[:-1]]
    c = _relie(F[:-1][s], F[1:][s], f)
    m, j = c.max() + 1, c[ft]
    e1, e2 = X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]
    aire = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
    r = np.sqrt(np.bincount(j, aire, m) / np.maximum(np.bincount(j, np.abs(D) / 2, m), 1e-12))
    q = u * r[j][:, None, None]
    d1, d2, d = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0], _det(q)
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)[:, None]
    x, y = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / d, (e2 * d1[:, :1] - e1 * d2[:, :1]) / d  # ce que devient un pas dans la trame, une fois l'étoffe en place
    xx, yy, xy = (x * x).sum(1), (y * y).sum(1), (x * y).sum(1)
    h = np.sqrt(np.maximum(((xx - yy) / 2) ** 2 + xy**2, 0))
    tire = (np.sqrt((xx + yy) / 2 + h) > 2.2) | (np.sqrt(np.maximum((xx + yy) / 2 - h, 0)) < 0.45)
    bon = np.bincount(j, aire * tire, m) < 0.10 * np.maximum(np.bincount(j, aire, m), 1e-12)
    bon &= (np.bincount(c, a, m) > PETIT) & (np.bincount(c, etoffe, m) > 0)
    k = np.argsort(j, kind="stable")
    bornes = np.searchsorted(j[k], np.arange(m + 1))
    for i in np.flatnonzero(bon):  # deux couches l'une sur l'autre dans la trame ?
        v = q[k[bornes[i] : bornes[i + 1]]]
        v = v - v.reshape(-1, 2).min(0)
        t, pas = v.reshape(-1, 2).max(0), max(0.002, math.sqrt(np.abs(_det(v)).sum() / 2) / 250)
        im = np.zeros((int(t[1] / pas) + 3, int(t[0] / pas) + 3), "u1")
        cv2.fillPoly(im, list(np.round(v / pas * 16 + 16).astype("i4")), 1, shift=4)
        bon[i] = np.abs(_det(v)).sum() / 2 < 1.12 * im.sum() * pas * pas
    nc = corps.max() + 1
    dans = np.bincount(corps, a * bon[c], nc) > 0.97 * np.bincount(corps, a, nc)
    lui, elle = (np.bincount(corps[np.unique(z, return_index=True)[1]], minlength=nc) for z in (np.where(bon[c], c, m), p))
    suit = ((dans & (lui <= elle))[corps] | (np.bincount(c, a, m) > 0.15)[c]) & bon[c]
    p = np.unique(np.where(suit, p.max() + 1 + c, p), return_inverse=True)[1]
    return p, q, np.bincount(p, suit) > 0


def _coupe(s: np.ndarray, ft: np.ndarray, X: np.ndarray, axe: np.ndarray, UV: np.ndarray, plat: np.ndarray | None = None, reste: int = 4) -> list:
    """met à plat les triangles s d'un morceau (UV, en mètres, coin bas à zéro, plus large que haut), par projection ou selon plat ; rend la liste des morceaux, une fois coupés"""
    import cv2

    u = _norme(np.cross((0, 0, 1.0) if abs(axe[2]) < 0.9 else (1.0, 0, 0), axe))
    q = np.stack([X[s] @ u, X[s] @ np.cross(axe, u)], 2) if plat is None else plat[s]
    h = cv2.convexHull(q.reshape(-1, 2).astype("f4")).reshape(-1, 2).astype("f8")
    tours = [np.array([[math.cos(b), -math.sin(b)], [math.sin(b), math.cos(b)]]) for b in np.radians(np.arange(0, 90, 2))]
    q = q @ tours[int(np.argmin([np.ptp(h @ r, axis=0).prod() for r in tours]))]
    q -= q.reshape(-1, 2).min(0)
    d = q.reshape(-1, 2).max(0)
    if d[1] > d[0]:
        q, d = q[..., ::-1], d[::-1]
    if reste and d[1] > 0.03 and np.abs(_det(q)).sum() / 2 < CREUX * d[0] * d[1]:
        c = np.bincount(ft[s], q[..., 0].mean(1)) / np.maximum(np.bincount(ft[s]), 1)  # une face entière reste du même côté
        a = c[ft[s]] < d[0] / 2
        if a.any() and not a.all():
            return _coupe(s[a], ft, X, axe, UV, plat, reste - 1) + _coupe(s[~a], ft, X, axe, UV, plat, reste - 1)
    UV[s] = q
    return [s]


def _range(dims: np.ndarray, d: float) -> tuple | None:
    """place de chaque rectangle à d points par mètre, en étagères, des plus hauts aux plus bas ; rien si tout ne tient pas"""
    L = np.maximum(2, np.ceil(dims * d).astype(int) + 1) + 2 * MARGE
    pos, x, y, h = np.zeros(L.shape, int), 0, 0, 0
    for i in np.lexsort((-L[:, 0], -L[:, 1])):
        a, b = L[i]
        if x + a > COTE:
            x, y, h = 0, y + h, 0
        if a > COTE or y + b > COTE:
            return None
        pos[i] = x, y
        x, h = x + a, max(h, b)
    return pos, L


def _lire(z: str) -> dict | None:
    """découpe enregistrée d'un étage"""
    f = FICHIER.format(z)
    if not os.path.exists(f):
        return None
    with np.load(f) as q:
        return {k: q[k] for k in q.files}


def lit(G: dict, dire: bool = True) -> dict:
    """{tableau de formes : (triangles dans la carte, place des coins entre 0 et 1)}, pour les étages dont la géométrie n'a pas changé"""
    R = {}
    for z in "GABC":
        q = _lire(z)
        if q and "D" + z in G["obj"]:
            if q["empreinte"].tobytes().decode() == empreinte(G["obj"]["D" + z]):
                R["D" + z] = q["tri"], q["uv"].astype("f4") / 65535
            elif dire:
                print("carte des meubles non à jour, étage", z, ": ignorée (bake.py la refait)")
    return R


def ecrit(G: dict, z: str) -> None:
    sortie.npz(FICHIER.format(z), deplie(G, z) | dict(empreinte=np.frombuffer(empreinte(G["obj"]["D" + z]).encode(), "u1")))


def pose(formes: dict, zones: str) -> str:
    """bake.py : donne aux objets Blender des étages qu'il calcule leur place dans la carte (coordonnées u1), et refait la découpe si besoin ; rend les étages qui en ont une.
    Les faces laissées de côté sont mises hors de l'image"""
    zones = "".join(z for z in zones if z in "GABC" and z in formes)
    if not zones:
        return ""
    G = sortie.lire_geometrie()
    for z in zones:
        if "D" + z not in lit(G, False):
            ecrit(G, z)
        tri, uv = lit(G, False)["D" + z]
        me, dans = formes[z].data, np.zeros(len(uv), bool)
        dans[G["obj"]["D" + z]["T"][tri]] = True
        assert len(me.loops) == len(uv), z
        me.uv_layers.new(name="u1").data.foreach_set("uv", np.where(dans[:, None], uv, -1).astype("f4").ravel())
    return zones


def calculees(G: dict, bk: str) -> dict:
    """lumiere.py : {étage : formes de la carte, comme un tableau de faces planes}, pour les étages dont bake.py a calculé la carte"""
    R = {}
    for k, (tri, uv) in lit(G).items():
        o, z = G["obj"][k], k[1:]
        if all(os.path.exists(f"{bk}M{z}.{i}.npy") for i in "12s"):
            R[z] = dict(o, u1=uv, T=o["T"][tri], tp=o["tp"][tri])
    return R


def points(U: np.ndarray) -> list:
    """points d'image dont le centre tombe dans chaque triangle ; U : (n, 3, 2), en points d'image. Rend le rang du triangle, la colonne, la ligne et le poids des trois coins"""
    bas, haut = np.floor(U.min(1) - 0.5).astype(int), np.ceil(U.max(1) - 0.5).astype(int) + 1
    D, S = _det(U), []
    c = 2 ** np.ceil(np.log2(np.maximum((haut - bas).max(1), 1))).astype(int)
    for k in np.unique(c[np.abs(D) > 1e-9]):  # triangles de taille voisine, ensemble
        y, x = np.mgrid[:k, :k].astype("i4")
        g = np.flatnonzero((c == k) & (np.abs(D) > 1e-9))
        for b in np.array_split(g, max(1, len(g) * k * k // 300000)):
            X, Y, a, d = bas[b, 0][:, None] + x.ravel(), bas[b, 1][:, None] + y.ravel(), U[b][:, :, :, None], D[b][:, None]
            px, py = X + 0.5 - a[:, 0, 0], Y + 0.5 - a[:, 0, 1]
            u, v = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]
            w1, w2 = (px * v[:, 1] - py * v[:, 0]) / d, (u[:, 0] * py - u[:, 1] * px) / d
            i, j = np.nonzero((w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6))
            S.append((b[i].astype("i4"), X[i, j].astype("i2"), Y[i, j].astype("i2"), np.stack([1 - w1[i, j] - w2[i, j], w1[i, j], w2[i, j]], 1).astype("f4")))
    return [np.concatenate(q) for q in zip(*S)]


def raccorde(image: np.ndarray, o: dict) -> np.ndarray:
    """lumiere.py : accorde les morceaux entre eux. Chacun est débruité à part ; le long d'une couture, les deux côtés d'un même coussin diffèrent de quelques pour cent, et
    l'œil suit la ligne. On cherche la correction la plus douce qui les rend égaux sur tous les bords communs, là où la surface ne fait pas d'arête"""
    import cv2
    from scipy.sparse import coo_matrix, diags
    from scipy.sparse.linalg import splu

    T, U = o["T"], o["u1"].astype("f8") * COTE
    coins = np.unique(T)
    _, i, n = np.unique(np.round(U[coins] * 32).astype("i8") @ (1 << 20, 1), return_index=True, return_inverse=True)
    rang = np.zeros(len(U), int)
    rang[coins] = n.ravel()  # un point par place dans l'image
    m, P, N, t = len(i), o["P"][coins[i]].astype("f8"), _norme(o["N"][coins[i]].astype("f8")), rang[T]
    l = np.log(image + 0.004).astype("f4")

    # clarté de chaque côté, lue un point d'image à l'intérieur
    c, f, w = U[T].mean(1, keepdims=True) - U[T], np.zeros((m, 3)), np.zeros(m)
    q = (U[T] + c * np.minimum(1, 1.0 / np.maximum(np.linalg.norm(c, axis=2, keepdims=True), 1e-9)) - 0.5).reshape(-1, 2)
    b = np.floor(q).astype(int)
    d = q - b
    for x, y, p in ((0, 0, (1 - d[:, 0]) * (1 - d[:, 1])), (1, 0, d[:, 0] * (1 - d[:, 1])), (0, 1, (1 - d[:, 0]) * d[:, 1]), (1, 1, d[:, 0] * d[:, 1])):
        v = l[np.clip(b[:, 1] + y, 0, COTE - 1), np.clip(b[:, 0] + x, 0, COTE - 1)]
        f += _moyennes(t.ravel(), v, p, m)
        w += np.bincount(t.ravel(), p, m)
    f /= np.maximum(w, 1e-9)[:, None]

    # bords communs : même endroit, même orientation, deux places dans l'image
    k = np.unique(np.round(P * 10000).astype("i8") @ np.array([73856093, 19349663, 83492791]), return_inverse=True)[1].ravel()
    s = np.argsort(k, kind="stable")
    x, y = [], []
    for e in (1, 2, 3):
        a, z = s[:-e], s[e:]
        g = (k[a] == k[z]) & (np.einsum("ij,ij->i", N[a], N[z]) > 0.9)
        x.append(a[g])
        y.append(z[g])
    x, y = np.concatenate(x), np.concatenate(y)
    E = np.unique(np.sort(np.r_[t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], 1), axis=0)
    E = E[E[:, 0] != E[:, 1]]
    d = f[x] - f[y]
    fort = 100 * np.exp(-((d.mean(1) / 0.35) ** 2))  # un grand écart n'est pas un défaut : la lumière tombe vraiment d'un coup, au bord d'un contact
    a, z, p = np.r_[E[:, 0], x], np.r_[E[:, 1], y], np.r_[np.ones(len(E)), fort]
    A = coo_matrix((np.r_[p, p], (np.r_[a, z], np.r_[z, a])), (m, m)).tocsr()
    A = (diags(np.asarray(A.sum(1)).ravel() + 0.002) - A).tocsc()
    ecart = np.zeros((m, 3))
    np.add.at(ecart, x, -fort[:, None] * d)
    np.add.at(ecart, y, fort[:, None] * d)
    g = np.clip(splu(A, permc_spec="MMD_AT_PLUS_A", options=dict(SymmetricMode=True)).solve(ecart), -0.4, 0.4).astype("f4")

    # la correction passe des points aux surfaces, puis à leur marge
    i, X, Y, w = points(U[T])
    G, fait = np.zeros((COTE, COTE, 3), "f4"), np.zeros((COTE, COTE), "u1")
    G[Y, X], fait[Y, X] = np.einsum("nk,nkc->nc", w, g[t[i]]), 1
    lab = cv2.distanceTransformWithLabels(1 - fait, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]
    ys, xs = np.nonzero(fait)
    ou = np.zeros((lab.max() + 1, 2), "i4")
    ou[lab[ys, xs]] = np.c_[ys, xs]
    G = G[ou[lab, 0], ou[lab, 1]]
    avant, apres = (100 * float(np.median(np.abs((v[x] - v[y]).mean(1)))) if len(x) else 0.0 for v in (f, f + g))
    print(f"raccords : {len(x)} points communs, écart médian {avant:.1f} % -> {apres:.1f} %, correction d'au plus {100 * np.quantile(np.abs(g), 0.99):.0f} % sur 99 points sur 100", flush=True)
    return np.maximum(np.exp(l + G) - 0.004, 0).astype("f4")


ETOFFES = ("lin", "sofa", "teddy", "eponge", "tartan", "toilebleue", "housse")  # comme dans app.js


def etoffes_fines(zones: str) -> dict:
    """{étage : (objet, points, normales)} des étoffes du modèle fin, celui des photos ; à lancer avec MAISON_FIN=1"""
    assert os.environ.get("MAISON_FIN") == "1", "MAISON_FIN=1 nécessaire"
    sys.path.insert(0, sortie.RACINE + "/core/model")
    import lib

    pose_, modele = lib.add, lib.ph

    def add(zone: str, m: str, vs: list, fs: list, uv: list | None = None, *a, **k) -> None:  # le reste du modèle ne sert pas ici : sans ses faces, tout tient en moins d'un gigaoctet
        utile = (lib.cur[0] or zone) in zones and not m.startswith("ph:")
        pose_(zone, m, vs, fs if utile else [], uv if utile else [], *a, **k)

    def ph(*a, **k) -> object:  # modèles importés, allégés comme dans l'application
        lib.FIN = False
        try:
            return modele(*a, **k)
        finally:
            lib.FIN = True

    lib.add, lib.ph = add, ph  # avant plan : les niveaux prennent ces deux-là
    from plan import dense, dense_ob

    R = {}
    for z in zones:
        L = []
        for (m, vs, fs, *_), o in zip(dense[z], dense_ob[z]):
            if m.startswith(ETOFFES):
                P, a = np.asarray(vs, float), np.array([(f[0], f[i], f[i + 1]) for f in fs for i in range(1, len(f) - 1)])
                n, N = np.cross(P[a[:, 1]] - P[a[:, 0]], P[a[:, 2]] - P[a[:, 0]]), np.zeros_like(P)
                for i in range(3):
                    np.add.at(N, a[:, i], n)
                L.append((np.full(len(P), o), P.astype("f4"), _norme(N).astype("f4")))
        R[z] = [np.concatenate(q) for q in zip(*L)]
    return R


def relief(G: dict, z: str, fin: tuple) -> None:
    """étoffes à grande maille : R<z>.webp donne à chaque point de la carte des meubles la normale du tissu fin des photos (axes de l'application, 0 à 255). Les plis que la
    maille de l'application ne garde pas y sont ; aucun calcul de lumière"""
    import cv2
    from PIL import Image
    from scipy.spatial import cKDTree

    o, (tri, uv) = G["obj"]["D" + z], lit(G)["D" + z]
    t = np.flatnonzero(tri & np.array([m.startswith(ETOFFES) for m in o["mats"]])[o["mi"][o["tp"]]])
    T, noms, (fo, fP, fN) = o["T"][t], np.array(G["noms"]), fin
    i, x, y, w = points(uv[T].astype("f8") * COTE)
    I, ot = np.full((COTE, COTE, 3), 128, "u1"), noms[o["ob"][o["tp"][t]]]
    fait, loin = np.zeros((COTE, COTE), "u1"), 0
    for n in np.unique(ot):  # chaque objet ne prend que son propre tissu
        k, f = np.flatnonzero(ot[i] == n), fo == n
        if not f.any():
            continue
        A = cKDTree(np.c_[fP[f], 0.02 * fN[f]])  # au plus près, et tourné du même côté
        for s in np.array_split(k, max(1, len(k) // 100000)):
            c = T[i[s]]
            p, q = (np.einsum("nk,nkc->nc", w[s], o[a][c]) for a in "PN")
            q = _norme(q)
            d, j = A.query(np.c_[p, 0.02 * q], k=6)
            v = _norme((fN[f][j] / (d + 0.002)[..., None] ** 2).sum(1))
            bon = (d[:, -1] < 0.028) & (np.einsum("nc,nc->n", v, q) > 0.2)  # seulement au milieu de points serrés : un panneau tendu garde sa normale
            loin += int((~bon).sum())
            v = np.where(bon[:, None], v, q)
            I[y[s], x[s]] = np.round(np.c_[v[:, 0], v[:, 2], -v[:, 1]] * 127 + 128)
            fait[y[s], x[s]] = 1
    lab = cv2.distanceTransformWithLabels(1 - fait, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)  # une marge autour de chaque morceau
    ys, xs = np.nonzero(fait)
    ou = np.zeros((lab[1].max() + 1, 2), int)
    ou[lab[1][ys, xs]] = np.c_[ys, xs]
    b = (lab[0] > 0) & (lab[0] < 6)
    I[b] = I[ou[lab[1][b], 0], ou[lab[1][b], 1]]
    f = sortie.RACINE + f"/core/lighting/R{z}.webp"
    Image.fromarray(I[::-1]).save(f, quality=90, method=6)  # première ligne en bas, comme les cartes de lumière
    print(f"relief des étoffes {z} : {len(i)} points, dont {loin} sans tissu fin, {os.path.getsize(f) >> 10} Ko", flush=True)


def signe(z: str) -> None:
    """lumiere.py : note pour quelle découpe l'image M<z>.webp a été faite"""
    J = json.load(open(SIGNES)) if os.path.exists(SIGNES) else {}
    J[z] = _signature(_lire(z)["uv"])
    with open(SIGNES + ".neuf", "w") as f:
        json.dump(J, f, sort_keys=True)
    os.replace(SIGNES + ".neuf", SIGNES)


def pretes(G: dict) -> dict:
    """web.py : comme lit(), pour les étages dont l'image est là et correspond à la découpe"""
    J, R = json.load(open(SIGNES)) if os.path.exists(SIGNES) else {}, {}
    for k, (tri, uv) in lit(G).items():
        if J.get(k[1:]) == _signature(_lire(k[1:])["uv"]) and os.path.exists(sortie.RACINE + f"/core/lighting/M{k[1:]}.webp"):
            R[k] = tri & ~ranges(G, G["obj"][k])[G["obj"][k]["tp"]], uv
        else:
            print("carte des meubles sans lumière, étage", k[1:], ": une valeur par sommet (bake.py --meubles, puis lumiere.py)")
    return R


if __name__ == "__main__":
    G = sortie.lire_geometrie()
    if "--plis" in sys.argv:
        sys.argv.remove("--plis")
        for z, f in etoffes_fines(sys.argv[1] if len(sys.argv) > 1 else "ABCG").items():
            relief(G, z, f)
        sys.exit()
    for z in sys.argv[1] if len(sys.argv) > 1 else "ABCG":
        ecrit(G, z)
