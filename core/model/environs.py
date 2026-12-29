"""Environs : relief, routes et maisons autour de la maquette, jusqu'à 115 m. Vus en marchant, masqués dans les vues d'ensemble.

Relief : LiDAR au bord de la maquette, RGE ALTI au-delà. Routes et maisons : BD TOPO (core/data/environs.json) ; au nord de la route du Camp,
LiDAR et vues de rue (building.json, « voisins_nord »). Arbres, haies, couleur des toits, sols et marquage : photographie aérienne (releve-ortho.json).
Fenêtres et enduits sont supposés. Plus loin, c'est le panorama (pipeline/paysage.py). Rien ici n'est praticable.
"""
import json
import random as hasard

import shapely
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay, cKDTree

from arbres_proches import CENTRE, IMAGES_ARBRES, HAUTEUR, LARGEUR, plants
from equipements import *
from exterieur import AB, XA, XB, YA, YB, _t, _z, biais, epaisseur, voisin
from voisinage import ETAGE, RELEVE, Lot, Mur, balustrade, caisse, maison, neige_toit, percements, teinte_toit, tranche

ENV = json.load(open(RACINE + "/core/data/environs.json", encoding="utf-8"))
_g = np.array(ENV["relief"]["z"], float)
BORD = 112.0  # demi-côté de l'emprise, autour du centre de la maison
CX, CY = W / 2, DP / 2
AIRE = np.array([(-4.6, 15.3), (19.6, 11.8), (19.55, 14.95), (10.7, 16.65), (9.4, 20.1), (-3.3, 20.45), (-3.4, 17.6)])  # enrobé devant les garages au nord, jusque sous leurs murs
SOLS = [(s["matiere"], np.array(s["contour"], float)) for s in RELEVE["sols"]]  # sols nus vus sur la photographie aérienne ; le premier qui contient un point l'emporte
_b = np.array(RELEVE["route"]["bande_sombre"])
SOLS.insert(0, ("enrobe_reprise", np.r_[_b + (0, 0.5), _b[::-1] - (0, 0.5)]))
ACC = 0.35  # largeur de l'accotement, de l'enrobé à l'herbe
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
    """x, y, demi-largeur, chemin de terre (0 ou 1), direction, un point sur quatre retenu pour le maillage, rang de la voie"""
    out = []
    for rang, v in enumerate(ENV["voies"]):
        P = np.array(v["points"], float)
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        n = max(2, round(s[-1] / 0.5) + 1)
        t = np.linspace(0, s[-1], n)
        x, y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
        for _ in range(3 if n > 12 else 0):  # arrondit les angles de la ligne brisée
            x[4:-4], y[4:-4] = [np.convolve(a, np.ones(9) / 9, "valid") for a in (x, y)]
        d = np.full(n, (v["largeur"] or 2 * DEMI.get(v["nature"], 1.5)) / 2)
        for (ya, da), (yb, db) in (((-10.6, 3.3), (sum(AB["route_des_launes"]["y"]) / 2, 3.15)), ((15.7, 1.8), (10.55, 1.8))):  # la chaussée de la maquette, relevée sur place, commande au bord ; à l'ouest, celle des Launes est mesurée sur la photographie
            k = [np.nonzero(np.diff(np.sign(x - v)))[0] for v in (XA, XB)]
            if all(len(q) for q in k) and abs(y[k[0][0]] - ya) < 4 and abs(y[k[1][0]] - yb) < 4:
                hors_ = np.where(x < XA, XA - x, np.maximum(0, x - XB))
                f, u = np.exp(-((hors_ / 12) ** 2)), np.clip((x - XA) / (XB - XA), 0, 1)
                y, d = y + ((ya - y[k[0][0]]) * (1 - u) + (yb - y[k[1][0]]) * u) * f, d + (da * (1 - u) + db * u - d) * f
        ux, uy = np.gradient(x), np.gradient(y)
        q = np.hypot(ux, uy)
        out.append(np.c_[x, y, d, np.full(n, float(v["nature"] in DEMI)), ux / q, uy / q, (np.arange(n) % 4 == 0) | (np.arange(n) == n - 1), np.full(n, rang)])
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


def ecart(p: np.ndarray, C: np.ndarray) -> np.ndarray:
    """distance à un polygone, nulle dedans"""
    a, u = C, np.roll(C, -1, 0) - C
    t = np.clip(((p[:, None] - a) * u).sum(2) / (u * u).sum(1), 0, 1)
    return np.where(dans(p, C), 0.0, np.linalg.norm(p[:, None] - a - t[..., None] * u, axis=2).min(1))


