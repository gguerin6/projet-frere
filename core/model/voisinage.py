"""Maisons du voisinage : volumes simples, percés et coiffés. Servi dans la maquette (exterieur.py) et au-delà (environs.py).

Chaque face passe par « pose(matière, polygone, centre, densité) » : l'appelant l'oriente à l'opposé de « centre », la coupe et l'enregistre.
Fenêtres et portes sont en retrait dans l'épaisseur du mur, percé à leur place ; loin de la maison ou de dos, elles restent dessinées à plat.
Couleur des toits : photographie aérienne (core/data/releve-ortho.json).
"""
import json
import math
from collections.abc import Callable

from equipements import *

mat("voisin_blanc", nor="painted_plaster_wall", scale=1.6, col="#ddd8cd", rough=0.95, ns=0.5)  # chaux vieillie, moins blanche qu'une peinture neuve
mat("voisin_ocre", nor="painted_plaster_wall", scale=1.6, col="#c7a47a", rough=0.95, ns=0.5)
mat("pierre_voisin", "projet_pierre_voisin", 4.8, rough=0.9, ns=1.2)  # à part de « pierre » : ces façades de 9 à 12 m montrent toute la répétition d'une image
# clarté propre tirée de la photographie aérienne, la chaussée servant d'étalon (0,124 dans le modèle comme sur la photo) : prises telles quelles, ses couleurs étaient trois fois trop claires
for _n, _c in dict(sombre="#3a3c41", moyen="#545657", clair="#646869", galva="#757978", blanc="#a0a4a2", rouille="#60514d").items():
    mat(f"toit_{_n}", "projet_bac", 2.0, tint=True, col=_c, rough=0.66, metal=0.0, ns=0.8)  # tôle nervurée, une nervure tous les 50 cm (genere_dehors.py)
mat("vitre_voisin", col="#1b2329", rough=0.03)
mat("rideau_voisin", col="#a8a397", rough=0.05)  # rideau clair derrière une vitre : même brillant qu'elle
ETAGE = 2.75
RELEVE = json.load(open(RACINE + "/core/data/releve-ortho.json", encoding="utf-8"))
CENTRE_VU, PORTEE = (5.0, 3.5), 115.0 if FIN else 70.0  # au-delà de cette distance de la maison, ou de dos, le retrait d'une fenêtre ne se voit pas
Pose = Callable[..., None]


def tranche(P: list, axe: int, v: float, garde: int) -> list:
    """découpe un polygone par un plan perpendiculaire à un axe ; garde le côté donné (+1 au-delà de v, -1 en deçà)"""
    out = []
    for p, q in zip(P, P[1:] + P[:1]):
        a, b = (p[axe] - v) * garde, (q[axe] - v) * garde
        if a >= 0:
            out.append(p)
        if a * b < 0:
            u = a / (a - b)
            out.append(tuple(s + (t - s) * u for s, t in zip(p, q)))
    return out


def decoupe(P: list, axe: int, L: list) -> list[list]:
    """tranches successives d'un polygone entre les cotes L (croissantes) ; une tranche peut être vide"""
    out = []
    for v in L:
        out.append(tranche(P, axe, v, -1) if len(P) > 2 else [])
        P = tranche(P, axe, v, 1) if len(P) > 2 else []
    return [*out, P]


class Mur:
    """façade vue de l'extérieur : abscisse de gauche à droite, altitude, avancée vers l'extérieur"""

    def __init__(s, p: tuple, q: tuple) -> None:
        s.p, s.L = p, math.dist(p, q)
        s.u = ((q[0] - p[0]) / s.L, (q[1] - p[1]) / s.L)

    def __call__(s, a: float, z: float, d: float = 0.0) -> tuple:
        return (s.p[0] + s.u[0] * a + s.u[1] * d, s.p[1] + s.u[1] * a - s.u[0] * d, z)


