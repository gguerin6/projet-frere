"""Maisons du voisinage : volumes simples, percés et coiffés. Servi dans la maquette (exterieur.py) et au-delà (environs.py).

Chaque face passe par « pose(matière, polygone, centre, densité) » : l'appelant l'oriente à l'opposé de « centre », la coupe et l'enregistre.
"""
import math
from collections.abc import Callable

from equipements import *

mat("voisin_blanc", nor="painted_plaster_wall", scale=1.6, col="#e9e5dc", rough=0.95, ns=0.5)
mat("voisin_ocre", nor="painted_plaster_wall", scale=1.6, col="#c7a47a", rough=0.95, ns=0.5)
mat("voisintoit2", col="#5a5551", rough=0.7)
mat("vitre_voisin", col="#2b343b", rough=0.15)
ETAGE = 2.75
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


def baie(pose: Pose, M: Mur, a0: float, a1: float, z0: float, z1: float, quoi: str = "fenetre", volets: str = "gd") -> None:
    """ouverture dessinée en saillie de quelques centimètres : fenêtre à deux vantaux, porte pleine, porte de garage"""
    c = M((a0 + a1) / 2, (z0 + z1) / 2, -1)
    face = lambda m, a, b, y, z, d: pose(m, [M(a, y, d), M(b, y, d), M(b, z, d), M(a, z, d)], c, 0.5)
    if quoi == "fenetre":
        face("bois_ext", a0 - 0.07, a1 + 0.07, z0 - 0.07, z1 + 0.07, 0.03)
        for a, b in ((a0, (a0 + a1) / 2 - 0.03), ((a0 + a1) / 2 + 0.03, a1)):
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


def balustrade(pose: Pose, M: Mur, a0: float, a1: float, d: float, z: float, h: float = 0.95) -> None:
    """garde-corps en bois à planches verticales, main courante et lisse basse"""
    for z0, z1 in ((z + h - 0.07, z + h), (z + 0.08, z + 0.14)):
        caisse(pose, "bois_ext", M, a0, a1, d - 0.03, d + 0.03, z0, z1)
    n = max(2, round((a1 - a0) / 0.21))
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        caisse(pose, "bois_ext", M, a - 0.055, a + 0.055, d - 0.012, d + 0.012, z + 0.09, z + h - 0.03, sans="BT")  # bouts ouverts, cachés dans les lisses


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


def maison(pose: Pose, C: list, zb: float, ze: float, zf: float, bandes: Callable, baies: Callable, faitage: str = "", forme: str = "pans", toit: str = "voisintoit", sol: Callable | None = None, debord: float = 0.40) -> list:
    """murs, ouvertures et toit d'une maison à quatre côtés.

    Args:
        C: contour, dans le sens trigonométrique. zb, ze, zf: bas des murs, égout, faîtage (ou haut de l'appentis).
        bandes: numéro du côté → [(altitude, matière), …] de bas en haut. baies: (numéro, Mur, hauteur du mur) → ouvertures.
        faitage: « x » ou « y » pour imposer sa direction ; par défaut, le long du grand côté.
        forme: « pans », « terrasse » ou « appentis » (le premier côté est alors le plus haut).
        sol: altitude du terrain ; les murs sont alors découpés en cases, pour une lumière par sommet.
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
        B = bandes(j)
        n = math.ceil(M.L / 2.6)
        for (_, m), Q in zip(B, decoupe(P, 1, [z for z, _ in B[:-1]])):
            for q in cases(Q, M, n, haut, sol) if sol else [Q]:
                if len(q) > 2:
                    pose(m, [M(a, z_) for a, z_ in q], centre, 0.35)
        for b in baies(j, M, haut):
            baie(pose, M, *b)
    if forme == "terrasse":
        pose("granit", [(*p, ze) for p in C], centre, 0.4)
        return [[(*p, ze) for p in C]]
    mi = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, zf)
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
            pose(toit, [dessous[n] for n in t], (centre[0], centre[1], 999), 0.2)
        for i, k in ((0, 1), (1, 2), (3, 0), *([(2, 3)] if forme == "appentis" else [])):  # égout et rives
            pose(toit, [h4[i], h4[k], dessous[k], dessous[i]], (centre[0], centre[1], h4[i][2]), 0.3)
        dessus.append(h4)
    return dessus


def neige_toit(pose: Pose, pan: list, e: float = 0.40) -> None:
    """couche de neige sur un pan de toit"""
    h = [(x, y, z + e) for x, y, z in pan]
    c = tuple(sum(p[i] for p in pan) / len(pan) for i in (0, 1))
    for t in ((0, 1, 2), (0, 2, 3)):
        pose("neige", [h[n] for n in t], (*c, -99), 0.3)
    for p, q, r, s in zip(pan, pan[1:] + pan[:1], h[1:] + h[:1], h):
        pose("neige", [p, q, r, s], (*c, (p[2] + q[2]) / 2), 0.2)