RIVE = (np.arange(-9.0, 22.1, 0.5),) * 2
RIVE = (RIVE[0], np.convolve(np.pad(brut(RIVE[0], np.full(len(RIVE[0]), YB - 0.05)), 3, mode="edge"), np.ones(7) / 7, "valid"))  # altitude de la route au bord nord de la maquette


def terre(x, y):
    """altitude du sol, chaussées aplanies ; accepte des nombres ou des tableaux"""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    z = brut(x, y)
    e, i = au_bord(x, y)
    z = z + (Z_AXE[i] - z) * (1 - doux(0.3, 3.0, e)) * (1 - np.exp(-((hors(x, y) / 5) ** 2)))
    n = (y > YB - 1) & (y < 23) & (x > -8) & (x < 23)  # devant les garages, le sol suit la route : le relevé y fait une cuvette qui enterrerait le bas des portes
    if n.any():
        z[n] += (np.interp(x[n], *RIVE) - z[n]) * (1 - doux(0.0, 2.5, ecart(np.c_[x, y][n], AIRE))) * doux(0.0, 0.8, y[n] - YB + 0.4)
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


def pas_a_pas(C: np.ndarray, p: float) -> np.ndarray:
    """points d'un contour, tous les p mètres environ"""
    return np.concatenate([np.linspace(a, b, max(2, round(math.dist(a, b) / p) + 1), endpoint=False) for a, b in zip(C, np.roll(C, -1, 0))])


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


def surface(zone: str, m: str, z: np.ndarray, T: np.ndarray, pts: np.ndarray | None = None) -> None:
    ix, inv = np.unique(T, return_inverse=True)
    P = np.c_[(PTS if pts is None else pts)[ix], z[ix]]
    s = MAT[m]["scale"]
    add(zone, m, P, inv.reshape(-1, 3).tolist(), [(P[i, 0] / s, P[i, 1] / s) for i in inv.ravel()], True, 60)


def chaussees(terre_: int, plus: float = 0.0) -> shapely.Geometry:
    """emprise des routes (0) ou des chemins de terre (1), élargie de « plus »"""
    q = AXE[(AXE[:, 6] > 0) & (AXE[:, 3] == terre_)]
    bord = lambda p, s: (p[0] - s * p[5] * (p[2] + plus), p[1] + s * p[4] * (p[2] + plus))
    return shapely.union_all([shapely.convex_hull(shapely.MultiPoint([bord(a, 1), bord(b, 1), bord(b, -1), bord(a, -1)])) for a, b in zip(q, q[1:]) if a[7] == b[7] and math.dist(a[:2], b[:2]) < 4])


def partage(P: np.ndarray, z: np.ndarray, T: np.ndarray, L: list) -> tuple:
    """range les triangles par sol (L : matière et contour, le premier l'emporte) et coupe ceux que traverse une limite : elle suit le contour, sans dents de scie. Les
    morceaux restent dans le plan de leur triangle et partagent leurs sommets : aucun jour. Rend points, altitudes, triangles et matière de chacun"""
    A = shapely.polygons(np.concatenate([P[T], P[T][:, :1]], 1))
    noms, coupe = np.full(len(T), "herbe", object), np.zeros(len(T), bool)
    libre, touche = np.ones(len(T), bool), []
    for m, C in L:
        shapely.prepare(C)
        t, d = shapely.intersects(C, A), shapely.covers(C, A)
        noms[libre & d & ~coupe] = m
        coupe |= libre & t & ~d
        libre &= ~(d & ~coupe)
        touche.append(t)
    pts, zs, ix = P.tolist(), z.tolist(), {(round(x, 4), round(y, 4)): i for i, (x, y) in enumerate(P.tolist())}
    F, M = T[~coupe].tolist(), noms[~coupe].tolist()
    for i in np.flatnonzero(coupe):
        reste, (a, b, c), h = A[i], P[T[i]], z[T[i]]
        base = np.linalg.inv(np.c_[b - a, c - a])
        for k in range(len(L) + 1):
            if k < len(L) and not touche[k][i]:
                continue
            part = shapely.intersection(reste, L[k][1]) if k < len(L) else reste
            reste = shapely.difference(reste, L[k][1]) if k < len(L) else reste
            for q in shapely.get_parts(part):
                if q.geom_type != "Polygon" or q.area < 2e-5:
                    continue
                for t in shapely.get_parts(shapely.constrained_delaunay_triangles(q)):
                    f = []
                    for x, y in list(t.exterior.coords)[:3]:
                        cle = (round(x, 4), round(y, 4))
                        if cle not in ix:
                            ix[cle] = len(pts)
                            u, v = base @ ((x, y) - a)
                            pts.append((x, y)), zs.append(h[0] + u * (h[1] - h[0]) + v * (h[2] - h[0]))
                        f.append(ix[cle])
                    (x0, y0), (x1, y1), (x2, y2) = (pts[j] for j in f)
                    aire = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
                    if len(set(f)) == 3 and abs(aire) > 1e-7:
                        F.append(f if aire > 0 else f[::-1]), M.append(L[k][0] if k < len(L) else "herbe")
            if shapely.is_empty(reste):
                break
    return np.array(pts), np.array(zs), np.array(F), np.array(M, object)