def caisse(pose: Pose, m: str, M: Mur, a0: float, a1: float, d0: float, d1: float, z0: float, z1: float, lm: float = 0.3, sans: str = "") -> None:
    """boîte posée contre une façade ; sans : faces omises parmi A (dos), B (dessous), T (dessus)"""
    k = lambda i: M((a0, a1, a1, a0)[i % 4], (z0, z1)[i // 4], (d0, d0, d1, d1)[i % 4])
    c = M((a0 + a1) / 2, (z0 + z1) / 2, (d0 + d1) / 2)
    for n, f in (("A", (0, 1, 5, 4)), ("D", (1, 2, 6, 5)), ("F", (2, 3, 7, 6)), ("G", (3, 0, 4, 7)), ("B", (0, 1, 2, 3)), ("T", (4, 5, 6, 7))):
        if n not in sans:
            pose(m, [k(i) for i in f], c, lm)


def retrait(M: Mur, a0: float, a1: float) -> bool:
    """l'ouverture se voit-elle assez de la maison pour être creusée dans le mur ?"""
    x, y, _ = M((a0 + a1) / 2, 0)
    dx, dy = CENTRE_VU[0] - x, CENTRE_VU[1] - y
    return math.hypot(dx, dy) < PORTEE and dx * M.u[1] - dy * M.u[0] > 0


def baie(pose: Pose, M: Mur, a0: float, a1: float, z0: float, z1: float, quoi: str = "fenetre", volets: str = "gd", creux: bool = False, bois: bool = False, traverses: bool = False) -> None:
    """ouverture : fenêtre à deux vantaux, porte pleine, porte de garage à trois vantaux.

    creux : le mur est percé, l'ouverture est au fond ; sinon tout est dessiné à plat, en saillie de quelques centimètres. bois : mur en planches, d'où le
    tour de la baie en bois lui aussi. traverses : volets à deux barres, pour les maisons proches."""
    am, zm = (a0 + a1) / 2, (z0 + z1) / 2
    face = lambda m, a, b, y, z, d, t=0.0: pose(m, [M(a, y, d + t), M(b, y, d - t), M(b, z, d - t), M(a, z, d + t)], M(am, zm, d - 1), 0.5)
    if not creux:
        if quoi == "fenetre":
            face("bois_ext", a0 - 0.07, a1 + 0.07, z0 - 0.07, z1 + 0.07, 0.03)
            for a, b in ((a0, am - 0.03), (am + 0.03, a1)):
                face("vitre_voisin", a, b, z0, z1, 0.06)
            w = (a1 - a0) / 2 + 0.03
            for a in ([a0 - 0.09 - w] if "g" in volets else []) + ([a1 + 0.09] if "d" in volets else []):
                face("volet", a, a + w, z0 - 0.06, z1 + 0.06, 0.06)
        elif quoi == "garage":
            face("fonte", a0 - 0.08, a1 + 0.08, z0, z1 + 0.08, 0.03)
            w = (a1 - a0) / 3
            for i in range(3):
                face("bardage", a0 + i * w + 0.025, a0 + (i + 1) * w - 0.025, z0 + 0.05, z1 - 0.42, 0.06)
                face("vitre_voisin", a0 + i * w + 0.05, a0 + (i + 1) * w - 0.05, z1 - 0.37, z1 - 0.03, 0.06)
        else:
            face("bois_ext", a0 - 0.07, a1 + 0.07, z0, z1 + 0.07, 0.03)
            face("bardage", a0, a1, z0, z1, 0.06)
        return
    e = 0.14 if quoi == "fenetre" else 0.10  # retrait de la menuiserie ; le tour de la baie est peint ou en planches
    tour = "bois_ext" if bois else "voisin_blanc"
    for (p, q), dos in ((((a0, z0), (a0, z1)), (a0 - 1, zm)), (((a1, z0), (a1, z1)), (a1 + 1, zm)), (((a0, z1), (a1, z1)), (am, z1 + 1)), *([(((a0, z0), (a1, z0)), (am, z0 - 1))] if quoi != "fenetre" else [])):
        pose(tour, [M(*p, 0), M(*q, 0), M(*q, -e), M(*p, -e)], M(*dos, -e / 2), 0.5)
    fond = lambda m, u0, u1, w0, w1, ep, sans: caisse(pose, m, M, u0, u1, -e, -e + ep, w0, w1, 0.5, "A" + sans)
    if quoi == "fenetre":
        caisse(pose, "bois_ext" if bois else "beton_dehors", M, a0 - 0.05, a1 + 0.05, -e, 0.045, z0 - 0.045, z0 + 0.008, 0.5, "A")  # appui
        c = 0.065  # dormant et ouvrant réunis
        for k in ((a0, a0 + c, z0, z1, 0.05, "GBT"), (a1 - c, a1, z0, z1, 0.05, "DBT"), (a0 + c, a1 - c, z1 - c, z1, 0.05, "DGT"), (a0 + c, a1 - c, z0 + 0.008, z0 + c, 0.05, "DGB"), (am - 0.05, am + 0.05, z0 + c, z1 - c, 0.05, "BT")):
            fond("bois_ext", *k)
        for k, (u0, u1) in enumerate(((a0 + c, am - 0.05), (am + 0.05, a1 - c))):  # chaque carreau est posé un peu de travers : deux vitres voisines ne reflètent pas le même coin de ciel
            h = math.sin(M(am, 0)[0] * 12.9898 + M(am, 0)[1] * 78.233 + z0 * 37.719 + k) * 43758.5453 % 1
            t, L = (h - 0.5) * 0.010, u1 - u0
            pan = lambda m, a, b: pose(m, [M(a, z0 + c, y(a)), M(b, z0 + c, y(b)), M(b, z1 - c, y(b)), M(a, z1 - c, y(a))], M(am, zm, -1), 0.5)
            y = lambda a, t=t, L=L, u0=u0: -e + 0.02 + t * ((a - u0) / L - 0.5)
            if h * 7.31 % 1 < 0.55:  # rideau tiré sur le côté, dans le même plan que la vitre
                v = u0 + 0.5 * L if k == 0 else u1 - 0.5 * L
                pan("rideau_voisin", *((u0, v) if k == 0 else (v, u1)))
                pan("vitre_voisin", *((v, u1) if k == 0 else (u0, v)))
            else:
                pan("vitre_voisin", u0, u1)
        w = (a1 - a0) / 2 + 0.02
        for a in ([a0 - 0.04 - w] if "g" in volets else []) + ([a1 + 0.04] if "d" in volets else []):
            caisse(pose, "volet", M, a, a + w, 0.012, 0.042, z0 - 0.02, z1 + 0.02, 0.5, "A" if traverses else "ABT")
            for z in (z0 + 0.16, z1 - 0.26) if traverses else ():
                caisse(pose, "volet", M, a + 0.03, a + w - 0.03, 0.042, 0.064, z, z + 0.09, 0.5, "A")
    elif quoi == "garage":
        w, c = (a1 - a0) / 3, 0.07
        face("joint", a0, a1, z0, z1, -e)  # fond plein : entre deux vantaux, un regard de biais verrait l'envers des murs
        for k in ((a0, a0 + c, z0, z1, 0.06, "GBT"), (a1 - c, a1, z0, z1, 0.06, "DBT"), (a0 + c, a1 - c, z1 - c, z1, 0.06, "DGT")):
            fond("fonte", *k)
        for i in range(3):
            u0, u1 = max(a0 + c, a0 + i * w + 0.006), min(a1 - c, a0 + (i + 1) * w - 0.006)
            face("bardage", u0, u1, z0, z1 - 0.44, -e + 0.03)
            fond("fonte", u0, u1, z1 - 0.44, z1 - 0.39, 0.045, "DG")
            face("vitre_voisin", u0, u1, z1 - 0.39, z1 - c, -e + 0.02, 0.002 * (i - 1))
            if i:
                fond("joint", a0 + i * w - 0.006, a0 + i * w + 0.006, z0, z1 - c, 0.012, "DGBT")
    else:
        c = 0.07
        for k in ((a0, a0 + c, z0, z1, 0.05, "GBT"), (a1 - c, a1, z0, z1, 0.05, "DBT"), (a0 + c, a1 - c, z1 - c, z1, 0.05, "DGT")):
            fond("bois_ext", *k)
        face("bardage", a0 + c, a1 - c, z0, z1 - c, -e + 0.02)


def balustrade(pose: Pose, M: Mur, a0: float, a1: float, d: float, z: float, h: float = 0.95) -> None:
    """garde-corps en bois à planches verticales, main courante et lisse basse"""
    for z0, z1 in ((z + h - 0.07, z + h), (z + 0.08, z + 0.14)):
        caisse(pose, "bois_ext", M, a0, a1, d - 0.03, d + 0.03, z0, z1)
    n = max(2, round((a1 - a0) / 0.21))
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        caisse(pose, "bois_ext", M, a - 0.055, a + 0.055, d - 0.012, d + 0.012, z + 0.09, z + h - 0.03, sans="BT")  # bouts ouverts, cachés dans les lisses


def teinte_toit(C: list) -> str:
    """matière du toit d'un bâtiment, d'après sa couleur sur la photographie aérienne ; gris moyen, le plus courant, s'il n'y est pas"""
    x, y = (sum(p[i] for p in C) / len(C) for i in (0, 1))
    q = min(RELEVE["toits"], key=lambda q: math.hypot(q[0] - x, q[1] - y))
    return "toit_" + (q[3] if math.hypot(q[0] - x, q[1] - y) < 4 else "moyen")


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


def perce(P: list, T: list) -> list[list]:
    """retire d'un polygone convexe (abscisse, altitude) les rectangles T = (a0, a1, z0, z1) : il en reste des morceaux convexes"""
    L = [P]
    for a0, a1, z0, z1 in T:
        out = []
        for q in L:
            (u0, v0), (u1, v1) = (tuple(k(p[i] for p in q) for i in (0, 1)) for k in (min, max))
            if u1 < a0 + 1e-6 or u0 > a1 - 1e-6 or v1 < z0 + 1e-6 or v0 > z1 - 1e-6:
                out.append(q)
                continue
            g, m, d = decoupe(q, 0, [a0, a1])
            b, _, h = decoupe(m, 1, [z0, z1])
            out += [g, b, h, d]
        L = [q for q in out if len(q) > 2]
    return L


class Lot:
    """faces réunies par matière, pour ne faire qu'un morceau : lumière par sommet, sans prendre de place dans la carte de lumière"""

    def __init__(s) -> None:
        s.faces: dict[tuple, list] = {}

    def pose(s, m: str, P: list, dehors: tuple, lm: float = 0, zone: str = "X") -> None:
        """ajoute une face, orientée à l'opposé de « dehors »"""
        p = np.array(P, float)
        n = np.cross(p[1:-1] - p[0], p[2:] - p[0]).sum(0)
        if np.linalg.norm(n) > 1e-5:
            s.faces.setdefault((zone, m), []).append(P if n @ (p.mean(0) - np.array(dehors, float)) > 0 else P[::-1])

    def verse(s, zone: str) -> None:
        """donne les faces à l'objet en cours"""
        for (z, m), L in [*s.faces.items()]:
            if z == zone:
                n = np.cumsum([0] + [len(P) for P in L])
                add(z, m, [p for P in L for p in P], [tuple(range(a, b)) for a, b in zip(n, n[1:])], [t for P in L for t in trame(m, P)], False)
                del s.faces[(z, m)]


def percements(M: Mur, haut: Callable, sol: float, terre: Callable, quoi: str = "gd") -> list:
    """fenêtres régulières d'une façade dont on ne connaît pas le détail : une tous les trois mètres, à chaque étage, au-dessus du terrain"""
    out = []
    n = int((M.L - 0.9) // 2.9)
    for k in range(8):
        z0 = sol + ETAGE * k + 0.95
        for j in range(n):
            a = M.L / 2 + (j - (n - 1) / 2) * 2.9
            if min(haut(a - 0.8), haut(a + 0.8)) > z0 + 1.45 and terre(*M(a, 0, 0.6)[:2]) + 0.55 < z0:
                out.append((a - 0.46, a + 0.46, z0, z0 + 1.15, "fenetre", quoi))
    return out


def cases(P: list, M: Mur, n: int, haut: Callable, sol: Callable) -> list[list]:
    """découpe un mur pour une lumière par sommet : le pied enterré et le dessus caché par le toit restent dans leurs propres cases, sans assombrir les autres"""
    out = []
    for k, C in enumerate(decoupe(P, 0, [M.L * i / n for i in range(1, n)])):
        a0, a1 = M.L * k / n, M.L * (k + 1) / n
        g, h = [sol(*M(a, 0, 0.35)[:2]) for a in (a0, a1)], [haut(a) for a in (a0 + 1e-6, a1 - 1e-6)]
        lignes = [(g[0] + d, g[1] + d) for d in (0.04, 0.5)] + [(min(g) + 0.5 + ETAGE * i,) * 2 for i in range(1, 7)] + [(h[0] - d, h[1] - d) for d in (0.5, 0.04)]
        for z0, z1 in lignes:
            f = lambda p, z0=z0, z1=z1: p[1] - (z0 + (z1 - z0) * (p[0] - a0) / (a1 - a0))
            bas, reste = [], []
            for p, q in zip(C, C[1:] + C[:1]):
                a, b = f(p), f(q)
                (reste if a >= 0 else bas).append(p)
                if a * b < 0:
                    u = a / (a - b)
                    c = tuple(s + (t - s) * u for s, t in zip(p, q))
                    bas.append(c)
                    reste.append(c)
            out.append(bas)
            C = reste
            if len(C) < 3:
                break
        out.append(C)
    return out


def nervures(pose: Pose, pan: list, m: str, pas: float = 0.5, h: float = 0.034) -> None:
    """nervures d'un toit de tôle, dans le sens de la pente, là où l'image de la tôle les dessine (tous les 50 cm du repère)"""
    P = [V(p) for p in pan]
    n = (P[1] - P[0]).cross(P[2] - P[0]).normalized()
    n = n if n.z > 0 else -n
    U = V((-n.y, n.x, 0)).normalized()
    W = n.cross(U)
    q = [(p.dot(U), p.dot(W)) for p in P]
    o = P[0] - U * q[0][0] - W * q[0][1]
    for k in range(math.ceil((min(p[0] for p in q) + 0.05) / pas), math.floor((max(p[0] for p in q) - 0.05) / pas) + 1):
        x = k * pas
        y = sorted(a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for a, b in zip(q, q[1:] + q[:1]) if (a[0] - x) * (b[0] - x) < 0)
        if len(y) < 2:
            continue
        a, b, g, d, t = o + U * x + W * y[0], o + U * x + W * y[-1], U * 0.022, U * 0.011, n * h
        sous = tuple((a + b) / 2 - n)
        for f in ((a - g, b - g, b - d + t, a - d + t), (a + g, b + g, b + d + t, a + d + t), (a - d + t, b - d + t, b + d + t, a + d + t)):
            pose(m, [tuple(v) for v in f], sous, 0.3)
        p = a if a.z < b.z else b  # bout de la nervure, à l'égout
        pose(m, [tuple(v) for v in (p - g, p + g, p + d + t, p - d + t)], tuple((a + b) / 2), 0.3)


def maison(pose: Pose, C: list, zb: float, ze: float, zf: float, bandes: Callable, baies: Callable, faitage: str = "", forme: str = "pans", toit: str = "toit_moyen", sol: Callable | None = None, debord: float = 0.40, menu: Pose | None = None, entier: bool = False) -> list:
    """murs, ouvertures et toit d'une maison à quatre côtés.

    Args:
        C: contour, dans le sens trigonométrique. zb, ze, zf: bas des murs, égout, faîtage (ou haut de l'appentis).
        bandes: numéro du côté → [(altitude, matière), …] de bas en haut. baies: (numéro, Mur, hauteur du mur) → ouvertures.
        faitage: « x » ou « y » pour imposer sa direction ; par défaut, le long du grand côté.
        forme: « pans », « terrasse » ou « appentis » (le premier côté est alors le plus haut).
        sol: altitude du terrain ; les murs sont alors découpés en cases, pour une lumière par sommet.
        menu: où poser les menuiseries et les nervures, si ce n'est pas avec les murs ; la maison est alors vue de près, et tout y est en relief.
        entier: chaque mur reste d'un seul tenant, et « pose » reçoit ses trous (carte de lumière) ; sinon il est découpé autour des ouvertures.
    Returns:
        dessus de chaque pan de toit : quatre points, l'égout d'abord.
    """
    L = [math.dist(C[j], C[(j + 1) % 4]) for j in range(4)]
    le_long_x = lambda j: abs(C[(j + 1) % 4][0] - C[j][0]) > abs(C[(j + 1) % 4][1] - C[j][1])
    j0 = (0 if L[0] + L[2] < L[1] + L[3] else 1) if not faitage else next(j for j in (0, 1) if le_long_x(j) != (faitage == "x"))
    centre = (*(sum(p[i] for p in C) / 4 for i in (0, 1)), (zb + ze) / 2)
    for j in range(4):
        M = Mur(C[j], C[(j + 1) % 4])
        pignon = forme == "pans" and j % 2 == j0 % 2
        g, d = ((ze, ze) if forme != "appentis" else {0: (zf, zf), 1: (zf, ze), 2: (ze, ze), 3: (ze, zf)}[j])
        haut = (lambda a, l=M.L: ze + (zf - ze) * (1 - abs(2 * a / l - 1))) if pignon else (lambda a, l=M.L, g=g, d=d: g + (d - g) * a / l)
        P = [(0.0, zb), (M.L, zb), (M.L, haut(M.L)), *([(M.L / 2, zf)] if pignon else []), (0.0, haut(0))]
        B, ouv = bandes(j), baies(j, M, haut)
        creux = [bool(menu) or retrait(M, *b[:2]) for b in ouv]
        T = [b[:4] for b, k in zip(ouv, creux) if k]
        n = math.ceil(M.L / 2.6)
        for (_, m), Q in zip(B, decoupe(P, 1, [z for z, _ in B[:-1]])):
            if entier:
                bas, ht = (k(p[1] for p in Q) if Q else 0 for k in (min, max))
                pose(m, [M(a, z_) for a, z_ in Q], centre, 0.35, trous=[[M(a, z_) for a, z_ in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))] for a0, a1, z0, z1 in T if bas < z0 and z1 < ht])
                continue
            for q in cases(Q, M, n, haut, sol) if sol else [Q]:
                for t in perce(q, T) if len(q) > 2 else ():
                    pose(m, [M(a, z_) for a, z_ in t], centre, 0.35)
        for b, k in zip(ouv, creux):
            m = next(m for z, m in B if (b[2] + b[3]) / 2 < z)
            baie(menu or pose, M, *b, creux=k, bois=m == "bardage", traverses=bool(menu))
    if forme == "terrasse":
        pose("granit", [(*p, ze) for p in C], centre, 0.4)
        return [[(*p, ze) for p in C]]
    mi = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zf)
    rive, sous = ("voisin_blanc",) * 2 if toit in ("toit_blanc", "voisin_blanc") else ("toit_maison", "bardage")  # tôle pliée au bord, voliges dessous, comme sur notre toit
    if forme == "appentis":
        pans = [((*C[2], ze), (*C[3], ze), (*C[0], zf), (*C[1], zf))]
    else:
        a, b, c, d = (C[(j0 + n) % 4] for n in range(4))
        f0, f1 = mi(a, b), mi(c, d)
        pans = [((*b, ze), (*c, ze), f1, f0), ((*d, ze), (*a, ze), f0, f1)]
    dessus = []
    for p, q, r, s in pans:  # chaque pan prolonge sa pente au-delà des murs ; sa sous-face passe par leur arête haute
        vers = V((p[0] + q[0] - r[0] - s[0], p[1] + q[1] - r[1] - s[1], 0)) / 2
        pente, vers = (zf - ze) / vers.length, vers.normalized()
        le_long = (V(q) - V(p)).normalized() * debord
        bas_ = vers * debord - V((0, 0, debord * pente))
        ht = -bas_ if forme == "appentis" else V((0, 0, 0))
        dessous = [tuple(v) for v in (V(p) - le_long + bas_, V(q) + le_long + bas_, V(r) + le_long + ht, V(s) - le_long + ht)]
        h4 = [(x, y, z + 0.14) for x, y, z in dessous]
        for t in ((0, 1, 2), (0, 2, 3)):  # contour rarement rectangulaire : deux triangles plans par pan
            pose(toit, [h4[n] for n in t], (centre[0], centre[1], -99), 0.4)
            pose(sous, [dessous[n] for n in t], (centre[0], centre[1], 999), 0.2)
        for i, k in ((0, 1), (1, 2), (3, 0), *([(2, 3)] if forme == "appentis" else [])):  # égout et rives
            pose(rive, [h4[i], h4[k], dessous[k], dessous[i]], (centre[0], centre[1], h4[i][2]), 0.3)
        if menu and toit != "voisin_blanc":
            nervures(menu, h4, toit)
        dessus.append(h4)
    return dessus


