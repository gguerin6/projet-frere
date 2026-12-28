"""Environs : relief, routes et maisons autour de la maquette, jusqu'à 115 m. Vus en marchant, masqués dans les vues d'ensemble.

Relief : LiDAR au bord de la maquette, RGE ALTI au-delà. Routes et maisons : BD TOPO (core/data/environs.json) ; au nord de la route du Camp,
LiDAR et vues de rue (building.json, « voisins_nord »). Fenêtres, matières, couleurs et arbres isolés sont supposés. Plus loin, c'est le panorama
(pipeline/paysage.py). Rien ici n'est praticable.
"""
import json
import random as hasard

from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay, cKDTree

from arbres_proches import ARBRES, CENTRE, HAUTEUR, LARGEUR
from equipements import *
from exterieur import AB, XA, XB, YA, YB, _t, _z, voisin
from voisinage import ETAGE, Mur, balustrade, caisse, maison, neige_toit, percements, tranche

ENV = json.load(open(RACINE + "/core/data/environs.json", encoding="utf-8"))
_g = np.array(ENV["relief"]["z"], float)
BORD = 112.0  # demi-côté de l'emprise, autour du centre de la maison
CX, CY = W / 2, DP / 2
AIRE = np.array([(-4.6, 15.3), (19.6, 11.8), (19.45, 14.45), (10.2, 16.25), (8.95, 19.65), (-2.8, 20.0), (-2.9, 17.6)])  # sol stabilisé devant les garages au nord
DEMI = {"Sentier": 0.5, "Escalier": 0.6, "Chemin": 1.2, "Route empierrée": 1.5}
doux = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
mat("arbres", "projet_arbres", 1.0, rough=1.0, kind="decoupe", nor="none")  # images calculées par pipeline/arbres.py --planche