PTS, TRI = maillage()
_z_sol = terre(PTS[:, 0], PTS[:, 1])
_chaussee = shapely.union_all([chaussees(0), shapely.Polygon(AIRE), *[shapely.Polygon(C) for m, C in SOLS if m == "asphalte"]])
PTS, _z_sol, TRI, _sol = partage(PTS, _z_sol, TRI, [
    ("enrobe_reprise", shapely.intersection(_chaussee, shapely.Polygon(SOLS[0][1]))), ("asphalte", _chaussee), *[(m, shapely.Polygon(C)) for m, C in SOLS[1:] if m != "asphalte"],
    ("terre", chaussees(1)), ("accotement", chaussees(0, ACC))])
_route = np.isin(_sol, ("asphalte", "enrobe_reprise"))
ob("ext-environs-relief", "Relief autour de la maison", "terrain")
surface("X", "herbe", _z_sol, TRI[_sol == "herbe"])
ob("ext-environs-routes", "Routes et chemins alentour", "terrain")
for _m in sorted(set(_sol) - {"herbe"}):
    surface("X", _m, _z_sol, TRI[_sol == _m])
_dessus = LinearNDInterpolator(PTS, _z_sol)
for _x, _y, _p in RELEVE["route"]["rive_nord"] + RELEVE["route"]["rive_sud"]:  # traits de rive ; ceux de la maquette sont dessinés avec elle
    if YA < _y < YB and XA < _x < XB:
        continue
    _dir = np.array((1, _p)) / math.hypot(1, _p)
    _q = np.array([(_x, _y) + _dir * u + np.array((-_dir[1], _dir[0])) * v for v in (-0.075, 0.075) for u in np.linspace(-1.5, 1.5, 5)])
    add("X", "trait_blanc", np.c_[_q, _dessus(_q) + 0.01], [(i, i + 1, i + 6, i + 5) for i in range(4)])

# ---------------------------------------------------------------- maisons
LOT = Lot()
pose, verse = LOT.pose, LOT.verse


def suite(m: str, P: list, dehors: tuple, lm: float = 0, zone: str = "X") -> None:
    """partie d'un bâtiment voisin qui dépasse de la maquette"""
    for v, s in ((XA, -1), (XB, 1)):
        q = tranche([tuple(map(float, p)) for p in P], 0, v, s)
        if len(q) > 2:
            pose(m, q, dehors, lm, zone)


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
    if (b["leger"] or min(c) < 3.6) and c[0] * c[1] < 35 and i not in ANNEXES:
        zf = min(zf, max(zc) + 2.9)  # la hauteur relevée sur un abri est souvent celle de l'arbre qui le couvre
    zf = max(zf, max(zc) + 2.3)
    pente = min(c) / 2
    ze = min(zf - 0.36 * pente, max(b["egout_z"] or zf - 0.45 * pente, zf - 0.62 * pente))
    zb = min(*zc, sol) - 0.8
    leger = b["leger"] or min(c) < 3.6 or ze - min(zc) < 2.6
    mur = "bardage" if leger else r.choice(["voisin_blanc", "voisin_blanc", "voisin", "voisin", "voisin_ocre", "pierre_voisin"])
    bois = not leger and r.random() < 0.5
    vu = next((v for (x, y), v in VUES.items() if math.dist((x, y), (sum(p[0] for p in C) / 4, sum(p[1] for p in C) / 4)) < 4), None)
    if vu:
        mur, bois = vu[:2]
    if i in ANNEXES:
        mur, bois = MURS[ANNEXES[i]], False
    MURS[i] = mur
    lim = sol + ETAGE * max(1, math.floor((ze - sol - 1.6) / ETAGE))  # bois au dernier étage et au pignon seulement, entre deux rangs de fenêtres
    bandes = lambda j: [(lim, mur), (99, "bardage")] if bois and ze > sol + 4.4 else [(99, mur)]
    pans = maison(pose, C, zb, ze, zf, bandes, lambda j, m, h: [] if leger else percements(m, h, sol, terre, r.choice(["gd", "gd", ""])), vu[2] if vu else "", "pans", teinte_toit(C), terre)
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
        caisse(pose, "beton_dehors", b_, -0.06, 0.66, -0.66, 0.06, zf + 0.9, zf + 0.97)
    return pans