def neige_toit(pose: Pose, pan: list, e: float = 0.40) -> None:
    """couche de neige sur un pan de toit, égout et rives arrondis ; le faîtage reste vif, l'autre pan y continue"""
    P = [V(p) for p in pan]
    plat, L, H = max(p.z for p in P) - min(p.z for p in P) < 0.05, (P[1] - P[0]).length, (P[3] - P[0]).length

    def anneau(d: float, h: float) -> list:
        u, v0, v1 = min(0.45, d / L), min(0.45, d / H), 1 - (min(0.45, d / H) if plat else 0)
        q = lambda a, b: (P[0] * (1 - a) + P[1] * a) * (1 - b) + (P[3] * (1 - a) + P[2] * a) * b + V((0, 0, h))
        return [tuple(q(a, b)) for a, b in ((u, v0), (1 - u, v0), (1 - u, v1), (u, v1))]

    c = sum(P, V((0, 0, 0))) / 4
    A = [anneau(d, h * e) for d, h in ((0.0, 0.0), (0.015, 0.45), (0.09, 0.80), (0.30, 1.0))]
    for a, b in zip(A, A[1:]):
        for i in (0, 1, 2, 3) if plat else (0, 1, 3):
            j = (i + 1) % 4
            pose("neige", [a[i], a[j], b[j], b[i]], (c.x, c.y, c.z - 2), 0.2)
    for t in ((0, 1, 2), (0, 2, 3)):
        pose("neige", [A[-1][n] for n in t], (c.x, c.y, -99), 0.3)