def grille_z(a: np.ndarray, x0: float, y0: float, pas: float, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    return map_coordinates(a, [(y - y0) / pas, (x - x0) / pas], order=1, mode="nearest")


def brut(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """relevé : LiDAR dans la maquette, RGE ALTI au-delà, raccordé au bord sur une dizaine de mètres"""
    lidar = lambda x, y: grille_z(_z, _t["x0"], _t["y0"], _t["pas"], x, y)
    ign = lambda x, y: grille_z(_g, ENV["relief"]["x0"], ENV["relief"]["y0"], ENV["relief"]["pas"], x, y)
    xb, yb = np.clip(x, XA, XB), np.clip(y, YA, YB)
    return np.where((x == xb) & (y == yb), lidar(x, y), ign(x, y) + (lidar(xb, yb) - ign(xb, yb)) * np.exp(-((hors(x, y) / 9) ** 2)))


def hors(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """distance à la maquette"""
    return np.hypot(x - np.clip(x, XA, XB), y - np.clip(y, YA, YB))


# ---------------------------------------------------------------- routes : axe tous les 50 cm, raccordé à celui de la maquette
def axes() -> np.ndarray:
    """x, y, demi-largeur, chemin de terre (0 ou 1), direction, un point sur quatre retenu pour le maillage"""
    out = []
    for v in ENV["voies"]:
        P = np.array(v["points"], float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        n = max(2, round(s[-1] / 0.5) + 1)
        t = np.linspace(0, s[-1], n)
        x, y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
        for _ in range(3 if n > 12 else 0):  # arrondit les angles de la ligne brisée
            x[4:-4], y[4:-4] = [np.convolve(a, np.ones(9) / 9, "valid") for a in (x, y)]
        d = np.full(n, (v["largeur"] or 2 * DEMI.get(v["nature"], 1.5)) / 2)
        for xb, sens in ((XA, -1), (XB, 1)):  # la chaussée de la maquette, relevée sur place, commande au bord
            k = np.nonzero(np.diff(np.sign(x - xb)))[0]
            for yb, demi in (((AB["route_des_launes"]["y"][0] + AB["route_des_launes"]["y"][1]) / 2, 3.1), (15.7 if xb == XA else 10.55, 1.8)):
                if len(k) and abs(y[k[0]] - yb) < 4:
                    f = np.where((x - xb) * sens > 0, np.exp(-(((x - xb) / 12) ** 2)), 1)
                    y, d = y + (yb - y[k[0]]) * f, d + (demi - d) * f
        ux, uy = np.gradient(x), np.gradient(y)
        q = np.hypot(ux, uy)
        out.append(np.c_[x, y, d, np.full(n, float(v["nature"] in DEMI)), ux / q, uy / q, np.arange(n) % 4 == 0])
    A = np.concatenate(out)
    return A[(np.abs(A[:, 0] - CX) < BORD + 6) & (np.abs(A[:, 1] - CY) < BORD + 6)]


AXE = axes()
_axe = cKDTree(AXE[:, :2])
Z_AXE = brut(AXE[:, 0], AXE[:, 1])
_v = _axe.query_ball_point(AXE[:, :2], 5.0)
Z_AXE = np.array([Z_AXE[i].mean() for i in _v])


def au_bord(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """distance au bord de la chaussée la plus proche (négative dessus) et rang du point d'axe"""
    d, i = _axe.query(np.c_[x, y])
    return d - AXE[i, 2], i


def dans(p: np.ndarray, C: np.ndarray) -> np.ndarray:
    """points contenus dans un polygone"""
    a, b = C, np.roll(C, -1, 0)
    k = (a[:, 1] > p[:, None, 1]) != (b[:, 1] > p[:, None, 1])
    u = a[:, 0] + (p[:, None, 1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1])
    return (k & (p[:, None, 0] < u)).sum(1) % 2 == 1


def terre(x, y):
    """altitude du sol, chaussées aplanies ; accepte des nombres ou des tableaux"""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    z = brut(x, y)
    e, i = au_bord(x, y)
    z = z + (Z_AXE[i] - z) * (1 - doux(0.3, 3.0, e)) * (1 - np.exp(-((hors(x, y) / 5) ** 2)))
    dedans = np.minimum(np.minimum(x - XA, XB - x), np.minimum(y - YA, YB - y))
    z = z - 0.10 * np.clip(dedans / 0.4, 0, 1) + 0.004  # passe sous la maquette, affleure à son bord
    return z if len(z) > 1 else float(z[0])


def elargi(C: list, d: float) -> np.ndarray:
    """contour repoussé de d vers l'extérieur"""
    P = np.array(C, float)
    q = np.roll(P, -1, 0)
    if (P[:, 0] * q[:, 1] - q[:, 0] * P[:, 1]).sum() < 0:
        P = P[::-1]
    u = np.roll(P, -1, 0) - P
    u /= np.linalg.norm(u, axis=1)[:, None]
    n = np.c_[u[:, 1], -u[:, 0]]
    m = np.roll(n, 1, 0)
    return P + d * (n + m) / (1 + (n * m).sum(1))[:, None]


MAISONS = [elargi(b["contour"], 0.35) for b in [*ENV["batiments"], *AB["voisins_nord"], *AB["voisins"]]]  # le relief s'arrête net au pied des murs


def maillage() -> tuple[np.ndarray, np.ndarray]:
    """points et triangles : bords de chaussée respectés, mailles de 2 m près de la maquette à 6 m au loin"""
    q = AXE[AXE[:, 6] > 0]
    nx, ny = -q[:, 5], q[:, 4]
    bords = [np.c_[q[:, 0] + s * nx * (q[:, 2] + k), q[:, 1] + s * ny * (q[:, 2] + k)] for k in (0.0, 1.2) for s in (-1, 1)]
    e = 0.4
    cadre = [np.array([(x, y) for x in np.arange(XA + e, XB - e + 0.1, 1.0) for y in (YA + e, YB - e)] + [(x, y) for y in np.arange(YA + e, YB - e + 0.1, 1.0) for x in (XA + e, XB - e)]),
             np.array([(x, y) for x in np.arange(XA, XB + 0.1, 1.0) for y in (YA, YB)] + [(x, y) for y in np.arange(YA, YB + 0.1, 1.0) for x in (XA, XB)])]
    semis = []
    for pas, d0, d1 in ((2.0, 0.8, 18.0), (3.6, 18.0, 45.0), (6.0, 45.0, 400.0)):
        g = np.arange(-BORD, BORD + pas, pas)
        x, y = [a.ravel() for a in np.meshgrid(np.minimum(g, BORD) + CX, np.minimum(g, BORD) + CY)]
        d = hors(x, y)
        m = (d > d0) & (d <= d1) & (au_bord(x, y)[0] > 1.2 + pas * 0.45)
        semis.append(np.c_[x, y][m])
    pts = np.zeros((0, 2))
    pas_a_pas = lambda C, p: np.concatenate([np.linspace(a, b, max(2, round(math.dist(a, b) / p) + 1), endpoint=False) for a, b in zip(C, np.roll(C, -1, 0))])
    pieds = np.concatenate([pas_a_pas(C, 2.2) for C in MAISONS])
    semis = [g[~np.any([dans(g, C) for C in MAISONS], 0)] for g in semis]
    for lot, ecart in [(cadre[0], 0.3), (cadre[1], 0.3), (pas_a_pas(AIRE, 1.0), 0.5), (pieds, 0.5), (bords[0], 0.7), (bords[1], 0.7), (q[:, :2], 0.9), (bords[2], 0.8), (bords[3], 0.8), *[(s, 1.0) for s in semis]]:
        lot = lot[(np.abs(lot - (CX, CY)).max(1) <= BORD + 0.01)]
        if len(pts):
            lot = lot[cKDTree(pts).query(lot)[0] > ecart]
        inside = (np.minimum(lot[:, 0] - XA, XB - lot[:, 0]) > e + 0.01) & (np.minimum(lot[:, 1] - YA, YB - lot[:, 1]) > e + 0.01)
        lot = lot[~inside]
        garde = []
        if len(lot):
            t = cKDTree(lot)
            pris = np.zeros(len(lot), bool)
            for i, v in enumerate(t.query_ball_point(lot, ecart)):
                if not any(pris[j] for j in v if j < i):
                    pris[i] = True
                    garde.append(i)
        pts = np.concatenate([pts, lot[garde]])
    T = Delaunay(pts).simplices
    c = pts[T].mean(1)
    T = T[~((c[:, 0] > XA + e) & (c[:, 0] < XB - e) & (c[:, 1] > YA + e) & (c[:, 1] < YB - e))]
    a, b, d = pts[T[:, 0]], pts[T[:, 1]], pts[T[:, 2]]
    aire = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (d[:, 0] - a[:, 0])
    T = np.where((aire < 0)[:, None], T[:, ::-1], T)[np.abs(aire) > 0.02]
    return pts, T


def surface(zone: str, m: str, z: np.ndarray, T: np.ndarray) -> None:
    ix, inv = np.unique(T, return_inverse=True)
    P = np.c_[PTS[ix], z[ix]]
    s = MAT[m]["scale"]
    add(zone, m, P, inv.reshape(-1, 3).tolist(), [(P[i, 0] / s, P[i, 1] / s) for i in inv.ravel()], True, 60)


PTS, TRI = maillage()
_z_sol = terre(PTS[:, 0], PTS[:, 1])
_c = PTS[TRI].mean(1)
_e, _i = au_bord(_c[:, 0], _c[:, 1])
_route = (_e < 0.02) & (AXE[_i, 3] == 0) | dans(_c, AIRE)
_terre = (_e < 0.02) & (AXE[_i, 3] == 1) & ~_route
ob("ext-environs-relief", "Relief autour de la maison", "terrain")
surface("X", "herbe", _z_sol, TRI[~_route & ~_terre])
ob("ext-environs-routes", "Routes et chemins alentour", "terrain")
surface("X", "asphalte", _z_sol, TRI[_route])
if _terre.any():
    surface("X", "terre", _z_sol, TRI[_terre])

# ---------------------------------------------------------------- maisons
LOTS: dict[tuple, list] = {}


def pose(m: str, P: list, dehors: tuple, lm: float = 0, zone: str = "X") -> None:
    """face orientée à l'opposé de « dehors », versée en une fois avec les autres faces de même matière"""
    p = np.array(P)
    n = np.cross(p[1:-1] - p[0], p[2:] - p[0]).sum(0)
    if np.linalg.norm(n) > 1e-5:
        LOTS.setdefault((zone, m), []).append(P if n @ (p.mean(0) - np.array(dehors, float)) > 0 else P[::-1])


def suite(m: str, P: list, dehors: tuple, lm: float = 0, zone: str = "X") -> None:
    """partie d'un bâtiment voisin qui dépasse de la maquette"""
    for v, s in ((XA, -1), (XB, 1)):
        q = tranche([tuple(map(float, p)) for p in P], 0, v, s)
        if len(q) > 2:
            pose(m, q, dehors, lm, zone)


def trame(m: str, P: list) -> list:
    """position dans la texture, continue d'une face à l'autre d'un même mur ; bois dans le sens des planches, bardage vertical"""
    p, g, s = np.array(P), MAT[m]["grain"], MAT[m]["scale"]
    n = np.cross(p[1:-1] - p[0], p[2:] - p[0]).sum(0)
    n /= np.linalg.norm(n)
    u = np.array([-n[1], n[0], 0]) / math.hypot(n[0], n[1]) if abs(n[2]) < 0.98 else np.array([1.0, 0, 0])
    a, b = p @ u, p @ np.cross(n, u)
    w, h = np.ptp(a), np.ptp(b)
    if m == "bardage" or (g == "u" and h > w) or (g == "v" and w > h):
        a, b = b, a
    return list(zip(a / s, b / s))


def verse(zone: str) -> None:
    for (z, m), L in [*LOTS.items()]:
        if z == zone:
            n = np.cumsum([0] + [len(P) for P in L])
            add(z, m, [p for P in L for p in P], [tuple(range(a, b)) for a, b in zip(n, n[1:])], [t for P in L for t in trame(m, P)], False)
            del LOTS[(z, m)]


VUES = {(23.2, -27.0): ("voisin_ocre", False, ""), (4.1, -56.4): ("voisin_blanc", True, "y")}  # aperçues depuis la route : mur, étage en bois, faîtage


def style(i: int, b: dict) -> list:
    """une maison de la BD TOPO : volume relevé, façades supposées"""
    r = hasard.Random(1798 + i)
    C = [tuple(p) for p in b["contour"]]
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(C, C[1:] + C[:1])) < 0:
        C = C[::-1]
    c = [math.dist(C[j], C[j + 1]) for j in (0, 1)]
    zc = [terre(*p) for p in C]
    sol = b["sol_z"] if b["sol_z"] is not None else min(zc)
    zf = b["faitage_z"] or sol + (b["hauteur"] or 4) + 1
    zf = max(zf, max(zc) + 2.3)
    pente = min(c) / 2
    ze = min(zf - 0.36 * pente, max(b["egout_z"] or zf - 0.45 * pente, zf - 0.62 * pente))
    zb = min(*zc, sol) - 0.8
    leger = b["leger"] or min(c) < 3.6 or ze - min(zc) < 2.6
    mur = "bardage" if leger else r.choice(["voisin_blanc", "voisin_blanc", "voisin", "voisin", "voisin_ocre", "pierre"])
    bois = not leger and r.random() < 0.5
    vu = next((v for (x, y), v in VUES.items() if math.dist((x, y), (sum(p[0] for p in C) / 4, sum(p[1] for p in C) / 4)) < 4), None)
    if vu:
        mur, bois = vu[:2]
    bandes = lambda j: [(sol + 2.9, mur), (99, "bardage")] if bois and ze > sol + 4.4 else [(99, mur)]
    toit = r.choice(["voisintoit", "voisintoit2"])
    pans = maison(pose, C, zb, ze, zf, bandes, lambda j, m, h: [] if leger else percements(m, h, sol, terre, r.choice(["gd", "gd", ""])), vu[2] if vu else "", "pans", toit, terre)
    if not leger:
        sud = min(range(4), key=lambda j: (C[(j + 1) % 4][1] - C[j][1]) * 0 - (C[(j + 1) % 4][0] - C[j][0]))
        m = Mur(C[sud], C[(sud + 1) % 4])
        for k in (1, 2):
            z = sol + ETAGE * k
            if m.L > 5.5 and ze > z + 2.0 and r.random() < 0.6 and terre(*m(m.L / 2, 0, 1)[:2]) < z - 1.2:
                caisse(pose, "voisin_blanc" if not bois else "bois_ext", m, 0.4, m.L - 0.4, 0, 1.0, z - 0.14, z)
                balustrade(pose, m, 0.4, m.L - 0.4, 0.95, z)
        f = pans[0]
        u = r.uniform(0.25, 0.4)
        x, y = f[3][0] + (f[2][0] - f[3][0]) * u, f[3][1] + (f[2][1] - f[3][1]) * u
        b_ = Mur((x + 0.5, y - 0.3), (x + 1.1, y - 0.3))
        caisse(pose, "voisin", b_, 0, 0.6, -0.6, 0, zf - 0.6, zf + 0.9, sans="B")
    return pans


def nord(v: dict) -> list:
    """bâtiments au bord nord de la route du Camp : volumes d'après le LiDAR et les vues de rue"""
    C, sol, ze, zf = [tuple(p) for p in v["contour"]], v["sol_z"], v["egout_z"], v["faitage_z"]
    n, zb = v["nom"], min(terre(*p) for p in v["contour"]) - 0.8
    M = [Mur(C[j], C[(j + 1) % 4]) for j in range(4)]
    ouv = lambda j, m, h: percements(m, h, sol, terre)
    bandes = {"enduit blanc": [(99, "voisin_blanc")], "pierre": [(99, "pierre")], "bois": [(sol + 5.6, "voisin_blanc"), (99, "bardage")], "enduit et bois": [(sol + 2.7, "pierre"), (sol + 5.4, "voisin_blanc"), (99, "bardage")]}[v["matiere"]]
    if n.startswith("Garages sous"):
        ouv = lambda j, m, h: [(2.7, 3.85, 7.45, 8.15, "fenetre", ""), (4.0, 5.15, 7.45, 8.15, "fenetre", ""), (5.6, 8.4, 5.2, 8.2, "garage")] if j == 0 else []
    elif n.startswith("Garages blancs"):
        ouv = lambda j, m, h: [(a, a + 2.1, 6.1, 8.7, "garage") for a in (0.7, 3.5, 6.3, 9.1)] if j == 0 else percements(m, h, sol, terre, "")
    elif n.startswith("Remise"):
        ouv = lambda j, m, h: [(0.9, 1.7, 6.3, 7.9, "porte")] if j == 1 else []
    pans = maison(pose, C, zb, ze, zf, lambda j: bandes, ouv, v.get("faitage", ""), v["toit"], "voisintoit", terre)
    if v["toit"] == "terrasse":
        for j, m in enumerate(M):
            caisse(pose, "voisin_blanc", m, -0.12, m.L + 0.12, -0.2, 0.12, ze - 0.02, ze + 0.16)
            balustrade(pose, m, 0, m.L, 0, ze + 0.16, 0.9)
    for j, a0, a1, z in {"Maison haute": [(0, 0.4, 8.5, 14.6), (0, 0.4, 8.5, 11.9)], "Chalet à b": [(3, 0.3, 8.4, 7.25), (3, 0.3, 8.4, 9.95), (0, 0.3, 7.8, 7.25), (0, 0.3, 7.8, 9.95)]}.get(n[:12] if n.startswith("Maison h") else n[:10], []):
        caisse(pose, "bois_ext", M[j], a0, a1, 0, 1.15, z - 0.16, z)
        balustrade(pose, M[j], a0, a1, 1.1, z)
    return pans


ob("ext-environs-maisons", "Maisons alentour", "terrain")
PANS = [p for i, b in enumerate(ENV["batiments"]) for p in style(i, b)] + [p for v in AB["voisins_nord"] for p in nord(v)]
verse("X")
PANS_VOISINS = []
for i in range(len(AB["voisins"])):
    PANS_VOISINS += voisin(i, suite, False)
verse("X")
ob("ext-environs-arbres", "Arbres isolés", "terrain")
for i, (x, y, h) in enumerate(ARBRES):
    z, d = terre(x, y), np.array((CENTRE[0] - x, CENTRE[1] - y))
    ux, uy = np.array((-d[1], d[0])) / np.hypot(*d) * LARGEUR * h / 2  # vers la droite, vu de la maison
    a, b = i / len(ARBRES), (i + 1) / len(ARBRES)
    add("X", "arbres", [(x - ux, y - uy, z - 0.02 * h), (x + ux, y + uy, z - 0.02 * h), (x + ux, y + uy, z + (HAUTEUR - 0.02) * h), (x - ux, y - uy, z + (HAUTEUR - 0.02) * h)], [(0, 1, 2, 3)], [(a, 0), (b, 0), (b, 1), (a, 1)], False)

# ---------------------------------------------------------------- neige
ob("ext-neige-environs", "Neige alentour", "neige-terrain")
_g3 = AXE[AXE[:, 3] == 0]  # seules les routes sont déneigées ; chemins et sentiers restent sous la neige
_d, _k = cKDTree(_g3[:, :2]).query(PTS)
_eb = _d - _g3[_k, 2]
_ep = 0.40 + 0.22 * np.exp(-(((_eb - 1.2) / 0.9) ** 2))
_ep[np.unique(TRI[_route])] = 0.02  # au bord de la chaussée, la couche finit à rien
surface("N", "neige", _z_sol + _ep, TRI[~_route])
for g3 in PANS:
    neige_toit(lambda m, P, c, lm: pose(m, P, c, lm, "N"), g3)
for g3 in PANS_VOISINS:
    neige_toit(lambda m, P, c, lm: suite(m, P, c, lm, "N"), g3)
verse("N")
