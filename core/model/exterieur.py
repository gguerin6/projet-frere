"""Extérieur : façades, toiture, appentis, terrasse, escaliers et passage existants, terrain, voisins, neige.

Les surfaces extérieures sont posées sur une grille commune (SURF, par ordre de priorité) ; ce qui n'est couvert par aucune
surface décrite est le terrain relevé (terrain.json). Les murets entre deux surfaces de niveau différent sont générés seuls.
"""
import json

import shapely

from equipements import *
from gros_oeuvre import F, GAR, praticable
from voisinage import RELEVE, Lot, Mur, balustrade, caisse, maison, neige_toit, nervures, perce, percements, teinte_toit, tranche

AB = BAT["abords"]
APP = BAT["appentis"]
_t = json.load(open(RACINE + "/core/data/terrain.json", encoding="utf-8"))
_z = np.array(_t["z"], float)
XA, XB, YA, YB, ZS = -9.0, 22.0, -12.0, 15.5, -2.1  # étendue de la maquette, dessous du socle
TX, TY, tz = GAR["x"][1] + 0.05, GAR["y"][1], GAR["dessus_terrasse"]
TN = AB["terrasse_est"]
ex0, ey0, ex1, ey1 = AB["escalier_est"]["rect"]
px0, py0, px1, py1 = AB["passage_est"]["rect"]
PX = px1 + 0.03  # nu du bâtiment voisin, bord des marches et du passage
COIN = max(y for x, y in AB["voisins"][0]["contour"] if abs(x - PX) < 0.05)  # angle nord-ouest du bâtiment voisin
nx0, ny0, nx1, ny1 = AB["escalier_nord_est"]["rect"]
hx0, hy0, hx1, hy1 = AB["plateforme_nord"]["rect"]
ax0, ay0, ax1, ay1 = APP["rect"]
rt, DB, y0r, y1r = BAT["enveloppe_info"]["faitage_exterieur_z"]["valeur"], BAT["enveloppe_info"]["debord_toit"]["valeur"], -0.80, DP + 0.75  # toiture : faîtage extérieur, débords
mat("enrobe_cour", "projet_enrobe", 1.5, col="#fefdf6", rough=0.95, ns=0.7, gain=1.2)  # enrobé clair et usé : sur la photographie aérienne, la cour est un cinquième plus claire que la chaussée, à peine plus beige
mat("enrobe_reprise", "projet_enrobe", 1.5, col="#b4b4b8", rough=0.95, ns=0.5)  # bande sombre au milieu de la chaussée
mat("toit_maison", col="#505358", rough=0.6, metal=0.1)  # tôle ardoise de notre toit, de ses auvents et de l'abri de la pompe à chaleur : 0,65 à 0,75 fois la chaussée sur la photographie aérienne, pente corrigée
mat("beton_dehors", "concrete_wall_008", 2.4, tint=True, col="#95928d", rough=0.9)  # murets et linteaux : béton vieilli, 2,3 fois la chaussée (supposé, trop petits pour être mesurés) ; « betonmur », plus clair, reste dedans
mat("trait_blanc", nor="projet_enrobe", scale=1.5, col="#b9b7b0", rough=0.85, ns=0.5)  # peinture routière usée
mat("gravier", "projet_gravier", 1.5, col="#dcd6c9", rough=1.0, ns=1.0)  # sur la photographie, aussi clair que la chaussée
mat("accotement", "projet_gravier", 1.5, col="#c9c4ad", rough=1.0, ns=1.0)  # bord de route : gravillon terreux et herbe sèche


# ---------------------------------------------------------------- terrain relevé et surfaces
def z_relief(x: float, y: float) -> float:
    if -1.0 < x < 0.6 and -0.2 < y < 7.4:
        x = -1.0  # au pied du mur ouest, le relevé est lissé avec la maison : on prend la valeur à 1 m
    elif 9.2 < x < 11.0 and 6.9 < y < 11.6:
        x += (11.0 - x) * min(1.0, (11.6 - y) / 1.4)  # de même au pied du mur de la plateforme : sans cela, un talus à 60 degrés monte contre lui en dents de scie
    a, b = np.clip((x - _t["x0"]) / _t["pas"], 0, _z.shape[1] - 1.001), np.clip((y - _t["y0"]) / _t["pas"], 0, _z.shape[0] - 1.001)
    i, j = int(a), int(b)
    u, v = a - i, b - j
    return float((_z[j, i] * (1 - u) + _z[j, i + 1] * u) * (1 - v) + (_z[j + 1, i] * (1 - u) + _z[j + 1, i + 1] * u) * v)


def plan_y(y0: float, za: float, y1: float, zb: float):
    return lambda x, y: za + (zb - za) * min(1, max(0, (y - y0) / (y1 - y0)))


def plan_x(x0: float, za: float, x1: float, zb: float):
    return lambda x, y: za + (zb - za) * min(1, max(0, (x - x0) / (x1 - x0)))


_c, _b = AB["cour"], AB["bande_plantee"]
_e0, _h, _g = AB["escalier_est"]["premier_nez_z"], AB["escalier_est"]["hauteur"], AB["escalier_est"]["giron"]


def z_cour(x: float, y: float) -> float:
    """de la façade à la route sans ressaut : la pente rejoint la chaussée relevée, et la cour voisine à l'est"""
    z = _c["z"][0] + (z_relief(x, _c["y"][0]) - _c["z"][0]) * min(1, max(0, (y - _c["y"][1]) / (_c["y"][0] - _c["y"][1])))
    u = min(1, max(0, (x - 15.4) / (_c["x"][1] - 15.4)))
    return z + (z_relief(x, y) - z) * u * u * (3 - 2 * u)


z_marches = lambda x, y: _e0 + _h * min(AB["escalier_est"]["marches"], max(0, (y - ey0) / _g))
_pz = AB["passage_est"]["z"]


def z_passage(x: float, y: float) -> float:
    z = AB["passage_est"]["palier_z"]
    for a, b in AB["passage_est"]["marches_hautes"]:
        z = b if y >= a - 1e-6 else z
    return z


# (id, rectangle, altitude, matière ou None si rien à dessiner)
SURF = [
    ("maison", (0, 0, W, DP), None, None),
    ("appentis", (ax0, ay0, ax1, ay1), None, None),
    ("terrasse", (W, 0, TX, TY), lambda x, y: tz, "granit"),
    ("terrasse-nord", (W, TY, TX, TN["rect"][3]), plan_y(TN["replat_jusqu_a_y"], tz, TN["rect"][3], TN["z_nord"]), "granit"),
    ("escalier-est", (TX, ey0, PX, py0), z_marches, None),
    ("passage", (px0, py0, PX, py1), z_passage, None),
    ("marche-basse", (TX, *AB["escalier_est"]["marche_basse"][1:4]), lambda x, y: AB["escalier_est"]["marche_basse"][4], None),
    ("bande", (_b["rect"][0], _b["rect"][1], _b["rect"][2], ay0), plan_x(_b["rect"][0], _b["z"][0], _b["rect"][2], _b["z"][1]), "terre"),
    ("cour", (ax1, _c["y"][0], _c["x"][1], _c["y"][1]), z_cour, "enrobe_cour"),
    ("plateforme", (hx0, hy0, hx1, hy1), lambda x, y: AB["plateforme_nord"]["z"], "trottoir"),
    ("creux-nord", tuple(AB["cour_nord_ouest"]["rect"]), lambda x, y: AB["cour_nord_ouest"]["z"], "terre"),
    ("montee", (px0, ny0, PX, ny1), plan_y(ny0, AB["escalier_nord_est"]["z"][0], ny1, AB["escalier_nord_est"]["z"][1]), None),
]
ZF = {s[0]: s[2] for s in SURF}
SANS_MURET = [{"terrasse", "cour"}, {"terrasse", "escalier-est"}, {"terrasse", "terrasse-nord"}]


def nature(x: float, y: float) -> str:
    for id, r, _f, _m in SURF:
        if r[0] < x < r[2] and r[1] < y < r[3]:
            return id
    if y < _c["y"][0]:  # la chaussée s'écarte vers le sud à l'ouest (photographie aérienne) ; au-delà, gravier
        return "route-launes" if y > AB["route_des_launes"]["y"][0] or x < 7.5 else "talus"
    if x < _b["rect"][0] and y < -4.4:  # enrobé jusqu'à la porte du garage de l'ouest
        return "route-launes"
    if x < ax1 and y < _b["rect"][1]:
        return "accotement-sud"
    if AB["route_du_camp"]["y_bord"] < y < (YB if -4.0 < x < 19.4 else 15.2):  # chaussée, et aire devant les garages d'en face
        return "route-camp"
    if y > AB["route_du_camp"]["y_bord"] - 0.3 and not (x > 19.4 and y > 15.2):  # à l'est, la dernière maille s'étire jusqu'au bord de la maquette : elle reste en herbe
        return "accotement"
    if x > _c["x"][1] and y < -0.4:
        return "cour-voisine"
    return "relief"


def biais(x: float, y: float) -> float:
    """la route du Camp est oblique : elle s'écarte vers le nord à l'ouest de la maison et se rapproche à l'est ; la grille la suit"""
    yb = AB["route_du_camp"]["y_bord"]
    if YA < y < YA + 1.0:  # bord sud de la route des Launes
        return y - 0.5 * min(0.95, max(0.0, (13.5 - x) / 6.3)) * (1 - abs(y - YA - 0.5) / 0.5)
    if x > 16.7 and y < YB:
        return y - 0.57 * min(5.0, x - 16.7) * min(1.0, max(0.0, (y - 7.9) / (yb - 7.9)))
    return min(YB, y + max(0.0, (4.6 - x) * 0.17) * min(1.0, max(0.0, y - yb + 1.0))) if y < YB else y


def altitude(k: str, x: float, y: float) -> float:
    return ZF[k](x, y) if ZF.get(k) else z_relief(x, biais(x, y))


def lignes(a: float, b: float, pas: float, fixes: list, mini: float = 0.07) -> list:
    L = sorted({round(v, 4) for v in fixes if a - 1e-6 <= v <= b + 1e-6} | {a, b})
    out = [L[0]]
    for v in L[1:]:
        if v - out[-1] < mini:
            continue
        n = max(1, round((v - out[-1]) / pas))
        u = out[-1]
        out += [u + (v - u) * i / n for i in range(1, n + 1)]
    return out


def nappe(zone: str, m: str, cellules: list, zf, grp: str, lm: float, lisse: bool = True, decale: dict | None = None, peints: list = ()) -> None:
    """surface en relief : cellules (x0,y0,x1,y1), altitude zf(x,y) ; decale = {(x, y): (dx, dy)} pour des sommets du bord. Une seule carte de lumière, projetée à plat.
    peints : (matière, contour) dessinés dans la surface même, le premier l'emporte ; posés dessus, ils la cacheraient à la lumière et seraient bordés de noir"""
    ix, P, T_ = {}, [], []
    formes = [(q, shapely.Polygon(C)) for q, C in peints]
    morceaux: dict[int, list] = {}

    def v(x: float, y: float) -> int:
        k = (round(x, 4), round(y, 4))
        if k not in ix:
            ix[k] = len(P)
            dx, dy = (decale or {}).get(k, (0.0, 0.0))
            P.append((x + dx, (biais(x, y) if zone in "XN" else y) + dy, zf(x, y)))
        return ix[k]

    for x0, y0, x1, y1 in cellules:
        a, b, c, d = v(x0, y0), v(x1, y0), v(x1, y1), v(x0, y1)
        case = shapely.Polygon([P[k][:2] for k in (a, b, c, d)]) if formes else None
        if any(q.intersects(case) for _, q in formes):
            for k, (_, q) in enumerate(formes):
                morceaux.setdefault(k, []).append((shapely.intersection(case, q), (a, b, c, d)))
                case = shapely.difference(case, q)
            morceaux.setdefault(-1, []).append((case, (a, b, c, d)))
            continue
        T_ += [(a, b, c), (a, c, d)] if abs(P[a][2] - P[c][2]) <= abs(P[b][2] - P[d][2]) else [(a, b, d), (b, c, d)]
    if not P:
        return

    def pose_plat(m: str, P: list, T: list) -> None:
        x0, y0 = min(p[0] for p in P), min(p[1] for p in P)
        s = MAT[m]["scale"]
        patches.append(dict(zone=zone, mat=m, P=P, T=T, uv=[(p[0] / s, p[1] / s) for p in P], l=[(p[0] - x0, p[1] - y0) for p in P],
                            w=max(p[0] for p in P) - x0, h=max(p[1] for p in P) - y0, lm=lm, grp=grp, lisse=lisse))

    for k, L in sorted(morceaux.items()):
        Q, U = ([list(P), T_], {("p", round(p[0], 4), round(p[1], 4)): i for i, p in enumerate(P)}) if k < 0 else ([[], []], {})
        for forme, quatre in L:
            (xa, ya, za), (xb, yb, zb), (xc, yc, zc), (xd, yd, zd) = (P[i] for i in quatre)

            def haut(x: float, y: float) -> float:  # altitude dans la case : droite le long de ses bords, donc la même que dans la case voisine
                u = (x - xa) / (xb - xa)
                w = (y - ya - (yb - ya) * u) / ((yd - ya) * (1 - u) + (yc - yb) * u)
                return (za * (1 - u) + zb * u) * (1 - w) + (zd * (1 - u) + zc * u) * w

            for t in shapely.get_parts(shapely.constrained_delaunay_triangles(forme)) if forme.area > 1e-6 else ():
                q = list(shapely.normalize(t).exterior.coords)[:3]
                q = q if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) > 0 else q[::-1]
                f = []
                for x, y in q:
                    c = ("p", round(x, 4), round(y, 4))
                    if c not in U:
                        U[c] = len(Q[0])
                        Q[0].append((x, y, haut(x, y)))
                    f.append(U[c])
                Q[1].append(tuple(f))
        if k < 0:
            P, T_ = Q
        elif Q[1]:
            pose_plat(formes[k][0], *Q)
    pose_plat(m, P, T_)