def nord(v: dict) -> list:
    """bâtiments au bord nord de la route du Camp : volumes d'après le LiDAR et les vues de rue"""
    C, sol, ze, zf = [tuple(p) for p in v["contour"]], v["sol_z"], v["egout_z"], v["faitage_z"]
    n, zb = v["nom"], min(terre(*p) for p in v["contour"]) - 0.8
    M = [Mur(C[j], C[(j + 1) % 4]) for j in range(4)]
    ouv = lambda j, m, h: percements(m, h, sol, terre)
    bandes = {"enduit blanc": [(99, "voisin_blanc")], "pierre": [(99, "pierre_voisin")], "bois": [(sol + 5.6, "voisin_blanc"), (99, "bardage")], "enduit et bois": [(sol + 2.7, "pierre_voisin"), (sol + 5.4, "voisin_blanc"), (99, "bardage")]}[v["matiere"]]
    if n.startswith("Garages sous"):
        ouv = lambda j, m, h: [(2.7, 3.85, 7.45, 8.15, "fenetre", ""), (4.0, 5.15, 7.45, 8.15, "fenetre", ""), (5.6, 8.4, 5.2, 8.2, "garage")] if j == 0 else []
    elif n.startswith("Garages blancs"):
        ouv = lambda j, m, h: [(a, a + 2.1, max(terre(*m(q, 0, 0.3)[:2]) for q in (a, a + 2.1)) + 0.03, 8.7, "garage") for a in (0.7, 3.5, 6.3, 9.1)] if j == 0 else percements(m, h, sol, terre, "")  # le seuil de chaque porte suit la rue
    elif n.startswith("Remise"):
        ouv = lambda j, m, h: [(0.9, 1.7, 6.3, 7.9, "porte")] if j == 1 else []
    pans = maison(pose, C, zb, ze, zf, lambda j: bandes, ouv, v.get("faitage", ""), v["toit"], teinte_toit(C), terre)
    if v["toit"] == "terrasse":
        for j, m in enumerate(M):
            caisse(pose, "voisin_blanc", m, -0.12, m.L + 0.12, -0.2, 0.12, ze - 0.02, ze + 0.16)
            balustrade(pose, m, 0, m.L, 0, ze + 0.16, 0.9)
    for j, a0, a1, z in {"Maison haute": [(0, 0.4, 8.5, 14.6), (0, 0.4, 8.5, 11.9)], "Chalet à b": [(3, 0.3, 8.4, 7.25), (3, 0.3, 8.4, 9.95), (0, 0.3, 7.8, 7.25), (0, 0.3, 7.8, 9.95)]}.get(n[:12] if n.startswith("Maison h") else n[:10], []):
        caisse(pose, "bois_ext", M[j], a0, a1, 0, 1.15, z - 0.16, z)
        balustrade(pose, M[j], a0, a1, 1.1, z)
    return pans


ob("ext-environs-maisons", "Maisons alentour", "terrain")
MILIEU = lambda b: tuple(sum(p[k] for p in b["contour"]) / len(b["contour"]) for k in (0, 1))
CABANES = {i for i, b in enumerate(ENV["batiments"]) if any(math.dist(MILIEU(b), q) < 1.5 for q in RELEVE["cabanes"])}  # sous un arbre, que l'on dessine à leur place
MURS: dict[int, str] = {}
ANNEXES: dict[int, int] = {}  # petit volume collé à une maison : il en prend le mur
_bord = [pas_a_pas(np.array(b["contour"], float), 0.3) for b in ENV["batiments"]]
_petit = [b["leger"] or min(math.dist(*b["contour"][:2]), math.dist(*b["contour"][1:3])) < 3.6 for b in ENV["batiments"]]
for i in range(len(_bord)):
    d, j = min((cKDTree(_bord[j]).query(_bord[i])[0].min(), j) for j in range(len(_bord)) if not _petit[j] and j != i)
    if _petit[i] and d < 0.4:
        ANNEXES[i] = j