def muret(zone: str, m: str, pts: list, axe: str, sens: int, grp: str, lm: float = 0.6, bouts: dict | None = None) -> None:
    """paroi verticale entre deux profils : pts = [(abscisse, z bas, z haut)], sur la droite d'axe x (y=cote) ou y (x=cote) ; bouts : elle suit la grille du terrain, de
    biais, et s'arrête en pointe là où les deux surfaces se croisent ({abscisse du bout : (abscisse, altitude) du croisement})"""
    (cote, L) = pts
    a0, zb = L[0][0], min(p[1] for p in L)
    f = (lambda a, z: (a, cote, z)) if axe == "x" else (lambda a, z: (cote, a, z))
    n, s = len(L), MAT[m]["scale"]
    P = [f(a, z) for a, z, _ in L] + [f(a, z) for a, _, z in L]
    if bouts is not None:
        P = [f(*bouts.get(round(a, 4), (a, p[2]))) for (a, _, _), p in zip([*L, *L], P)]
        P = [(x, biais(x, y), z) for x, y, z in P]
    q = [(a - a0, z - zb) for a, z, _ in L] + [(a - a0, z - zb) for a, _, z in L]
    T_ = []
    # axe x : le sens direct regarde -y ; axe y : il regarde +x
    direct = (sens < 0) if axe == "x" else (sens > 0)
    for i in range(n - 1):
        for t_ in ((i, i + 1, n + i + 1), (i, n + i + 1, n + i)):
            T_.append(t_ if direct else (t_[0], t_[2], t_[1]))
    patches.append(dict(zone=zone, mat=m, P=P, T=T_, uv=[(a / s, b / s) for a, b in q], l=q, w=max(p[0] for p in q), h=max(p[1] for p in q), lm=lm, grp=grp))


_fx = [v for s in SURF for v in (s[1][0], s[1][2])] + [-4.0, 4.0, 7.5, 19.4]
_fy = [v for s in SURF for v in (s[1][1], s[1][3])] + [AB["route_des_launes"]["y"][0], -4.4, AB["route_du_camp"]["y_bord"] - 0.3, AB["route_du_camp"]["y_bord"], 15.2]
GX, GY = lignes(XA, XB, 0.5, _fx), lignes(YA, YB, 0.5, _fy)
NAT = [[nature((a + b) / 2, (c + d) / 2) for a, b in zip(GX, GX[1:])] for c, d in zip(GY, GY[1:])]
MAT_RELIEF = dict(relief="herbe", talus="enrobe_cour", accotement="accotement", **{"accotement-sud": "accotement", "route-launes": "asphalte", "route-camp": "asphalte", "cour-voisine": "asphalte"})


def marques() -> list:
    """traits de rive et bande sombre de la route des Launes, relevés sur la photographie aérienne ; hors de la maquette, environs.py prend la suite"""
    out, R_ = [], RELEVE["route"]
    for x, y, p in R_["rive_nord"] + R_["rive_sud"]:
        if YA < y < YB and XA < x < XB:
            u, v = V((1, p, 0)).normalized() * 1.5, V((-p, 1, 0)).normalized() * 0.075
            out.append(("trait_blanc", [(x + a * u.x + b * v.x, y + a * u.y + b * v.y) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]))
    B = R_["bande_sombre"]
    c = lambda x: float(np.interp(x, *zip(*B)))
    return [*out, *[("enrobe_reprise", [(a, c(a) - 0.5), *[(x, c(x) - 0.5) for x, _ in B if a < x < b], (b, c(b) - 0.5), (b, c(b) + 0.5), *[(x, c(x) + 0.5) for x, _ in B[::-1] if a < x < b], (a, c(a) + 0.5)]) for a, b in ((XA, -1.25), (-1.25, 6.5), (6.5, 14.25), (14.25, XB))]]  # par tronçons : la carte de lumière range des rectangles


def terrain() -> None:
    noms = dict(relief=("ext-terrain", "Terrain naturel"), talus=("ext-terrain", "Terrain naturel"), accotement=("ext-terrain", "Terrain naturel"), **{"accotement-sud": ("ext-terrain", "Terrain naturel"),
        "route-launes": ("ext-route-des-launes", "Route des Launes"), "route-camp": ("ext-route-du-camp", "Route du Camp"), "cour-voisine": ("ext-terrain", "Terrain naturel"),
        "cour": ("ext-cour", "Cour en enrobé"), "bande": ("ext-bande-plantee", "Bande plantée devant l’appentis"), "terrasse": ("ext-terrasse", "Terrasse est"),
        "terrasse-nord": ("ext-terrasse", "Terrasse est"), "plateforme": ("ext-plateforme-nord", "Plateforme de l’entrée nord"), "creux-nord": ("ext-terrain-nord", "Creux derrière la maison")})
    par: dict[str, list] = {}
    for j, (c, d) in enumerate(zip(GY, GY[1:])):
        for i, (a, b) in enumerate(zip(GX, GX[1:])):
            par.setdefault(NAT[j][i], []).append((a, c, b, d))
    dessin = {s[0]: s[3] for s in SURF}
    for k, L in par.items():
        m = MAT_RELIEF.get(k) or dessin.get(k)
        if not m:
            continue
        ob(*noms[k], "terrain" if k in MAT_RELIEF or k in ("bande", "creux-nord") else "exterieur")
        nappe("X", m, L, lambda x, y, k=k: altitude(k, x, y), peints=marques() if k == "route-launes" else (), grp="ter" if k.startswith("terrasse") or k == "plateforme" else "terrain", lm=1.0 if k.startswith(("terrasse", "cour", "plate")) else 0.45)
    ob("ext-murets", "Murets et soutènements", "exterieur")
    # murets : arêtes communes à deux surfaces de niveaux différents
    def arete(axe: str, cote: float, a0: float, a1: float, k0: str, k1: str, runs: dict) -> None:
        if k0 == k1 or {"maison", "appentis", "marche-basse"} & {k0, k1} or {k0, k1} in SANS_MURET:
            return
        if axe == "y" and abs(cote - PX) < 1e-6:  # le mur du voisin ferme ce côté jusqu'à son angle
            a0 = max(a0, COIN)
            if a1 - a0 < 1e-3:
                return
        e = 1e-3
        p = (lambda a, s: (a, cote + s)) if axe == "x" else (lambda a, s: (cote + s, a))
        Z0 = [altitude(k0, *p(a, -e)) for a in (a0, a1)]
        Z1 = [altitude(k1, *p(a, e)) for a in (a0, a1)]
        for sens, H_, B_ in ((1, Z0, Z1), (-1, Z1, Z0)):
            if max(h - b for h, b in zip(H_, B_)) > 0.015:
                d0, d1 = H_[0] - B_[0], H_[1] - B_[1]
                if d0 * d1 < 0:
                    u = d0 / (d0 - d1)
                    croise.setdefault((axe, cote, sens), {})[round(a0 if d0 < 0 else a1, 4)] = (a0 + (a1 - a0) * u, B_[0] + (B_[1] - B_[0]) * u)
                runs.setdefault((axe, cote, sens), []).append((a0, a1, B_, [max(h, b) for h, b in zip(H_, B_)]))
                if not {k0, k1} <= {"relief", "talus", "accotement", "accotement-sud", "creux-nord", "bande"}:
                    batis.add((axe, cote, sens))
    runs: dict = {}
    batis: set = set()  # bords construits ; les autres, quand ils sont bas, sont de simples talus de terre
    croise: dict = {}
    for j in range(1, len(GY) - 1):
        for i in range(len(GX) - 1):
            arete("x", GY[j], GX[i], GX[i + 1], NAT[j - 1][i], NAT[j][i], runs)
    for i in range(1, len(GX) - 1):
        for j in range(len(GY) - 1):
            arete("y", GX[i], GY[j], GY[j + 1], NAT[j][i - 1], NAT[j][i], runs)
    for (axe, cote, sens), L in runs.items():
        cur_, h_ = [], 0.0
        for a0, a1, B_, H_ in [*L, (1e9, 1e9, (0, 0), (0, 0))]:
            if cur_ and abs(cur_[-1][0] - a0) > 1e-6:
                h_ = max(p[2] - p[1] for p in cur_)
                muret("X", "beton_dehors" if h_ > 0.30 else "trottoir" if (axe, cote, sens) in batis else "terre", (cote, cur_), axe, sens, "ter" if h_ > 0.30 else "terrain", bouts=croise.get((axe, cote, sens), {}))
                cur_ = []
            if a0 < 1e8:
                if not cur_:
                    cur_.append((a0, B_[0], H_[0]))
                elif abs(cur_[-1][1] - B_[0]) + abs(cur_[-1][2] - H_[0]) > 0.02:
                    cur_.append((a0 + 1e-4, B_[0], H_[0]))
                cur_.append((a1, B_[1], H_[1]))
    # socle de la maquette
    ob("ext-socle", "Socle de la maquette", "terrain")
    for axe, cote, sens, G_, j_ in (("x", YA, -1, GX, 0), ("x", YB, 1, GX, -1), ("y", XA, -1, GY, 0), ("y", XB, 1, GY, -1)):
        L = []
        for i, bouts in enumerate(zip(G_, G_[1:])):  # une tranche par maille : elle suit exactement le bord du terrain
            k = NAT[j_][i] if axe == "x" else NAT[i][j_]
            if axe == "y" and biais(cote, bouts[1]) - biais(cote, bouts[0]) < 0.001:
                continue
            for a, e in zip(bouts, (1e-4 if i else 0.0, 0.0)):
                L.append(((a if axe == "x" else biais(cote, a)) + e, ZS, altitude(k, *((a, cote) if axe == "x" else (cote, a)))))
        muret("X", "trottoir", (cote, L), axe, sens, "terrain", 0.25)


terrain()

# ---------------------------------------------------------------- escaliers, passage, terrasse
E_ = AB["escalier_est"]
ob("ext-escalier-est", "Escalier béton existant, de la cour à la terrasse", "exterieur")
for i in range(E_["marches"]):
    y, z = ey0 + i * _g, _e0 + i * _h
    box("X", "trottoir", (TX, y, z - _h - 0.02), (PX, y + _g + 0.001, z), skip="BWEN", grp="ter", lm=0.9)
    box("X", "caoutchouc", (TX + 0.05, y + 0.015, z), (px1 - 0.03, y + 0.05, z + 0.003), skip="BNSEW", grp="ter", lm=0.4)
_, b, c, d, z = E_["marche_basse"]
a = TX
box("X", "trottoir", (a, b, -0.6), (c, d, z), skip="B", grp="ter", lm=0.8)
ob("ext-passage-est", "Passage carrelé existant", "exterieur")
P_ = [(py0 - 0.002, AB["passage_est"]["palier_z"])] + [tuple(q) for q in AB["passage_est"]["marches_hautes"]]
for i, (y, z) in enumerate(P_):
    y2 = P_[i + 1][0] if i + 1 < len(P_) else py1
    box("X", "granit", (px0, y, z - 0.20), (PX, y2, z), skip="BWEN", grp="ter", lm=1)
ob("ext-montee-nord-est", "Remontée existante vers la route du Camp", "exterieur")
n_, (za, zb) = AB["escalier_nord_est"]["marches"], AB["escalier_nord_est"]["z"]
gi = (ny1 - ny0) / n_
for i in range(n_):
    y, z = ny0 + i * gi, za + (zb - za) * (i + 1) / n_
    box("X", "trottoir", (px0, y, z - (zb - za) / n_ - 0.02), (PX, y + gi + 0.001, z), skip="BWEN", grp="ter", lm=0.8)
    for x, s in ((px0, -1), (PX, 1)):  # joue de la marche, au-dessus du limon en pente
        poly("X", "trottoir", (x + s * 0.002, 0, 0), (0, s, 0), (0, 0, 1), [(s * y, z - (zb - za) / n_), (s * (y + gi), z), (s * y, z)], grp="ter", lm=0.8)


@gen
def main_courante(pts, h=0.95, m="fonte"):
    """main courante sur poteaux, le long d'une rampe"""
    sweep("X", m, [(x, y, z + h) for x, y, z in pts], 0.021, 8)
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, pts[1:]):
        k = max(1, round(math.dist((x0, y0), (x1, y1)) / 1.1))
        for i in range(k + 1):
            u = i / k
            x, y, z = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u
            sweep("X", m, [(x, y, z - 0.02), (x, y, z + h)], 0.014, 6)