PANS = [p for i in sorted(range(len(_bord)), key=lambda i: i in ANNEXES) if i not in CABANES for p in style(i, ENV["batiments"][i])] + [p for v in AB["voisins_nord"] for p in nord(v)]
verse("X")
PANS_VOISINS = []
for i in range(len(AB["voisins"])):
    PANS_VOISINS += voisin(i, suite, False)
verse("X")
ob("ext-environs-arbres", "Arbres et haies alentour", "terrain")
_plans: list = [[], []]
for i, (x, y, h, bas, large, e, g) in enumerate(plants()):
    z, d = terre(x, y), np.array((CENTRE[0] - x, CENTRE[1] - y))
    ux, uy = np.array((-d[1], d[0])) / np.hypot(*d) * LARGEUR * h / 2 * min(1.6, max(0.8, large))  # vers la droite, vu de la maison
    k = IMAGES_ARBRES.index((e, g))
    a, b = (k + np.array((0, 1) if i % 3 else (1, 0))) / len(IMAGES_ARBRES)  # une image sur trois retournée
    v = (bas + 0.02) / HAUTEUR if bas else 0.0
    z0, z1 = z + (v * HAUTEUR - 0.02 - bas) * h, z + (HAUTEUR - 0.02 - bas) * h
    _plans[0] += [(x - ux, y - uy, z0), (x + ux, y + uy, z0), (x + ux, y + uy, z1), (x - ux, y - uy, z1)]
    _plans[1] += [(a, v), (b, v), (b, 1), (a, 1)]
add("X", "arbres", _plans[0], [tuple(range(q, q + 4)) for q in range(0, len(_plans[0]), 4)], _plans[1], False)

# ---------------------------------------------------------------- neige
ob("ext-neige-environs", "Neige alentour", "neige-terrain")
_g3 = AXE[AXE[:, 3] == 0]  # seules les routes sont déneigées ; chemins et sentiers restent sous la neige
_d, _k = cKDTree(_g3[:, :2]).query(PTS)
_eb = _d - _g3[_k, 2]
_ep = 0.40 + 0.22 * np.exp(-(((_eb - 1.2) / 0.9) ** 2))
_grille = np.linspace(YA, YB, 276)
for _i in np.flatnonzero(hors(PTS[:, 0], PTS[:, 1]) < 1e-6):  # au bord de la maquette, la même épaisseur qu'elle : là où elle est déneigée, on verrait sous la couche
    _x, _y = (float(v) for v in PTS[_i])
    _ep[_i] = max(-0.01, epaisseur(_x, float(np.interp(_y, [biais(_x, v) for v in _grille], _grille))))
_ep[shapely.distance(_chaussee, shapely.points(PTS)) < 0.03] = -0.01  # au bord de la chaussée, la couche finit à rien, un doigt sous l'enrobé : aucun jour dessous. À la distance, car un sommet
# du bord peut n'appartenir qu'aux triangles d'à côté
_ep[np.minimum(np.minimum(PTS[:, 0] - XA, XB - PTS[:, 0]), np.minimum(PTS[:, 1] - YA, YB - PTS[:, 1])) > 0.05] = 0.0  # sous la maquette, elle plonge : ce talus ferme le jour entre les deux couches
_n = TRI[~_route]
_c3 = PTS[_n].mean(1)
_creux = (_ep[_n] < 0.0).all(1) & (hors(_c3[:, 0], _c3[:, 1]) > 0)  # triangle dont les trois sommets touchent la chaussée : il resterait nu, on relève son milieu
_d3, _k3 = cKDTree(_g3[:, :2]).query(_c3[_creux])
_h3 = 0.45 * (1 - np.exp(-np.maximum(0.0, _d3 - _g3[_k3, 2]) / 0.16))
_m3 = len(PTS) + np.arange(_creux.sum())
surface("N", "neige", np.r_[_z_sol + _ep, _z_sol[_n[_creux]].mean(1) + _h3], np.concatenate([_n[~_creux], *[np.c_[_n[_creux][:, a], _n[_creux][:, b], _m3] for a, b in ((0, 1), (1, 2), (2, 0))]]), np.r_[PTS, _c3[_creux]])
for g3 in PANS:
    neige_toit(lambda m, P, c, lm: pose(m, P, c, lm, "N"), g3)
for g3 in PANS_VOISINS:
    neige_toit(lambda m, P, c, lm: suite(m, P, c, lm, "N"), g3)
verse("N")