ob("ext-main-courante", "Mains courantes des escaliers extérieurs", "garde-corps")
main_courante([(px1 - 0.07, ey0 + 0.1, _e0), (px1 - 0.07, py0 + 0.1, AB["passage_est"]["palier_z"])])
main_courante([(px1 - 0.09, ny0 + 0.05, za + 0.1), (px1 - 0.09, ny1, zb)])


@gen
def grille(p, q, zf, h=0.98):
    """garde-corps métallique à barreaux fins, comme l'existant"""
    L = math.dist(p, q)
    n = int(L / 0.12)
    pt = lambda i: (p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n)
    for k in (h, 0.12):
        sweep("X", "fonte", [(*pt(i), zf(*pt(i)) + k) for i in (0, n // 2, n)], 0.017, 6)
    for i in range(n + 1):
        x, y = pt(i)
        sweep("X", "fonte", [(x, y, zf(x, y)), (x, y, zf(x, y) + h)], 0.02 if i in (0, n) or i % 12 == 0 else 0.006, 5 if i % 12 == 0 else 4, close=False)


zt = lambda x, y: ZF["terrasse-nord"](x, y) if y > TY else tz
og = AB["ouverture_garde_corps"]
ob("ext-terrasse-garde-corps", "Garde-corps de la terrasse", "garde-corps")
grille((W + 0.06, 0.06), (TX - 0.04, 0.06), zt)
grille((og["x"], 0.06), (og["x"], og["y"][0]), zt)
grille((og["x"], og["y"][1]), (og["x"], py1), zt)
solids.extend([[W, -0.1, TX, 0.12, tz - 0.4, tz + 1], [TX - 0.10, 0, TX + 0.02, og["y"][0], tz - 0.6, tz + 1], [TX - 0.10, og["y"][1], TX + 0.02, py1, tz - 0.6, tz + 1],
               [TX - 0.02, py1, TX + 0.10, ny1, tz - 0.6, 6.2], [W, TN["rect"][3], TX, TN["rect"][3] + 0.2, tz, 6]])
solids.extend([[px1, -0.3, px1 + 0.3, py1, -0.5, 5.5], [px1, py1, px1 + 0.2, ny1, 2.5, 6.2], [ex0, ey0, TX, py0, -0.3, tz - 0.4]])


@gen
def lisse(p, q, z, h=1.02, m="bois_ext"):
    """garde-corps en bois à lisses horizontales"""
    L = math.dist(p, q)
    k = max(1, round(L / 1.3))
    for i in range(k + 1):
        x, y = p[0] + (q[0] - p[0]) * i / k, p[1] + (q[1] - p[1]) * i / k
        box("X", m, (x - 0.045, y - 0.045, z - 0.10), (x + 0.045, y + 0.045, z + h), skip="B", grp="ter")
    for a_, e in ((h - 0.02, 0.045), (h - 0.32, 0.06), (h - 0.62, 0.06), (h - 0.90, 0.06)):
        box("X", m, (min(p[0], q[0]) - 0.02, min(p[1], q[1]) - 0.02, z + a_ - e), (max(p[0], q[0]) + 0.02, max(p[1], q[1]) + 0.02, z + a_ + e * 0.3), grp="ter", lm=0.5)


ob("ext-plateforme-garde-corps", "Garde-corps de la plateforme nord", "garde-corps")
zp = AB["plateforme_nord"]["z"]
lisse((hx0 + 0.06, DP + 0.06), (hx0 + 0.06, hy1 - 0.25), zp)
lisse((hx1 - 0.06, DP + 0.06), (hx1 - 0.06, hy1 - 0.25), zp)
solids.extend([[hx0 - 0.1, DP, hx0 + 0.12, hy1 - 0.2, zp - 0.5, zp + 1], [hx1 - 0.12, DP, hx1 + 0.1, hy1 - 0.2, zp - 0.5, zp + 1]])

# surfaces praticables : de la route des Launes à la route du Camp, sans interruption
_r, _v = AB["route_des_launes"], AB["voisins"][1]["contour"]
_x = _v[1][0] + 0.22  # la maison de l'ouest borde la route : on reste à 22 cm de sa façade, sans quoi on y passerait la tête
praticable("ext-route-des-launes", _x, _r["y"][0], XB - 0.3, _r["y"][1], _r["z"])
praticable("ext-route-des-launes", XA + 0.3, _r["y"][0], _x, _v[1][1] - 0.22, _r["z"])
praticable("ext-cour", ax1, _c["y"][0], _c["x"][1], _c["y"][1], _c["z"][1], _c["z"][0], "y+")
praticable("ext-escalier-est", a, b, c, d, E_["marche_basse"][4])
praticable("ext-escalier-est", TX, ey0 - 0.25, px1, py0, E_["marche_basse"][4], AB["passage_est"]["palier_z"], "y+")
_mh = AB["passage_est"]["marches_hautes"]
praticable("ext-passage-est", px0, py0, px1, _mh[0][0] - 0.3, AB["passage_est"]["palier_z"])
praticable("ext-passage-est", px0, _mh[0][0] - 0.3, px1, _mh[-1][0], AB["passage_est"]["palier_z"], _pz, "y+")
praticable("ext-passage-est", px0 - 0.1, _mh[-1][0], px1, py1, _pz)
praticable("ext-terrasse", W - t - 0.02, 0.0, TX, TN["replat_jusqu_a_y"], tz)
praticable("ext-terrasse", W, TN["replat_jusqu_a_y"], TX, TN["rect"][3], tz, TN["z_nord"], "y+")
praticable("ext-montee-nord-est", px0, ny0, px1, ny1, za, zb, "y+")
_rc = AB["route_du_camp"]
praticable("ext-montee-nord-est", px0, ny1, px1, _rc["y_bord"] + 0.4, zb, z_relief(16.0, _rc["y_bord"] + 0.4), "y+")
praticable("ext-route-du-camp", _rc["x"][0], _rc["y_bord"] - 0.25, 21.0, 15.2, _rc["z"][0], _rc["z"][1] - 0.4 * (_rc["z"][0] - _rc["z"][1]) / 1.0 * 5 / 12 * 2.4, "x+")
praticable("ext-plateforme-nord", hx0, hy0 - t, hx1, hy1, zp)

# ---------------------------------------------------------------- mobilier extérieur et seuils d'hiver
ob("ext-table-terrasse", "Table et bancs de la terrasse", "mobilier")
qx, qy = 13.55, 2.10


def planches(m: str, o: tuple, sens: str, L: float, larg: float, n: int, ep: float, jeu: float = 0.008, r: float = 0.004) -> None:
    """n planches jointives à claire-voie, arêtes adoucies : o = angle bas, L = longueur selon sens (x ou y), larg = largeur totale dans l'autre sens"""
    w = (larg - jeu * (n - 1)) / n
    for i in range(n):
        q = i * (w + jeu)
        if sens == "y":
            rbox("X", m, (o[0] + q, o[1], o[2]), (o[0] + q + w, o[1] + L, o[2] + ep), r, 1)
        else:
            rbox("X", m, (o[0], o[1] + q, o[2]), (o[0] + L, o[1] + q + w, o[2] + ep), r, 1)


planches("bois_ext", (qx - 0.45, qy - 1.15, tz + 0.708), "y", 2.30, 0.90, 5, 0.042)
for y in (qy - 0.90, qy + 0.81):
    rbox("X", "bois_ext", (qx - 0.41, y, tz + 0.630), (qx + 0.41, y + 0.09, tz + 0.708), 0.004, 1)
    rbox("X", "bois_ext", (qx - 0.36, y + 0.005, tz + 0.10), (qx + 0.36, y + 0.085, tz + 0.18), 0.004, 1)
    for s in (-1, 1):
        rbox("X", "bois_ext", (qx + s * 0.29 - 0.045, y, tz), (qx + s * 0.29 + 0.045, y + 0.09, tz + 0.630), 0.004, 1)
        for d in (-0.022, 0.022):
            cylindre("X", "inox", (qx + s * 0.29 + d, y - 0.001, tz + 0.669 + d), (qx + s * 0.29 + d, y - 0.006, tz + 0.669 + d), 0.007, 8)
rbox("X", "bois_ext", (qx - 0.035, qy - 0.82, tz + 0.115), (qx + 0.035, qy + 0.82, tz + 0.165), 0.004, 1)
for s in (-1, 1):
    planches("bois_ext", (qx + s * 0.75 - 0.16, qy - 1.1, tz + 0.418), "y", 2.20, 0.32, 2, 0.042)
    for y in (qy - 0.90, qy + 0.81):
        rbox("X", "bois_ext", (qx + s * 0.75 - 0.14, y, tz + 0.350), (qx + s * 0.75 + 0.14, y + 0.09, tz + 0.418), 0.004, 1)
        for u in (-0.085, 0.085):
            rbox("X", "bois_ext", (qx + s * 0.75 + u - 0.035, y + 0.005, tz), (qx + s * 0.75 + u + 0.035, y + 0.085, tz + 0.350), 0.004, 1)
    rbox("X", "bois_ext", (qx + s * 0.75 - 0.025, qy - 0.82, tz + 0.150), (qx + s * 0.75 + 0.025, qy + 0.82, tz + 0.210), 0.004, 1)
solids.append([qx - 0.95, qy - 1.15, qx + 0.95, qy + 1.15, tz, tz + 0.8])
ob("ext-banc-terrasse", "Bancs de lecture au nord de la terrasse", "mobilier")
for x, y in ((13.3, 8.2), (11.2, 8.2)):
    z = zt(x, y)
    planches("bois_ext", (x - 0.85, y - 0.28, z + 0.40), "x", 1.70, 0.50, 4, 0.035)
    for k in range(3):
        rbox("X", "bois_ext", (x - 0.85, y + 0.250, z + 0.52 + k * 0.14), (x + 0.85, y + 0.280, z + 0.645 + k * 0.14), 0.004, 1)
    for u in (-0.72, 0.66):  # piètements en fonte
        rbox("X", "fonte", (x + u, y - 0.24, z + 0.365), (x + u + 0.05, y + 0.25, z + 0.40), 0.004, 1)
        rbox("X", "fonte", (x + u, y + 0.281, z + 0.30), (x + u + 0.05, y + 0.300, z + 0.93), 0.004, 1)
        for p, q in (((x + u + 0.025, y - 0.20, z + 0.37), (x + u + 0.025, y - 0.255, z - 0.05)), ((x + u + 0.025, y + 0.24, z + 0.37), (x + u + 0.025, y + 0.30, z - 0.05))):
            sweep("X", "fonte", [p, q], 0.017, 8)
    solids.append([x - 0.85, y - 0.3, x + 0.85, y + 0.3, z, z + 0.9])


@gen
def coffre_hiver(z, L):
    """coffre à sel en planches, dos à y=0, et deux pelles debout à côté"""
    n, h = 5, 0.655
    for x in (0.0, L - 0.06):
        for y in (-0.45, -0.06):
            rbox("X", "bois_ext", (x, y, z), (x + 0.06, y + 0.06, z + h), 0.004, 1)
    for k in range(n):
        a, b = z + 0.05 + k * 0.121, z + 0.05 + k * 0.121 + 0.115
        rbox("X", "bois_ext", (0.012, -0.468, a), (L - 0.012, -0.448, b), 0.003, 1)
        for x in (-0.004, L - 0.016):
            rbox("X", "bois_ext", (x, -0.448, a), (x + 0.020, -0.012, b), 0.003, 1)
        for x in (0.030, L - 0.030):
            for q in (0.030, 0.085):
                cylindre("X", "inox", (x, -0.468, a + q), (x, -0.4705, a + q), 0.0045, 6)
    rbox("X", "joint", (0.02, -0.44, z + 0.04), (L - 0.02, -0.02, z + 0.62), 0.004, 1)
    q = z + h + 0.002  # couvercle fermé, à plat sur la caisse
    planches("bois_ext", (-0.03, -0.505, q), "x", L + 0.06, 0.505, 4, 0.024, 0.004)
    for x in (0.14, L - 0.18):
        rbox("X", "noir", (x, -0.30, q + 0.024), (x + 0.040, -0.004, q + 0.028), 0.001, 1)
    tuyau("X", "noir", [(L / 2 - 0.07, -0.47, z + 0.49), (L / 2 - 0.07, -0.50, z + 0.49), (L / 2 + 0.07, -0.50, z + 0.49), (L / 2 + 0.07, -0.47, z + 0.49)], 0.007, 8, 0.02)
    for x, m, q in ((L + 0.24, "rouge", 0.0), (L + 0.31, "joint", 0.105)):
        pelle_neige("X", m, x, -0.02 - q, z + 0.006, 0.40, 0.35, 1.30)
    solids.append([0, -0.47, L + 0.52, 0, z, z + 1])


ob("ext-coffre-hiver-1", "Coffre à sel et pelles, entrée du logement 1", "equipement")
with place(1, W + 0.02, 5.45):
    coffre_hiver(tz, 0.95)
ob("ext-coffre-hiver-2", "Coffre à sel et pelles, entrée du logement 2", "equipement")
with place(1, hx0 + 0.13, DP + 0.12):
    coffre_hiver(zp, 0.80)
ob("ext-grille-n1", "Grille gratte-neige, entrée du logement 1", "equipement")
box("X", "fonte", (W + 0.03, E1[0][0], tz), (W + 0.85, E1[0][1], tz + 0.012), skip="B", grp="ter")
for i in range(15):
    box("X", "joint", (W + 0.06, E1[0][0] + 0.04 + i * 0.068, tz + 0.012), (W + 0.82, E1[0][0] + 0.075 + i * 0.068, tz + 0.013), skip="BNSEW", grp="ter", lm=0.4)
ob("ext-grille-n2", "Grille gratte-neige, entrée du logement 2", "equipement")
box("X", "fonte", (7.28, DP + 0.03, zp), (8.28, DP + 0.80, zp + 0.012), skip="B", grp="ter")
for i in range(14):
    box("X", "joint", (7.32 + i * 0.068, DP + 0.06, zp + 0.012), (7.355 + i * 0.068, DP + 0.77, zp + 0.013), skip="BNSEW", grp="ter", lm=0.4)
ob("ext-caniveau-garages", "Caniveau devant les portes de garage", "equipement")
box("X", "inox", (6.55, -0.30, -0.06), (GP[1][1] + 0.1, -0.16, -0.026), skip="B", grp="terrain", lm=0.8)
_n = int((GP[1][1] + 0.04 - 6.58) / 0.025)  # grille à fentes de 12 mm, une tous les 25 mm
add("X", "joint", [(6.58 + i * 0.025 + a, y, -0.0255) for i in range(_n) for a, y in ((0, -0.282), (0.012, -0.282), (0.012, -0.178), (0, -0.178))], [tuple(range(4 * i, 4 * i + 4)) for i in range(_n)], smooth=False)


@gen
def applique(x, y, z, dx, dy):
    """applique extérieure, éclairage vers le bas"""
    c = (x + dx * 0.09, y + dy * 0.09)
    cylindre("X", "noir", (*c, z - 0.10), (*c, z + 0.10), 0.05, 14)
    barre("X", (x, y, z), (*c, z), "noir", 0.012)
    lathe("X", "lampe", [(0.0001, -0.104), (0.04, -0.104)], (*c, z), 12)
    light("spot", (*c, z - 0.108), 0.038, 5)  # comme une vraie applique : environ 75 lux au pied du mur, le soir


for i, (nom, *q) in enumerate((("entrée du logement 1", W, 3.32, 4.50, 1, 0), ("entrée du logement 2", 7.07, DP, 7.42, 0, 1), ("porte de l’atelier", 6.30, 0, 2.15, 0, -1), ("portes du garage", 12.32, 0, 2.25, 0, -1), ("escalier extérieur", TX, 1.9, 2.35, 1, 0))):
    ob(f"ext-applique-{i + 1}", f"Applique extérieure, {nom}", "eclairage")
    applique(*q)

# ---------------------------------------------------------------- façades
H = lambda L, z=0: [(a, c - z, b, d - z) for a, b, c, d in L]
ev = 9.62
ob("ext-facade-sud", "Façade sud", "facade")
rect("X", "pierre", (0, 0, 0), (1, 0, 0), (0, 0, 1), W, 2.68, [*H(SG), (ax0 + 0.06, 0, ax1 - 0.06, APP["z_toit"][1] - 0.10)], grp="ext")
rect("X", "facade", (0, 0, 2.68), (1, 0, 0), (0, 0, 1), W, 6.12, H(S1 + S2, 2.68), grp="ext")
_xs = np.linspace(ax1, GP[1][1] + 0.05, 41)  # chant de la dalle, visible sur 2 cm au-dessus de l'enrobé : sans lui, un jour passait sous la façade
add("X", "beton", [(x, -0.003, z) for x in _xs for z in (-0.09, 0.0005)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(40)])
ob("ext-facade-ouest", "Façade ouest", "facade")
rect("X", "ocre", (0, DP, 0), (0, -1, 0), (0, 0, 1), DP, ev, grp="ext")
ob("ext-facade-est", "Façade est", "facade")
rect("X", "ocre", (W, 0, tz), (0, 1, 0), (0, 0, 1), DP, ev - tz, H(E1 + E2, tz), grp="ext")
_g8 = lambda z0: [(0, 0), (W, 0), (W, ev - z0), (W / 2, 11.72 - z0), (0, ev - z0)]
ob("ext-pignon-sud", "Pignon sud en bardage", "facade")
poly("X", "bardage", (0, -0.02, 8.8), (1, 0, 0), (0, 0, 1), _g8(8.8), [[(a, c - 8.8), (b, c - 8.8), (b, d - 8.8), (a, d - 8.8)] for a, b, c, d in [LUC, *PS]], grp="ext", rot=True)
ob("ext-facade-nord", "Façade nord et pignon", "facade")
rect("X", "ocre", (W, DP, 0), (-1, 0, 0), (0, 0, 1), W, 8.8, [(W - b, c, W - a, d) for a, b, c, d in N1 + N2], grp="ext")
poly("X", "ocre", (W, DP, 8.8), (-1, 0, 0), (0, 0, 1), _g8(8.8), [[(W - b, c - 8.8), (W - a, c - 8.8), (W - a, d - 8.8), (W - b, d - 8.8)] for a, b, c, d in PN], grp="ext")
ob("ext-linteaux-n2", "Linteaux béton du 2e étage", "facade")
for a, b, c, d in S2:
    box("X", "beton_dehors", (a - 0.18, -0.035, d), (b + 0.18, 0, d + 0.13), skip="N", grp="ext")
ob("ext-encadrements-pignons", "Encadrements des fenêtres proposées dans les pignons", "menuiserie")
for (a, b, c, d), s in [(q, -1) for q in PS] + [(q, 1) for q in PN]:
    y0, y1 = (-0.05, -0.02) if s < 0 else (DP, DP + 0.03)
    for p, q in (((a - 0.09, c - 0.09), (a, d + 0.11)), ((b, c - 0.09), (b + 0.09, d + 0.11)), ((a, d), (b, d + 0.11)), ((a, c - 0.09), (b, c))):
        box("X", "volet", (p[0], y0, p[1]), (q[0], y1, q[1]), skip="N" if s < 0 else "S", grp="ext")
ob("combles-barres-appui", "Barres d’appui des fenêtres de pignon", "garde-corps")
for (a, b, c, d), y in [(q, 0.07) for q in PS] + [(q, DP - 0.07) for q in PN]:  # l'allège n'a que 75 cm : protection jusqu'à 1 m du sol, dans l'épaisseur du mur
    for h in (0.88, 1.00):
        barre("X", (a + 0.004, y, zC + h), (b - 0.004, y, zC + h), "noir", 0.016, 10)
ob("ext-grilles-ventilation", "Grilles de façade : aération haute du garage et de l’atelier", "equipement")
with place(0, 5.95, 0.0):
    grille_air("X", 0, 2.41, 0.24, 0.20, "bac")
for a, b, _q, d in GP:
    with place(0, (a + b) / 2, 0.0):
        grille_air("X", 0, d + 0.095, 1.20, 0.09, "bac")
C_ = AB["conduit_est"]
ob("ext-conduit-est", "Conduit en saillie sur la façade est", "facade")
a, b, c, d = C_["rect"]
box("X", "ocre", (a, b, C_["z_bas"]), (c, d, rt - (c - XR) * sl - 0.12), skip="W", grp="ext")

# façade et murs des garages sous terrasse
ob("ext-garages-voisins", "Garage sous la terrasse, façade et murs", "exterieur")
rect("X", "ocre", (W, 0, -0.03), (1, 0, 0), (0, 0, 1), TX - W, tz + 0.03, [(a - W, 0, b - W, d + 0.03) for a, b, c, d in GP], grp="ter")
rect("X", "ocre", (TX, 0, -0.03), (0, 1, 0), (0, 0, 1), py0, tz + 0.03, grp="ter")
box("X", "beton_dehors", (W, -0.05, tz - 0.12), (TX + 0.03, 0, tz + 0.015), grp="ter")

# balcon bois du 1er étage
ob("ext-balcon", "Balcon bois du 1er étage", "exterieur")
z, yb = 2.80, -1.05
box("X", "volet", (0, yb, z - 0.10), (W, 0, z), skip="N", grp="bal")
for x in np.linspace(0.35, W - 0.35, 6):
    if not ax0 - 0.2 < x < ax1 + 0.2:  # ailleurs, le toit de l'appentis touche le plancher du balcon
        box("X", "volet", (x - 0.06, yb + 0.08, z - 0.26), (x + 0.06, 0, z - 0.10), skip="NT", grp="bal")
P_ = [(0.05, -0.05), (0.05, yb + 0.05), (W - 0.05, yb + 0.05), (W - 0.05, -0.05)]
for a, b in zip(P_, P_[1:]):
    retour = a[0] == b[0]  # les lisses de côté s'arrêtent contre celle de face
    for h, q in ((0.93, 0.0315), (0.10, 0.0245)):
        box("X", "volet", (min(a[0], b[0]) - q, min(a[1], b[1]) + (q if retour else -q), z + h - 0.035), (max(a[0], b[0]) + q, max(a[1], b[1]) + q, z + h + 0.035), skip="S" if retour else "", grp="bal", lm=0.5)
    L = math.dist(a, b)
    n_ = int(L / 0.15)
    for i in range(1, n_):
        x, y = a[0] + (b[0] - a[0]) * i / n_, a[1] + (b[1] - a[1]) * i / n_
        lathe("X", "volet", [(0.017, 0.13), (0.03, 0.22), (0.018, 0.32), (0.032, 0.50), (0.018, 0.68), (0.03, 0.80), (0.017, 0.90)], (x, y, z), 6)
solids.extend([[0, yb - 0.1, W, yb + 0.12, z - 0.3, z + 1], [-0.2, yb, 0.1, 0, z - 0.3, z + 1], [W - 0.1, yb, W + 0.1, 0, z - 0.3, z + 1]])
floors.append([0, yb, W, t + 0.01, z + 0.02])
for i, (a, b, c, d) in enumerate(S1):
    ob(f"ext-volets-{i + 1}", f"Volets de la porte-fenêtre {i + 1}", "menuiserie")
    w = (b - a) / 2 + 0.02
    for x in (a - w - 0.03, b + 0.03):
        box("X", "volet", (x, -0.05, 2.88), (x + w, -0.012, d), skip="N", grp="ext")
        for h in (0.35, 1.75):
            box("X", "volet", (x + 0.02, -0.07, 2.88 + h), (x + w - 0.02, -0.05, 2.88 + h + 0.1), skip="N", grp="ext")


@gen
def auvent(cote, a, b, zm, zb_, d):
    """auvent sur consoles, protège une entrée de la neige du toit ; cote = plan du mur, a..b le long du mur, d = débord"""
    est = cote == W
    f = (lambda u, v, z: (cote + u, v, z)) if est else (lambda u, v, z: (v, cote + u, z))
    k = math.hypot(d, zm - zb_)
    if est:
        rect("X", "toit_maison", f(d, a, zb_ + 0.07), (0, 1, 0), (-d / k, 0, (zm - zb_) / k), b - a, k, grp="ext", lm=0.8)
        rect("X", "chene", f(d, b, zb_), (0, -1, 0), (-d / k, 0, (zm - zb_) / k), b - a, k, grp="ext", lm=0.8)
        box("X", "toit_maison", (cote + d - 0.01, a + 0.0005, zb_ - 0.02), (cote + d + 0.02, b + 0.0005, zb_ + 0.09), grp="ext", lm=0.4)
    else:
        rect("X", "toit_maison", f(d, b, zb_ + 0.07), (-1, 0, 0), (0, -d / k, (zm - zb_) / k), b - a, k, grp="ext", lm=0.8)
        rect("X", "chene", f(d, a, zb_), (1, 0, 0), (0, -d / k, (zm - zb_) / k), b - a, k, grp="ext", lm=0.8)
        box("X", "toit_maison", (a + 0.0005, cote + d - 0.01, zb_ - 0.02), (b + 0.0005, cote + d + 0.02, zb_ + 0.09), grp="ext", lm=0.4)
    n = round((b - a) / 0.5)
    for i in range(1, n):  # joints debout, comme sur le toit
        sweep("X", "toit_maison", [f(0.0, a + (b - a) * i / n, zm + 0.07), f(d, a + (b - a) * i / n, zb_ + 0.07)], 0.014, 4)
    for v in (a, b):
        q = [f(0, v, zm), f(d, v, zb_), f(d, v, zb_ + 0.07), f(0, v, zm + 0.07)]
        s = (v == b) != est
        poly_ = q if s else q[::-1]
        P0 = V(poly_[0])
        U_ = (V(poly_[1]) - P0).normalized()
        N_ = U_.cross(V(poly_[2]) - P0).normalized()
        V_ = N_.cross(U_)
        poly("X", "toit_maison", tuple(P0), tuple(U_), tuple(V_), [((V(p) - P0).dot(U_), (V(p) - P0).dot(V_)) for p in poly_], grp="ext", lm=0.4)
    for v in (a + 0.12, b - 0.12):  # deux consoles, de part et d'autre de la porte
        sweep("X", "noir", [f(0.01, v, zb_ - 0.55), f(d * 0.86, v, zb_ - 0.02)], 0.022, 6)
        sweep("X", "noir", [f(0.01, v, zb_ - 0.60), f(0.01, v, zm - 0.02)], 0.022, 6)


ob("ext-auvent-n1", "Auvent de l’entrée du logement 1", "exterieur")
auvent(W, 3.20, 5.25, 5.62, 5.34, 1.35)
ob("ext-auvent-n2", "Auvent de l’entrée du logement 2", "exterieur")
auvent(DP, 6.95, 9.35, 8.52, 8.26, 1.35)

# ---------------------------------------------------------------- appentis existant : local vélos et skis
az, (zs, zn) = APP["z_sol"], APP["z_toit"]
pe0, pe1 = APP["porte_est"]
z_app = lambda y: zn + (zs - zn) * (y / ay0)  # sous-face du toit
ob("ext-abri-tole", "Appentis en tôle : local vélos et skis", "exterieur")
db = APP["debord"]
Lk = math.hypot(-ay0 + db, z_app(ay0 - db) - zn)
dv = V((0, ay0 - db, z_app(ay0 - db) - zn)).normalized()
A0 = V((ax0 - 0.1, 0, zn))
PAS_O, AMP_O = 0.177, 0.024  # onde d'une plaque courante : 177 mm d'une crête à l'autre, 51 mm de haut


def ondulee(zone: str, m: str, O: tuple, U: tuple, Vv: tuple, L: float, haut, sens: int = 1, rang: float = 0.35, bord: float = 0) -> None:
    """plaque ondulée, crêtes dans le sens Vv, normale U x Vv ; haut : longueur, ou fonction de l'abscisse. Les ondes suivent la position dans la maison : les deux
    faces d'une même paroi vont ensemble (sens = -1 dedans). bord : tranche de la rive basse, et longueur de son dessous, vu d'en bas"""
    O, U, Vv = V(O), V(U).normalized(), V(Vv).normalized()
    N_, axe = U.cross(Vv), 0 if abs(U.x) > 0.5 else 1
    H_ = haut if callable(haut) else (lambda u: haut)
    nu, nv = max(2, math.ceil(L / PAS_O * (12 if FIN else 8))), max(1, math.ceil(max(H_(0), H_(L)) / rang))
    D = [(u, O + U * u) for u in (L * i / nu for i in range(nu + 1))]
    D = [(u, P + N_ * (sens * AMP_O * math.cos(2 * pi * P[axe] / PAS_O))) for u, P in D]
    s_ = MAT[m]["scale"]
    vs = [tuple(P + Vv * (H_(u) * k / nv)) for k in range(nv + 1) for u, P in D]
    uv = [(u / s_, H_(u) * k / nv / s_) for k in range(nv + 1) for u, P in D]
    fs = [(k * (nu + 1) + i, k * (nu + 1) + i + 1, (k + 1) * (nu + 1) + i + 1, (k + 1) * (nu + 1) + i) for k in range(nv) for i in range(nu)]
    add(zone, m, vs, fs, [uv[q] for f in fs for q in f], ang=70)
    if bord:
        n, e = nu + 1, N_ * -0.0065
        vs = [tuple(P) for u, P in D] + [tuple(P + e) for u, P in D] + [tuple(P + e) for u, P in D] + [tuple(P + e + Vv * bord) for u, P in D]
        fs = [(n + i, n + i + 1, i + 1, i) for i in range(nu)] + [(3 * n + i, 3 * n + i + 1, 2 * n + i + 1, 2 * n + i) for i in range(nu)]
        add(zone, m, vs, fs, ang=40)


def fixations(O: V, U: V, Vv: V, L: float, rangs: list, tous: int = 3) -> None:
    """têtes de tire-fond sur une crête sur trois"""
    N_, axe = U.cross(Vv), 0 if abs(U.x) > 0.5 else 1
    a, b = sorted((O[axe], (O + U * L)[axe]))
    for k in range(math.ceil((a + 0.03) / PAS_O), math.floor((b - 0.03) / PAS_O) + 1):
        if k % tous == 0:
            P = O + U * abs(k * PAS_O - O[axe]) + N_ * AMP_O
            for v in rangs:
                cylindre("X", "bac", tuple(P + Vv * v), tuple(P + Vv * v + N_ * 0.009), 0.013, 8)


def madrier(zone: str, m: str, a: tuple, b: tuple, l: float, h: float) -> None:
    """pièce de bois droite de a à b, axe de la face du dessus ; l : largeur, h : hauteur"""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    c = d.cross(V((0, 0, 1))).normalized()
    n, g, s_, Lg = c.cross(d), MAT[m]["grain"], MAT[m]["scale"], (b - a).length
    q = [c * (l / 2), c * (l / 2) - n * h, c * (-l / 2) - n * h, c * (-l / 2)]
    for k in range(4):
        p0, p1 = q[k], q[(k + 1) % 4]
        w = (p1 - p0).length
        vs = [tuple(a + p0), tuple(a + p1), tuple(b + p1), tuple(b + p0)]
        uv = [(0, 0), (0, w), (Lg, w), (Lg, 0)]
        add(zone, m, vs, [(0, 1, 2, 3)], [(u / s_, v / s_ + k * 0.37) if g != "v" else (v / s_ + k * 0.37, u / s_) for u, v in uv], smooth=False)
    for P, ordre in ((a, (3, 2, 1, 0)), (b, (0, 1, 2, 3))):
        add(zone, m, [tuple(P + q[k]) for k in ordre], [(0, 1, 2, 3)], smooth=False)


P_, up = A0 + V((0, ay0 - db - 0.05, z_app(ay0 - db - 0.05) - zn)), -dv
nt_ = V((1, 0, 0)).cross(up)
Lt = Lk + 0.05 / abs(dv[1])
ondulee("X", "toleext", tuple(P_ + nt_ * 0.078), (1, 0, 0), tuple(up), ax1 - ax0 + 0.2, 2.35, bord=0.9)  # deux rangs de plaques, celui du haut recouvre l'autre
yh = yb + 0.06  # les plaques s'arrêtent dans l'épaisseur du plancher du balcon : plus loin, leurs crêtes le traverseraient
ondulee("X", "toleext", tuple(P_ + up * 2.17 + nt_ * 0.087), (1, 0, 0), tuple(up), ax1 - ax0 + 0.2, (yh - P_.y) / up.y - 2.17, bord=0.12)
fixations(P_ + nt_ * 0.078, V((1, 0, 0)), up, ax1 - ax0 + 0.2, [0.16, 1.15])
fixations(P_ + nt_ * 0.087, V((1, 0, 0)), up, ax1 - ax0 + 0.2, [2.26, 2.95])
rect("X", "volet", tuple(A0 + V((ax1 - ax0 + 0.2, ay0 - db, z_app(ay0 - db) - zn))), (-1, 0, 0), tuple(-dv), ax1 - ax0 + 0.2, db / abs(dv[1]), grp="abri", lm=0.4)
box("X", "volet", (ax0 - 0.1, ay0 - db - 0.02, z_app(ay0 - db) - 0.07), (ax1 + 0.1, ay0 - db, z_app(ay0 - db) + 0.045), grp="abri", lm=0.5)
for x in (ax0, ax1 + 0.1):  # sous-face des rives, de part et d'autre des parois
    rect("X", "volet", (x, ay0, z_app(ay0)), (-1, 0, 0), tuple(-dv), 0.1, -ay0 / abs(dv[1]), grp="abri", lm=0.4)
for x, s in ((ax0 - 0.1, -1), (ax1 + 0.1, 1)):  # planches de rive : elles cachent le profil des ondes
    madrier("X", "volet", (x + s * 0.011, yh, z_app(yh) + 0.115), (x + s * 0.011, ay0 - db - 0.03, z_app(ay0 - db - 0.03) + 0.115), 0.022, 0.175)
e_ = 0.06  # de la face extérieure à la crête des ondes intérieures


for zone, m, d_, s in (("X", "toleext", 0.0, 1), ("G", "tole", e_ - AMP_O, -1)):
    top = 0.0 if s > 0 else 0.01  # la face extérieure monte jusqu'à la sous-face du toit
    y0_, y1_, zl = ay0 + d_, 0.0, 2.12
    monte = lambda a, sg: (lambda u: z_app(a + sg * u) - top - az)
    # ouest, sud, puis est de part et d'autre de la porte et au-dessus
    rg = 0.12 if m == "tole" else 0.35  # dedans, un point de lumière tous les 12 cm : plus espacés, veste et casques y laissaient des traînées sombres
    ondulee(zone, m, (ax0 + d_, y1_ if s > 0 else y0_, az), (0, -s, 0), (0, 0, 1), y1_ - y0_, monte(y1_ if s > 0 else y0_, -s), s, rang=rg)
    ondulee(zone, m, (ax0 + d_ if s > 0 else ax1 - d_, y0_, az), (s, 0, 0), (0, 0, 1), ax1 - ax0 - 2 * d_, z_app(ay0) - top - az, s, rang=rg)
    for a, b, z0_ in ((y0_, pe0, az), (pe1, y1_, az), (pe0, pe1, zl)):
        o = a if s > 0 else b
        ondulee(zone, m, (ax1 - d_, o, z0_), (0, s, 0), (0, 0, 1), b - a, (lambda f, z0_: (lambda u: f(u) - (z0_ - az)))(monte(o, s), z0_), s, rang=rg)
fixations(V((ax0, ay0, az)), V((1, 0, 0)), V((0, 0, 1)), ax1 - ax0, [0.12, 0.85, 1.60])
fixations(V((ax1, ay0, az)), V((0, 1, 0)), V((0, 0, 1)), pe0 - ay0, [0.12, 0.85, 1.60])
for x0_, x1_ in ((ax0 - 0.034, ax0 + 0.045), (ax1 - 0.045, ax1 + 0.034)):  # cornières d'angle
    box("X", "toleext", (x0_, ay0 - 0.034, az), (x1_, ay0 + 0.045, z_app(ay0)), skip="TB", grp="abri", lm=0.5)
for a, b, c, d in ((pe0 - 0.07, pe0, az, 2.19), (pe1 + 0.012, pe1 + 0.075, az, 2.19), (pe0, pe1 + 0.012, 2.12, 2.19)):  # encadrement de la porte, dehors puis dedans
    box("X", "volet", (ax1 - 0.03, a, c), (ax1 + 0.034, b, d), grp="abri", lm=0.5)
    box("G", "volet", (ax1 - e_ - 0.018, a, c), (ax1 - 0.03, b, d), lm=0.5)
# ossature bois, supposée : poteaux d'angle, lisses et pannes
crete = lambda y: 2.695 + (zs - 0.055 - 2.695) * (y / ay0) - 2 * AMP_O  # dessous des ondes du plafond
for x in (ax0 + e_ - 0.01, ax1 - e_ - 0.035):
    box("G", "volet", (x, ay0 + e_ - 0.01, az), (x + 0.045, ay0 + e_ + 0.035, crete(ay0 + e_) - 0.07), skip="TB", lm=0.4)
box("G", "volet", (ax0 + e_ - 0.01, ay0 + e_ - 0.012, crete(ay0 + 0.1) - 0.09), (ax1 - e_ + 0.01, ay0 + e_ + 0.045, crete(ay0 + 0.1) + 0.012), lm=0.4, grp="plaf")
box("G", "volet", (ax0 + e_ - 0.01, -0.05, crete(-0.03) - 0.10), (ax1 - e_ + 0.01, -0.006, crete(-0.03)), lm=0.4, grp="plaf")
for x in (ax0 + e_ + 0.012, ax1 - e_ - 0.012):
    madrier("G", "volet", (x, -0.05, crete(-0.05) + 0.02), (x, ay0 + e_ + 0.04, crete(ay0 + e_ + 0.04) + 0.02), 0.045, 0.09)
for y in (-0.80, -1.95, -3.10):
    box("G", "volet", (ax0 + e_ - 0.01, y - 0.03, crete(y) - 0.10), (ax1 - e_ + 0.01, y + 0.03, crete(y) + 0.004), lm=1.5, grp="plaf")
for y in (-0.045, ay0 + e_ + 0.004):  # closoirs de mousse au bout des ondes : le jour n'entre plus par là
    box("G", "joint", (ax0 + e_ - 0.01, y, crete(y) - 0.002), (ax1 - e_ + 0.01, y + 0.03, crete(y) + 0.05), lm=0.4, grp="plaf")


# tranches de la baie, entre les deux peaux de la paroi
rect("G", "volet", (ax1, pe0 - 0.0005, az), (-1, 0, 0), (0, 0, 1), e_, 2.12 - az, lm=0.5)
rect("G", "volet", (ax1 - e_, pe1, az), (1, 0, 0), (0, 0, 1), e_, 2.12 - az, lm=0.5)
rect("G", "volet", (ax1 - e_, pe0, 2.1205), (0, 1, 0), (1, 0, 0), pe1 - pe0, e_, lm=0.5)
rect("G", "beton", (ax0, ay0, az), (1, 0, 0), (0, 1, 0), ax1 - ax0, -ay0)
rect("G", "pierre", (ax0 + e_, -0.006, az), (1, 0, 0), (0, 0, 1), ax1 - ax0 - 2 * e_, zn - az - 0.01)
# contre le mur, le plancher du balcon (dessous à 2,70 m) descend plus bas que la tôle : le plafond passe dessous, sans quoi on le verrait de l'intérieur
pl_ = V((0, ay0, zs - 0.055 - 2.695)).normalized()
ondulee("G", "tole", (ax0 + e_ - AMP_O, 0, 2.695 - AMP_O), (1, 0, 0), tuple(pl_), ax1 - ax0 - 2 * (e_ - AMP_O), math.hypot(ay0, zs - 0.055 - 2.695), -1, 0.12)
box("X", "beton_dehors", (ax0 - 0.04, ay0 - 0.04, -0.35), (ax1 + 0.04, ay0, az), skip="N", grp="abri", lm=0.4)
box("X", "beton_dehors", (ax1, ay0, -0.35), (ax1 + 0.04, 0, az), skip="WS", grp="abri", lm=0.4)
solids.extend([[ax0 - 0.05, ay0, ax0 + 0.1, 0, 0, 2.4], [ax0, ay0 - 0.05, ax1, ay0 + 0.1, 0, 2.4],
               [ax1 - 0.08, ay0, ax1 + 0.05, pe0, 0, 2.4], [ax1 - 0.08, pe1, ax1 + 0.05, 0, 0, 2.4]])
F("G", "ext-abri-tole", ax1 - 0.1, pe0, ax1 + 0.35, pe1, az - 0.03)
ob("ext-abri-porte", "Porte du local vélos et skis", "porte")
with dyn("pv", "G", (ax1 - 0.03, pe1 - 0.02, az), 96, True):
    part("vantail", "vantail", "porte")
    rbox("G", "volet", (ax1 - 0.05, pe0 + 0.021, az + 0.04), (ax1 - 0.01, pe1 - 0.021, 2.10), 0.004)
    for y in (pe0 + 0.02, pe1 - 0.11):
        box("G", "bac", (ax1 - 0.055, y, az + 0.03), (ax1 - 0.005, y + 0.09, 2.11), lm=0.5)
    for s in (-0.055, -0.005):
        sweep("G", "noir", [(ax1 + s, pe0 + 0.10, az + 0.95), (ax1 + s + (0.05 if s > -0.03 else -0.05), pe0 + 0.10, az + 0.95), (ax1 + s + (0.05 if s > -0.03 else -0.05), pe0 + 0.10, az + 1.12)], 0.010, 6)
part(None)
solids.append(dict(door="pv", r=[ax1 - 0.1, pe0, ax1 + 0.05, pe1, az, 2.1]))

# ---------------------------------------------------------------- derrière la maison : le bûcher existant est retiré (docs/decisions.md, 43), il ne reste qu'un petit abri pour la pompe à chaleur
PC = AB["pompe_a_chaleur"]
lx0, ly0, lx1, ly1 = PC["rect"]
by0, by1 = ly0, ly1 + 0.10
bz, (bh, bb) = PC["z_sol"], PC["z_toit"]
ob("ext-abri-pac", "Petit toit de la pompe à chaleur", "exterieur")
Lb = math.hypot(by1 - by0, bh - bb)
u_ = ((by0 - by1) / Lb, (bh - bb) / Lb)
rect("X", "toit_maison", (lx1 + 0.1, by1, bb), (-1, 0, 0), (0, *u_), lx1 - lx0 + 0.2, Lb, grp="ter", lm=0.6)
rect("X", "bardage", (lx0 - 0.1, by1, bb - 0.05), (1, 0, 0), (0, *u_), lx1 - lx0 + 0.2, Lb, grp="ter", lm=0.4)
for i in range(1, 5):  # joints debout, comme sur le toit
    x = lx0 - 0.1 + (lx1 - lx0 + 0.2) * i / 5
    sweep("X", "toit_maison", [(x, by0, bh), (x, by1, bb)], 0.014, 4)
box("X", "volet", (lx0 - 0.1, by1, bb - 0.10), (lx1 + 0.1, by1 + 0.02, bb + 0.02), grp="ter", lm=0.5)
for x, s in ((lx0 - 0.1, -1), (lx1 + 0.1, 1)):
    q = [(by0, bh - 0.10), (by0, bh + 0.02), (by1, bb + 0.02), (by1, bb - 0.10)]
    poly("X", "volet", (x, 0, 0), (0, 1, 0) if s > 0 else (0, -1, 0), (0, 0, 1), [(u if s > 0 else -u, v) for u, v in (q[::-1] if s > 0 else q)], grp="ter", lm=0.4)
box("X", "volet", (lx0 + 0.02, by1 - 0.22, bz), (lx0 + 0.14, by1 - 0.10, bb - 0.04), skip="TB", grp="ter")
z_bu = lambda y: bh + (bb - bh) * (y - by0) / (by1 - by0) - 0.05  # sous-face du toit


# ---------------------------------------------------------------- pompe à chaleur, hors de vue des routes et de la cour
def lames(m: str, o: tuple, axe: tuple, L: float, dehors: tuple, z0: float, z1: float, pas: float = 0.135, larg: float = 0.12, ep: float = 0.02, a: float = 0.70) -> None:
    """claustra à lames inclinées, bord bas vers l'extérieur : l'air passe entre elles, la vue plongeante depuis la route est coupée"""
    n, h_ = V(dehors), V((0, 0, 1))
    d, t_ = n * math.cos(a) - h_ * math.sin(a), n * math.sin(a) + h_ * math.cos(a)  # largeur de la lame, normale du dessus
    u = d.cross(t_)
    p0 = V(o) - n * (larg * math.cos(a) / 2) + (V(axe) * L if u.dot(V(axe)) < 0 else V((0, 0, 0)))
    z = z0 + larg * math.sin(a)
    while z < z1:
        p = V((p0.x, p0.y, z))
        rect("X", m, tuple(p + t_ * (ep / 2)), tuple(u), tuple(d), L, larg, grp="ter", lm=0.35)
        rect("X", m, tuple(p + u * L - t_ * (ep / 2)), tuple(-u), tuple(d), L, larg, grp="ter", lm=0.35)
        rect("X", m, tuple(p + d * larg + t_ * (ep / 2)), tuple(u), tuple(-t_), L, ep, grp="ter", lm=0.35)
        rect("X", m, tuple(p + u * L + t_ * (ep / 2)), tuple(-u), tuple(-t_), L, ep, grp="ter", lm=0.35)
        z += pas


ob("rdc-pompe-a-chaleur", "Unité extérieure de la pompe à chaleur", "equipement", usage=dict(technique=True))
ux0, uy0, ux1, uy1 = PC["unite"]
with place(2, ux1, uy0):  # dos à la maison, soufflage vers le nord
    pac("X", bz, w=ux1 - ux0, p=uy1 - uy0, pieds=PC["chassis_m"], mur=uy0 - by0)
ob("ext-goulotte-pac", "Goulotte isolée, de la pompe à chaleur à la colonne technique", "equipement")
gt = BAT["plan"]["gaine_technique"]["n1"]
rbox("X", "ocre", (ux0 + 0.16, by0 + 0.002, bz + 0.48), (gt[2] - 0.05, by0 + 0.16, bz + 0.70), 0.006)  # de la couleur du mur : on la voit entre l'abri et la colonne
for i in range(2):
    x = ux1 - 0.12 - i * 0.12
    tuyau("X", "isolant", [(x, uy0 + 0.01, bz + 1.06 + i * 0.10), (x, by0 + 0.09, bz + 1.06 + i * 0.10), (x, by0 + 0.09, bz + 0.68)], 0.032, 7, 0.06)
ob("ext-claustra-pac", "Claustra à lames inclinées de la pompe à chaleur", "exterieur")
zc0, zc1 = bz + 0.10, z_bu(ly1) - 0.07
cy, cx = ly1 - 0.06, lx0 + 0.08  # plans des lames : nord, ouest
box("X", "volet", (lx1 - 0.15, cy - 0.04, bz), (lx1 - 0.08, cy + 0.04, z_bu(cy + 0.04)), skip="TB", grp="ter", lm=0.4)
for y0, y1 in ((by0 + 0.01, by0 + 0.08), (by0 + 1.10, by0 + 1.17)):
    box("X", "volet", (cx - 0.04, y0, bz), (cx + 0.04, y1, z_bu(y1)), skip="TB", grp="ter", lm=0.4)
for z in (zc0 - 0.05, zc1):
    box("X", "volet", (lx0 + 0.14, cy - 0.03, z), (lx1 - 0.15, cy + 0.03, z + 0.05), skip="EW", grp="ter", lm=0.4)
    box("X", "volet", (cx - 0.03, by0 + 0.08, z), (cx + 0.03, by0 + 1.10, z + 0.05), skip="NS", grp="ter", lm=0.4)
lames("bois_ext", (lx0 + 0.14, cy, 0), (1, 0, 0), lx1 - lx0 - 0.29, (0, 1, 0), zc0, zc1)
lames("bois_ext", (cx, by0 + 0.08, 0), (0, 1, 0), 1.02, (-1, 0, 0), zc0, zc1)
part("cloison", "cloison entre l’air aspiré et l’air soufflé", "exterieur")
hu, y0, y1 = bz + PC["chassis_m"], uy1 - 0.025, uy1 - 0.005  # au nu de la machine, tout autour d'elle
for xa, xb, za, zb in ((cx + 0.05, ux0 - 0.01, bz + 0.03, z_bu(y1)), (ux1 + 0.01, lx1 - 0.085, bz + 0.03, z_bu(y1)), (ux0 - 0.01, ux1 + 0.01, hu + 1.03, z_bu(y1)), (ux0 - 0.01, ux1 + 0.01, bz + 0.03, hu - 0.03)):
    box("X", "volet", (xa, y0, za), (xb, y1, zb), skip="T", grp="ter", lm=0.35)
part("portillon", "portillon d’entretien", "exterieur")
q0, q1 = by0 + 1.185, by1 - 0.235
for y in (q0, q1 - 0.05):
    box("X", "volet", (cx - 0.025, y, zc0 - 0.04), (cx + 0.025, y + 0.05, zc1 + 0.03), grp="ter", lm=0.4)
for z in (zc0 - 0.04, zc1 - 0.02):
    box("X", "volet", (cx - 0.025, q0 + 0.05, z), (cx + 0.025, q1 - 0.05, z + 0.05), skip="NS", grp="ter", lm=0.4)
lames("bois_ext", (cx, q0 + 0.05, 0), (0, 1, 0), q1 - q0 - 0.10, (-1, 0, 0), zc0, zc1 - 0.03)
for z in (zc0 + 0.25, zc1 - 0.35):
    rbox("X", "noir", (cx - 0.034, q0 - 0.05, z), (cx - 0.026, q0 + 0.12, z + 0.05), 0.003, 1)
sweep("X", "noir", [(cx - 0.026, q1 - 0.025, bz + 0.98), (cx - 0.065, q1 - 0.025, bz + 0.98), (cx - 0.065, q1 - 0.025, bz + 1.12), (cx - 0.026, q1 - 0.025, bz + 1.12)], 0.007, 6)
part(None)
ob("ext-ecran-acoustique", "Écran acoustique de la pompe à chaleur : bois dehors, absorbant côté machine", "exterieur")
e0, e1, y0, y1 = lx1 - 0.08, lx1, by0 + 0.012, ly1
poly("X", "bardage", (e1, 0, 0), (0, 1, 0), (0, 0, 1), [(y0, bz + 0.02), (y1, bz + 0.02), (y1, z_bu(y1)), (y0, z_bu(y0))], grp="ter", lm=0.6)
poly("X", "isolant", (e0, 0, 0), (0, -1, 0), (0, 0, 1), [(-y1, bz + 0.02), (-y0, bz + 0.02), (-y0, z_bu(y0)), (-y1, z_bu(y1))], grp="ter", lm=0.4)
rect("X", "volet", (e1, y1, bz + 0.02), (-1, 0, 0), (0, 0, 1), e1 - e0, z_bu(y1) - bz - 0.02, grp="ter", lm=0.5)
solids.append([lx0 - 0.02, by0, lx1, ly1 + 0.05, bz, bb])

# ---------------------------------------------------------------- toiture
ob("ext-toiture", "Toiture bac acier", "toiture")
HW, wd, k_ = 5.0 + DB, y1r - y0r, math.hypot(1, sl)
for s in (-1, 1):
    L = HW * k_
    ex, ez = XR + s * HW, rt - HW * sl
    U = V((0, -1, 0)) if s < 0 else V((0, 1, 0))
    Vv = V((-s, 0, sl)).normalized()
    o = V((ex, y1r if s < 0 else y0r, ez))
    rect("X", "toit_maison", o, U, Vv, wd, L, grp="toit", lm=0.5)
    o2 = o - V((0, 0, 0.14))
    rect("X", "bardage", o2 + U * wd, -U, Vv, wd, L, grp="toit", lm=0.5)
    rect("X", "toit_maison", o2, U, (0, 0, 1), wd, 0.14, grp="toit", lm=0.4)
    for yy, dr in ((y0r, 1), (y1r, -1)):
        a, b = V((XR, yy, rt - 0.14)), V((ex, yy, ez - 0.14))
        p, q = (b, a) if (s < 0) == (dr > 0) else (a, b)
        patches.append(dict(zone="X", mat="toit_maison", P=[tuple(p), tuple(q), tuple(q + V((0, 0, 0.14))), tuple(p + V((0, 0, 0.14)))], T=[(0, 1, 2), (0, 2, 3)], uv=[(0, 0), (0, 5), (0.1, 5), (0.1, 0)], l=[(0, 0), (L, 0), (L, 0.14), (0, 0.14)], w=L, h=0.14, lm=0.4, grp="toit"))
    for d_ in BAT["enveloppe_info"]["pannes"]["axes_depuis_le_faitage_m"]:  # abouts de pannes
        x, zz = XR + s * d_, rt - 0.16 - d_ * sl
        box("X", "beton_dehors", (x - 0.10, y0r + 0.12, zz - 0.26), (x + 0.10, 0, zz), skip="N", grp="toit")
        box("X", "beton_dehors", (x - 0.10, DP, zz - 0.26), (x + 0.10, y1r - 0.12, zz), skip="S", grp="toit")
    for i in range(1, 13):  # joints debout
        y = y0r + wd * i / 13
        a, b = V((XR + s * 0.05, y, rt - 0.05 * sl)), V((ex, y, ez))
        sweep("X", "toit_maison", [tuple(a), tuple(b)], 0.014, 4)
ob("ext-faitage", "Faîtière", "toiture")
for s in (-1, 1):
    rect("X", "toit_maison", (XR + s * 0.22, y1r + 0.02 if s < 0 else y0r - 0.02, rt - 0.22 * sl + 0.025), (0, -1, 0) if s < 0 else (0, 1, 0), tuple(V((-s, 0, sl)).normalized()), wd + 0.04, 0.22 * k_, grp="toit", lm=0.4)
ob("ext-arrets-neige", "Barres d’arrêt de neige", "toiture")
for s in (-1, 1):
    for d_ in (2.6, 4.75):
        x, zz = XR + s * d_, rt - d_ * sl
        for h in (0.09, 0.19):
            sweep("X", "bac", [(x, y0r + 0.15, zz + h), (x, y1r - 0.15, zz + h)], 0.017, 6)
        for i in range(8):
            y = y0r + 0.4 + i * (wd - 0.8) / 7
            sweep("X", "bac", [(x - s * 0.16, y, zz + 0.16 * sl), (x, y, zz + 0.21)], 0.012, 5)
            sweep("X", "bac", [(x, y, zz + 0.21), (x, y, zz)], 0.012, 5)
ob("ext-cheminees", "Souches de cheminée", "toiture")
for x, y, h in ((6.28, 0.92, 1.03), (5.65, 6.42, 0.57)):  # places et hauteurs relevées sur le LiDAR
    box("X", "ocre", (x - 0.32, y - 0.28, rz_(x) + 0.2), (x + 0.32, y + 0.28, rt + h - 0.35), skip="B", grp="toit")
    box("X", "bac", (x - 0.38, y - 0.34, rt + h - 0.28), (x + 0.38, y + 0.34, rt + h - 0.22), grp="toit")

# ---------------------------------------------------------------- bâtiments voisins : façades sud relevées sur les vues de rue, le reste est supposé
LOT = Lot()


def dans_maquette(P: list) -> list:
    """polygone coupé aux limites de la maquette ; vide s'il est dehors"""
    for axe, v, s in ((0, XA + 0.001, 1), (0, XB - 0.001, -1)):
        P = tranche([tuple(map(float, p)) for p in P], axe, v, s) if len(P) > 2 else []
    return P if len(P) > 2 else []


def piece(m: str, P: list, dehors: tuple, lm: float = 0, grp: str = "", zone: str = "X") -> None:
    """petite pièce d'un voisin (menuiserie, volet, nervure de toit) : versée d'un bloc à la fin de l'objet"""
    if P := dans_maquette(P):
        LOT.pose(m, P, dehors, lm, zone)


def facette(m: str, P: list, dehors: tuple, lm: float = 0.35, grp: str = "voisin", zone: str = "X", trous: list = ()) -> None:
    """polygone plan quelconque, orienté à l'opposé du point « dehors » et coupé aux limites de la maquette ; trous : rectangles dressés, percés dans un mur"""
    if not (P := dans_maquette(P)):
        return
    p0 = V(P[0])
    n = V((0, 0, 0))
    for i in range(1, len(P) - 1):
        n += (V(P[i]) - p0).cross(V(P[i + 1]) - p0)
    if n.length < 1e-6:
        return
    n.normalize()
    c = sum((V(p) for p in P), V((0, 0, 0))) / len(P)
    if n.dot(c - V(dehors)) < 0:
        P, n = P[::-1], -n
        p0 = V(P[0])
    U_ = V((-n.y, n.x, 0)).normalized() if abs(n.z) < 0.98 else V((1, 0, 0))
    V_ = n.cross(U_)
    plat = lambda P: [((V(p) - p0).dot(U_), (V(p) - p0).dot(V_)) for p in P]
    q, T = plat(P), [plat(t) for t in map(dans_maquette, trous) if t]
    s_, rot = MAT[m]["scale"], True if m == "bardage" else None  # planches verticales
    k = dict(grp=grp, lm=lm, rot=rot, off=None if MAT[m]["grain"] else (p0.dot(U_) / s_, p0.dot(V_) / s_))  # image calée sur le repère : elle continue d'une face à l'autre, et ses nervures tombent sous celles du toit
    bord = [f(p[i] for p in q) for f, i in ((min, 0), (max, 0))]
    if any(min(p[0] for p in t) < bord[0] + 1e-4 or max(p[0] for p in t) > bord[1] - 1e-4 for t in T):  # ouverture coupée par le bord de la maquette
        for morceau in perce(q, [(*(f(p[0] for p in t) for f in (min, max)), *(f(p[1] for p in t) for f in (min, max))) for t in T]):
            poly(zone, m, tuple(p0), tuple(U_), tuple(V_), morceau, **k)
    else:
        poly(zone, m, tuple(p0), tuple(U_), tuple(V_), q, T, **k)


def bouchon(C: list, zb: float, pans: list) -> None:
    """ferme la coupe d'un bâtiment voisin au bord de la maquette ; en marchant, sa suite la cache"""
    plans = []
    for p, q, r, _ in pans:
        n = (V(q) - V(p)).cross(V(r) - V(p))
        plans.append((-n.x / n.z, -n.y / n.z, V(p).dot(n) / n.z))
    for x, s in ((XA + 0.004, -1), (XB - 0.004, 1)):
        y = sorted(p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]) for p, q in zip(C, C[1:] + C[:1]) if (p[0] - x) * (q[0] - x) < 0)
        if len(y) < 2:
            continue
        z = [lambda t, a=a, b=b, c=c: a * x + b * t + c for a, b, c in plans]
        if len(z) == 2 and abs(plans[0][1] - plans[1][1]) > 1e-6:
            t = -(z[0](0) - z[1](0)) / (plans[0][1] - plans[1][1])
            y = sorted([*y, t]) if y[0] < t < y[-1] else y
        facette("cap", [(x, y[0], zb), (x, y[-1], zb), *[(x, t, min(k(t) for k in z)) for t in y[::-1]]], (x - s, y[0], zb), 0.05)
        if s > 0:  # porte de garage coupée par le bord : de biais, on verrait l'envers de cette fermeture au bout de son tableau
            facette("cap", [(x - 0.002, y[0] + a, b) for a, b in ((0, -0.5), (0.13, -0.5), (0.13, 1.75), (0, 1.75))], (x + 1, y[0], 0), 0.05)


def voisin(i: int, pose, dedans: bool = True) -> list:
    """un bâtiment voisin ; dedans : partie comprise dans la maquette, sinon la suite, vue en marchant (environs.py). Renvoie les pans du toit"""
    v = AB["voisins"][i]
    C, ze, zf_, zb_ = [tuple(p) for p in v["contour"]], v["egout_z"], v["faitage_z"], ZS + 0.05
    toit, k = teinte_toit(C), dict(menu=piece if dedans else pose, entier=dedans)
    M = [Mur(C[j], C[(j + 1) % 4]) for j in range(4)]
    borne = lambda m, a: (min(a, (XB - 0.03 - m.p[0]) / m.u[0]) if dedans else max(a, (XB + 0.03 - m.p[0]) / m.u[0]))
    if i == 0:  # à l'est : pignon blanc sur la route, deux balcons filants à barreaux, deux garages
        P_ = [(a, a + 1.03, z, z + h, "fenetre", "gd") for z, h in ((5.12, 2.0), (2.22, 2.1)) for a in (1.35, 6.20)]
        B_ = {0: [*P_, (1.47, 3.68, -0.45, 1.69, "garage"), (5.0, 7.2, -0.45, 1.69, "garage"), (4.2, 4.8, 8.4, 9.1, "fenetre", "")], 2: [(4.45, 5.3, 7.35, 9.1, "porte"), (1.2, 2.05, 6.2, 7.3)]}
        pans = maison(pose, C, zb_, ze, zf_, lambda j: [(7.5, "voisin_blanc"), (99, "bardage")] if j == 0 else [(99, "voisin_blanc")], lambda j, m, h: B_.get(j) or (percements(m, h, -0.3, z_relief) if j == 1 else []), v.get("faitage", ""), "pans", toit, **k)
        caisse(pose, "pierre_voisin", M[0], 3.86, 4.82, 0, 0.05, zb_, 1.95)
        for z in (2.02, 4.96):
            caisse(pose, "voisin_blanc", M[0], 0.5, 8.5, 0, 0.95, z, z + 0.14)
            bouts = (0.55, borne(M[0], 8.45)) if dedans else (borne(M[0], 0.55), 8.45)
            grille(M[0](bouts[0], 0, 0.9)[:2], M[0](bouts[1], 0, 0.9)[:2], lambda x, y, z=z: z + 0.14, 0.95)
            a = 0.5513 if dedans else 8.4487  # à un millimètre du poteau d'angle : deux faces confondues feraient une tache
            grille(M[0](a, 0, 0.8991)[:2], M[0](a, 0, 0.03)[:2], lambda x, y, z=z: z + 0.14, 0.95)
        r, g = 0.19, 0.215  # escalier de bois du pignon nord, du sol à la porte des combles : marches prises entre deux limons, sinon elles flottent devant le mur
        for k in range(13):
            z, a = 7.35 - r * (k + 1), 5.4 + g * k
            caisse(pose, "bois_ext", M[2], a, a + 0.26, 0.09, 0.93, z - 0.045, z)
        pente = lambda a: 7.325 - r * ((a - 5.4) / g + 0.5)  # milieu des marches
        for d in (0.04, 0.93):
            q = [M[2](a, pente(a) + e, d + w) for w in (0, 0.05) for a, e in ((5.4, -0.18), (9.05, -0.18), (9.05, 0.12), (5.4, 0.12))]
            for f in ((0, 1, 2, 3), (4, 5, 6, 7), *((i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4))):
                pose("bois_ext", [q[i] for i in f], M[2](7.225, pente(7.225) - 0.03, d + 0.025), 0.3)
        caisse(pose, "bois_ext", M[2], 4.3, 5.4, 0.05, 0.98, 7.28, 7.35)
        balustrade(pose, M[2], 4.3, 5.4, 0.95, 7.35)
        for a in (4.36, 5.34):
            caisse(pose, "bois_ext", M[2], a - 0.05, a + 0.05, 0.85, 0.95, 4.2, 7.28)
        for x, y in ((18.9, 5.6), (22.6, 2.4)):
            b = Mur((x - 0.3, y - 0.3), (x + 0.3, y - 0.3))
            caisse(pose, "voisin_blanc", b, 0, 0.6, -0.6, 0, 7.9, 10.6, sans="B")
            caisse(pose, "beton_dehors", b, -0.06, 0.66, -0.66, 0.06, 10.6, 10.68)
    elif i == 1:  # à l'ouest : maison en pierre, pignon en planches
        B_ = [(2.26, 3.91, 0.3, 2.07, "porte"), (4.83, 5.57, 1.39, 2.22, "fenetre", ""), (2.23, 3.17, 2.5, 4.12), (4.7, 5.45, 3.43, 4.24), (4.42, 5.46, 6.17, 7.4, "fenetre", "d"), (3.0, 3.75, 8.35, 9.05)]
        pans = maison(pose, C, zb_, ze, zf_, lambda j: [(ze, "pierre_voisin"), (99, "bardage")] if j in (0, 2) else [(99, "pierre_voisin")], lambda j, m, h: B_ if j == 0 else [b for b in percements(m, h, 2.6, z_relief) if j != 1 or b[0] > 7.6], v.get("faitage", ""), "pans", toit, **k)
        caisse(pose, "bois_ext", M[0], 0.1, 4.1, 0, 0.9, 5.12, 5.24)
        balustrade(pose, M[0], 0.1, 4.1, 0.86, 5.24)
    elif i == 2:  # son garage, surmonté d'une véranda : le toit descend vers l'est
        W_ = [C[3], C[0], C[1], C[2]]
        pans = maison(pose, W_, zb_, ze, zf_, lambda j: [(99, "voisin_blanc")] if j == 3 else [(2.45, "voisin_blanc"), (99, "vitre_voisin")], lambda j, m, h: [(0.35, 2.6, 0.1, 2.05, "garage")] if j == 1 else [], "", "appentis", "voisin_blanc", debord=0.25, **k)  # de dos, on ne sait pas si elle est vitrée : mur plein
        for m in (Mur(W_[1], W_[2]), Mur(W_[2], W_[3])):
            balustrade(pose, m, 0.02, m.L - 0.02, 0.05, 2.45)
            for k in range(math.ceil(m.L / 1.2) + 1):
                a = 0.05 + (m.L - 0.1) * k / math.ceil(m.L / 1.2)
                caisse(pose, "voisin_blanc", m, a - 0.04, a + 0.04, -0.02, 0.05, 2.45, ze + 0.02 if m.u[1] > 0.5 else ze + (zf_ - ze) * (1 - a / m.L))
    else:  # au nord-ouest : maison en pierre, balcon et cheminée sur le pignon est
        B_ = {1: [(3.95, 4.75, 5.6, 7.3, "porte"), (0.5, 1.0, 3.95, 4.6, "fenetre", ""), (3.2, 3.95, 7.65, 9.2, "fenetre", "")]}
        pans = maison(pose, C, zb_, ze, zf_, lambda j: [(99, "pierre_voisin")], lambda j, m, h: B_.get(j) or percements(m, h, 4.6, z_relief), v.get("faitage", ""), "pans", toit, **k)
        caisse(pose, "voisin", M[1], 2.4, 2.9, 0, 0.36, 3.0, zf_ + 0.95)
        caisse(pose, "bois_ext", M[1], 0.05, 4.2, 0, 0.9, 7.42, 7.54)
        balustrade(pose, M[1], 0.05, 4.2, 0.86, 7.54)
    return pans


ob("ext-route-du-camp", "Route du Camp", "terrain")
for v in AB["voisins_nord"]:  # emprise d'un bâtiment d'en face sur le bord de la maquette : fermée comme une coupe. Il n'est dessiné qu'en marchant, et la route, dessous, reste noire
    q = shapely.intersection(shapely.Polygon(v["contour"]), shapely.box(XA, YA, XB - 0.01, YB - 0.01))
    if q.area > 0.2:
        q = list(shapely.normalize(q).exterior.coords)[:-1][::-1]
        z = max(altitude("route-camp", x, y) for x, y in q) + 0.02
        poly("X", "cap", (0, 0, z), (1, 0, 0), (0, 1, 0), q, grp="terrain", lm=0.05)
TOITS_VOISINS = []
for i, v in enumerate(AB["voisins"]):
    ob(f"ext-voisin-{i + 1}", v["nom"], "terrain")
    TOITS_VOISINS.append(pans := voisin(i, facette))
    LOT.verse("X")
    bouchon([tuple(p) for p in v["contour"]], ZS + 0.05, pans)

# ---------------------------------------------------------------- neige : zone à part, affichée à la demande
AUVENTS = [(W, 3.20, W + 1.35, 5.25, 5.69, 5.41, "x"), (6.95, DP, 9.35, DP + 1.35, 8.59, 8.33, "y")]
DENEIGE = [  # surfaces dégagées : cour, escaliers, passages, entrées, routes, devant de la pompe à chaleur et de la petite fenêtre du 1er
    (-0.55, DP, 2.35, 10.45), (2.35, DP, 5.60, 8.70),
    (5.75, -5.45, 15.25, -0.02), (15.2, -1.5, px1 + 0.1, py1), (px0, ny0 - 0.1, PX, 11.9), (10.02, 4.95, 15.6, 6.35), (10.02, 3.55, 11.35, 6.35),
    (6.95, DP, 9.1, 11.9), (XA - 1, -11.3, XB + 1, -5.35), (XA - 1, -12.6, 7.3, -5.35), (7.0, -11.85, 9.5, -5.35), (9.0, -11.6, 11.5, -5.35), (3.4, 11.75, XB + 1, 15.0), (3.4, 11.75, 19.5, 15.8), (XA - 1, 13.2, 3.6, 15.8),
    (-6.5, -5.5, -2.3, -4.3),  # porte du garage de l'ouest
]


def d_rect(x: float, y: float, r: tuple) -> float:
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def epaisseur(x: float, y: float) -> float:
    """neige au sol : 45 cm, bourrelets de déneigement au bord des surfaces dégagées, accumulation au pied des rives du toit"""
    d = min(d_rect(x, y, r) for r in DENEIGE)
    e = 0.45 + 0.03 * math.sin(x * 1.7 + y * 0.9) + 0.025 * math.sin(y * 2.3 - x * 1.1)
    m = min(1.0, max(0.0, min(x - XA, XB - x, y - YA, YB - y) / 1.5))  # le détail s'efface au bord de la maquette, où la neige des environs prend la suite
    e += m * (0.010 * math.sin(x * 4.3 - y * 2.9) + 0.008 * math.sin(y * 5.1 + x * 3.4))
    e += (0.34 + 0.07 * m * math.sin(x * 3.7 + 1.9 * math.sin(y * 2.3)) * math.sin(y * 3.1 + 1.0)) * math.exp(-(((d - 0.60) / 0.36) ** 2))  # tas irréguliers, comme à la pelle
    for xc, y0, y1 in ((-0.95, -0.6, DP + 0.4), (11.05, 0.3, DP + 0.4)):  # chute des versants ouest et est
        q = max(y0 - y, 0, y - y1)
        e += (0.55 if xc < 0 else 0.42) * math.exp(-(((x - xc) / 0.75) ** 2)) * math.exp(-((q / 0.5) ** 2))
    return e * (1 - math.exp(-d / 0.16)) if d > 0 else 0.0


def neige() -> None:
    pres = lambda a, b, m0, m1, fixes: sorted({*lignes(a, m0, 0.42, fixes), *lignes(m0, m1, 0.21, fixes), *lignes(m1, b, 0.42, fixes)})  # maille fine autour de la maison
    fx = _fx + [v + s for r in DENEIGE for q in (0, 0.08, 0.17, 0.28, 0.40) for v, s in ((r[0], -q), (r[2], q))]
    fy = _fy + [v + s for r in DENEIGE for q in (0, 0.08, 0.17, 0.28, 0.40) for v, s in ((r[1], -q), (r[3], q))]
    X_, Y_ = pres(XA, XB, -3.0, 17.4, fx), pres(YA, YB, -5.4, 12.4, fy)
    par: dict[str, list] = {}
    bord = []
    N_ = {}
    for c, d in zip(Y_, Y_[1:]):
        for a, b in zip(X_, X_[1:]):
            k = nature((a + b) / 2, (c + d) / 2)
            m_ = max(epaisseur(x, y) for x in (a, b) for y in (c, d))
            if k in ("maison", "appentis") or m_ < 0.02:
                continue
            if k in ("escalier-est", "passage", "marche-basse", "montee"):
                continue
            par.setdefault(k, []).append((a, c, b, d))
            N_[(a, c)] = (k, b, d)
    cotes = lambda a, c, b, d: (("x", c, -1, a, b, ((a + b) / 2, c - 0.02)), ("x", d, 1, a, b, ((a + b) / 2, d + 0.02)), ("y", a, -1, c, d, (a - 0.02, (c + d) / 2)), ("y", b, 1, c, d, (b + 0.02, (c + d) / 2)))
    vide: dict[str, list] = {}  # bords de chaque surface au-dessus du vide : la neige s'y arrondit au lieu d'y être coupée au couteau
    for (a, c), (k, b, d) in N_.items():
        for axe, cote, _s, v0, v1, m in cotes(a, c, b, d):
            q = nature(*m) if XA < m[0] < XB and YA < m[1] < YB else k
            if q != k and q not in ("maison", "appentis") and altitude(k, *m) - altitude(q, *m) - epaisseur(*m) > 0.2:
                vide.setdefault(k, []).append((axe, cote, v0, v1))

    def couche(k: str, x: float, y: float) -> float:
        d = min((math.hypot(*((y - c, max(u - x, 0, x - v)) if axe == "x" else (x - c, max(u - y, 0, y - v)))) for axe, c, u, v in vide.get(k, ())), default=9.0)
        return epaisseur(x, y) * (1 - 0.62 * math.exp(-d / 0.15))

    # tranches de neige au bord des surfaces en surplomb et de la maquette
    dec: dict[str, dict] = {}  # sommets de bord avancés de 4 mm, jusqu'au nu de la tranche : aucun jour entre les deux
    for (a, c), (k, b, d) in N_.items():
        for axe, cote, s, v0, v1, m in cotes(a, c, b, d):
            dehors = not (XA < m[0] < XB and YA < m[1] < YB)
            q = None if dehors else nature(*m)
            if q == k or (not dehors and q in ("maison", "appentis")):
                continue
            f = (lambda u: (u, cote)) if axe == "x" else (lambda u: (cote, u))
            L = [(u if axe == "x" else biais(cote, u), altitude(k, *f(u)), altitude(k, *f(u)) + couche(k, *f(u)) + 0.004) for u in (v0, v1)]
            if not dehors and all(altitude(q, *f(u)) + couche(q, *f(u)) > h - 0.01 for u, (_a, _z0, h) in zip((v0, v1), L)):
                continue
            bord.append((axe, cote, s, L))
            for u in (v0, v1):
                p = tuple(round(v, 4) for v in f(u))
                dx, dy = dec.setdefault(k, {}).get(p, (0.0, 0.0))
                dec[k][p] = (dx, 0.004 * s) if axe == "x" else (0.004 * s, dy)
    for k, L in par.items():
        maison_ = k.startswith("terrasse") or k in ("plateforme", "cour", "bande")
        ob(*(("ext-neige-sol", "Neige sur la terrasse, la cour et la plateforme", "neige") if maison_ else ("ext-neige-terrain", "Neige sur le terrain", "neige-terrain")))
        nappe("N", "neige", L, lambda x, y, k=k: altitude(k, x, y) + couche(k, x, y) + 0.004, "", 0.8 if k in ("terrasse", "terrasse-nord", "plateforme") else 0.5, decale=dec.get(k))
    ob("ext-neige-terrain", "Neige sur le terrain", "neige-terrain")
    bord.sort(key=lambda t_: (t_[0], t_[1], t_[2], t_[3][0][0]))
    cur_: list = []
    cle = None
    for axe, cote, s, L in [*bord, ("z", 0, 0, [(0, 0, 0)])]:
        k = (axe, cote, s)
        if cur_ and (k != cle or abs(cur_[-1][0] - L[0][0]) > 1e-6):
            muret("N", "neige", (cle[1] + 0.004 * cle[2], cur_), cle[0], cle[2], "", 0.4)  # 4 mm devant le mur qu'elle recouvre
            cur_ = []
        cle = k
        cur_ += L if not cur_ else L[1:]

    def pan(m: str, x0: float, x1: float, y0: float, y1: float, zf, e: float, lm: float = 0.5, r: float = 0.10) -> None:
        """couche de neige sur un pan de toit : épaisseur nulle aux bords, arrondie"""
        bord_ = [r * q for q in (0, 0.10, 0.25, 0.45, 0.75, 1.15, 1.7, 2.6)]
        g = lambda a, b: sorted({*(a + q for q in bord_), *np.linspace(a + r * 4, b - r * 4, max(3, int((b - a) / (0.7 if b - a > 6 else 0.22)))), *(b - q for q in bord_)})
        gx, gy = g(x0, x1), g(y0, y1)
        f1 = lambda v, a, b: 1 - math.exp(-min(v - a, b - v) / r)  # le produit des deux arrondit les angles
        ff = lambda x, y: zf(x, y) + e * f1(x, x0, x1) * f1(y, y0, y1) * (1 + 0.05 * math.sin(x * 2.1 + y * 1.3) + 0.03 * math.sin(x * 5.3 - y * 4.1))
        nappe("N", m, [(a, c, b, d) for a, b in zip(gx, gx[1:]) for c, d in zip(gy, gy[1:])], ff, "", lm)

    ob("ext-neige-toit", "Neige sur le toit, 45 cm", "neige")
    pan("neige", XR - HW, XR + HW, y0r, y1r, lambda x, y: rt - abs(x - XR) * sl, 0.46, 0.7)
    ob("ext-neige-petits-toits", "Neige sur l’appentis, les auvents et l’abri de la pompe à chaleur", "neige")
    pan("neige", ax0 - 0.1, ax1 + 0.1, ay0 - db, yb, lambda x, y: z_app(y) + 0.09, 0.42)  # rien sous le balcon
    for x0, y0, x1, y1, h0, h1, ax_ in AUVENTS:
        pan("neige", x0, x1, y0, y1, (lambda x, y, a=x0, b=x1, h0=h0, h1=h1: h0 + (h1 - h0) * (x - a) / (b - a)) if ax_ == "x" else (lambda x, y, a=y0, b=y1, h0=h0, h1=h1: h0 + (h1 - h0) * (y - a) / (b - a)), 0.30, r=0.07)
    pan("neige", lx0 - 0.1, lx1 + 0.1, by0, by1, lambda x, y: bh + (bb - bh) * (y - by0) / (by1 - by0), 0.42)
    pan("neige", qx - 0.47, qx + 0.47, qy - 1.17, qy + 1.17, lambda x, y: tz + 0.75, 0.30, r=0.06)
    ob("ext-neige-voisins", "Neige sur les toits voisins", "neige-terrain")
    for i, pans in enumerate(TOITS_VOISINS):
        part(f"toit-{i + 1}", AB["voisins"][i]["nom"])
        for g3 in pans:
            neige_toit(lambda m, P, c, lm: facette(m, P, c, lm, "", "N"), g3)
    part(None)


neige()
