"""Voiture compacte générique, sans marque, construite par surfaces : caisse à pli de ceinture, capot, pavillon et vitrages distincts, passages de
roue creusés, optiques, calandre et jantes. Seule la moitié droite est décrite ; l'autre est son symétrique.

Repère local : avant vers +x, origine au sol sous le milieu de la voiture ; cotes de base 4,40 x 1,82 x 1,56 m, mises à l'échelle du gabarit demandé.
"""
from equipements import *
from mathutils.bvhtree import BVHTree  # après equipements : mathutils n'existe qu'une fois bpy chargé
from scipy.interpolate import PchipInterpolator

XR, RR, YR = 1.32, 0.332, 0.785  # demi-empattement, rayon du pneu, demi-voie
RA, LV = 0.372, 0.032  # rayon du passage de roue et largeur de sa protection
X1 = 1.75  # au-delà, les extrémités s'arrondissent
_c = lambda x, y: PchipInterpolator(x, y, extrapolate=True)
_EPAULE = _c([-2.2, -1.9, -1.2, 0, 0.95, 1.5, 1.9, 2.2], [0.985, 1.012, 1.008, 0.975, 0.945, 0.905, 0.845, 0.77])  # hauteur de l'épaule
_HAUT = _c([0, 0.012, 0.05, 0.10, 0.141], [0.842, 0.864, 0.886, 0.901, 0.909])  # demi-largeur sous l'épaule, au-dessus du pli
_BAS = _c([-0.3, 0, 0.08, 0.25, 0.5, 0.8, 1], [0.76, 0.825, 0.864, 0.890, 0.902, 0.901, 0.896])  # demi-largeur sous le pli
_NEZ = _c([0.20, 0.26, 0.33, 0.45, 0.58, 0.66, 0.72, 0.77], [2.05, 2.12, 2.17, 2.20, 2.195, 2.18, 2.145, 2.08])
_POUPE = _c([0.20, 0.28, 0.36, 0.46, 0.55, 0.62, 0.80, 0.90, 0.96, 1.0], [2.05, 2.13, 2.18, 2.20, 2.195, 2.172, 2.168, 2.155, 2.13, 2.08])
_BOMBE = _c([-2.2, -1.2, 0.7, 1.1, 1.6, 2.0, 2.2], [0.0, 0.0, 0.0, 0.034, 0.046, 0.034, 0.0])  # bombé du capot
_YB = _c([-2.1, -1.9, -1.2, 0, 0.7, 1.05], [0.68, 0.725, 0.785, 0.797, 0.778, 0.735])  # pied et haut des vitres latérales
_YT = _c([-1.9, -1.7, -1.0, -0.5, 0.0, 0.25], [0.53, 0.555, 0.60, 0.605, 0.592, 0.565])
_ZT = _c([-1.9, -1.7, -1.0, -0.5, 0.0, 0.25], [1.425, 1.452, 1.492, 1.497, 1.485, 1.462])
_ZC = _c([-1.9, -1.4, -0.7, -0.2, 0.36], [1.488, 1.532, 1.556, 1.549, 1.512])  # axe du pavillon
_AUTO: dict = {}
_PEAU: list = []  # tôle de la moitié droite, pour y poser joints et plaques


def _rangs(x: float, roue: bool = False) -> list:
    """altitudes d'une colonne de la caisse : bas, haut de la protection, pli de la ceinture, épaule"""
    zs, a = float(_EPAULE(x)), abs(abs(x) - XR)
    zc = zs - 0.150
    z0, z1 = 0.205 + 0.03 * min(1, max(0, (abs(x) - XR) / 0.7)), 0.315 if abs(x) < XR else 0.395
    if a < RA + LV:
        z1 = max(z1, RR + math.sqrt((RA + LV) ** 2 - a * a))
    if roue:
        z0 = RR + math.sqrt(max(0, RA * RA - a * a))
    return [*np.linspace(z0, max(z1, z0 + 0.012), 3), *np.linspace(max(z1, z0 + 0.012), zc, 8)[1:], *np.linspace(zc + 0.009, zs, 6)]


def _demi(x: float, z: float) -> float:
    """demi-largeur de la caisse"""
    zs = float(_EPAULE(x))
    d = zs - z
    w = float(_HAUT(max(0, d))) if d < 0.1455 else float(_BAS((z - 0.205) / (zs - 0.150 - 0.205)))
    r = math.hypot(abs(x) - XR, z - RR)
    return w + 0.013 * math.exp(-(((r - RA) / 0.075) ** 2)) * min(1, max(0, d / 0.12))


def _bout(s: int, phi: float, j: int) -> tuple:
    """point d'une extrémité arrondie : s = 1 avant, -1 arrière ; phi de 0 (flanc) à 1 (axe) ; j = rang"""
    xn = float((_NEZ if s > 0 else _POUPE)(_rangs(s * 2.2)[j]))
    x = s * (X1 + (xn - X1) * math.sin(phi * pi / 2) ** (2 / 2.7))
    z = _rangs(x)[j]
    return x, _demi(x, z) * max(0.0, math.cos(phi * pi / 2)) ** (2 / 2.7), z


def _grille(P: list) -> tuple:
    """maillage d'un tableau de points [colonne][rang]"""
    n, m = len(P), len(P[0])
    return [tuple(p) for c in P for p in c], [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]


def _oriente(vs: list, fs: list, dehors) -> list:
    """retourne les faces qui ne regardent pas dans la direction donnée par dehors(centre de la face)"""
    P, out = np.asarray(vs, float), []
    for f in fs:
        p = P[list(f)]
        a, b = (p[2] - p[0], p[3] - p[1]) if len(f) == 4 else (p[1] - p[0], p[2] - p[0])
        n = np.cross(a, b)
        if np.dot(n, n) > 1e-16:
            out.append(tuple(f) if np.dot(n, dehors(p.mean(0))) > 0 else tuple(f)[::-1])
    return out


def _soude(L: list) -> tuple:
    """assemble des maillages en confondant les sommets communs"""
    vs, fs, k = [], [], {}
    for V_, F_ in L:
        ix = [k.setdefault(tuple(round(float(q), 4) for q in p), len(k)) for p in V_]
        for f in F_:
            g = [ix[i] for i in f]
            g = [a for a, b in zip(g, g[1:] + g[:1]) if a != b]
            if len(g) > 2:
                fs.append(tuple(g))
    return np.array(list(k)), fs


def _perce(V_: list, F_: list, contour: list) -> tuple:
    """retire d'une tôle ce que l'on voit de l'avant dans le contour [(y, z)] : chaque triangle est recoupé, le bord du trou est net"""
    from shapely.geometry import Polygon

    T, vs, fs = Polygon(contour), [tuple(map(float, p)) for p in V_], []
    for f in F_:
        if max(vs[i][0] for i in f) < 1.6 or not Polygon([vs[i][1:] for i in f]).buffer(0).intersects(T):
            fs.append(tuple(f))
            continue
        for k in range(1, len(f) - 1):
            p = np.array([vs[f[0]], vs[f[k]], vs[f[k + 1]]])
            q = Polygon(p[:, 1:])
            if q.area < 1e-9:
                continue
            A = np.linalg.solve(np.c_[p[:, 1:], np.ones(3)], p[:, 0])  # x = a y + b z + c
            d, sens = q.difference(T), np.cross(p[1] - p[0], p[2] - p[0])[0]
            for g in getattr(d, "geoms", [d]):
                if g.geom_type != "Polygon" or g.area < 1e-8:
                    continue
                L = [(float(A @ (y, z, 1)), y, z) for y, z in list(g.exterior.coords)[:-1]]
                L = L if g.exterior.is_ccw == (sens > 0) else L[::-1]
                fs.append(tuple(range(len(vs), len(vs) + len(L))))
                vs += L
    return vs, fs


def _tube(pts: list, r: float, seg: int = 5) -> tuple:
    P, vs, up = [V(p) for p in pts], [], None
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = up if up is not None else (V((0, 0, 1)) if abs(t.z) < 0.9 else V((1, 0, 0)))
        up = (a - t * a.dot(t)).normalized()
        b = t.cross(up)
        vs += [tuple(p + (up * math.cos(2 * pi * k / seg) + b * math.sin(2 * pi * k / seg)) * r) for k in range(seg)]
    return vs, [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(P) - 1) for k in range(seg)]


def _carrosserie() -> dict:
    """moitié droite et son symétrique, par matière : {matière: (sommets, faces)}"""
    if _AUTO:
        return _AUTO
    M: dict = {}
    coeur = lambda c: c - np.array([min(1.4, max(-1.4, c[0])), 0, 0.62])
    pose = lambda m, V_, F_, d=coeur: M.setdefault(m, []).append((V_, _oriente(V_, F_, d)))
    tube = lambda m, *a: M.setdefault(m, []).append(_tube(*a))  # déjà orienté vers l'extérieur
    # flancs : colonnes de part et d'autre des roues, puis au-dessus d'elles
    q = [XR - RA - LV, XR - RA - LV / 2, XR - RA]
    r = [XR + RA, XR + RA + LV / 2, XR + RA + LV, X1]
    arc_ = [XR + RA * math.cos(pi * i / 16) for i in range(16, -1, -1)]
    portes_ = [*(-a for a in q[::-1]), *np.linspace(-q[0], q[0], 17)[1:-1], *q]
    suites = [([-a for a in r[::-1]], False), ([-a for a in arc_[::-1]], True), (portes_, False), (arc_, True), (r, False)]
    grilles = [[[(x, _demi(x, z), z) for z in _rangs(x, roue)] for x in xs] for xs, roue in suites]
    phis = [0, 0.05, 0.11, 0.18, 0.26, 0.35, 0.45, 0.56, 0.67, 0.78, 0.89, 1.0]
    n = len(_rangs(0))
    ar, av = ([[_bout(s, p, j) for j in range(n)] for p in phis] for s in (-1, 1))
    for g in [ar, *grilles, av]:
        pose("noirmat", *_grille([c[:3] for c in g]))
        pose("caisse", *_grille([c[2:] for c in g]))
    arbre = BVHTree.FromPolygons(*_soude([(V_, F_) for L in M.values() for V_, F_ in L]))
    # capot et dessus de caisse, sous le pavillon
    tour_ = [c[-1] for c in ar[::-1]] + [c[-1] for g in grilles for c in g] + [c[-1] for c in av]
    V_, F_ = _grille([[(x, y * k, z + float(_BOMBE(x)) * (1 - k * k)) for k in np.linspace(1, 0, 9)] for x, y, z in tour_])
    if FIN:  # sous les vitres claires des images, une garniture sombre remplace la tôle, 6 cm plus bas
        dedans_ = [f_ for f_ in F_ if -1.05 < np.mean([V_[i][0] for i in f_]) < 0.96 and np.mean([V_[i][1] for i in f_]) < 0.76]
        pose("noirmat", [(x, y, z - 0.060) for x, y, z in V_], dedans_, lambda c: np.array([0, 0, 1.0]))
        F_ = [f_ for f_ in F_ if f_ not in set(dedans_)]
    pose("caisse", V_, F_, lambda c: np.array([0, 0, 1.0]))
    pont = lambda x, k: float(_EPAULE(x) + _BOMBE(x) * (1 - k * k))
    # pavillon : pare-brise, côté, lunette, toit
    dev, der = (lambda t: 1.00 - 0.80 * t), (lambda t: -2.03 + 0.29 * t)
    cote = lambda x, t, e=0.0: (x, float(_YB(x)) * (1 - t) + float(_YT(min(0.2, max(-1.74, x)))) * t + 0.020 * math.sin(pi * t) + e, (float(_EPAULE(x)) - 0.006) * (1 - t) + float(_ZT(min(0.2, max(-1.74, x)))) * t)

    def vitre(av_: bool, u: float, t: float, e: float = 0.0) -> tuple:
        b = V((1.17 - 0.17 * u * u, cote(1.0, 0)[1] * u, pont(1.1, u) - 0.012)) if av_ else V((-2.115 + 0.085 * u * u, cote(-2.03, 0)[1] * u, float(_EPAULE(-2.05)) - 0.006))
        h = V((0.36 - 0.16 * u * u, cote(0.2, 1)[1] * u, 1.512 + (cote(0.2, 1)[2] - 1.512) * u * u)) if av_ else V((-1.86 + 0.12 * u * u, cote(-1.74, 1)[1] * u, 1.492 + (cote(-1.74, 1)[2] - 1.492) * u * u))
        d = V((0.55, 0, 0.83)) if av_ else V((-0.86, 0, 0.5))
        return tuple(b.lerp(h, t) + d * (0.022 * math.sin(pi * t) + e))

    T_ = [0, 0.25, 0.5, 0.75, 0.94, 1.0]
    dx = lambda t: -1.77 + 0.30 * t  # limite entre le dernier vitrage et le montant arrière, de la couleur de la caisse
    G_ = [[cote(dev(t) + (dx(t) - dev(t)) * u, t) for t in T_] for u in np.linspace(0, 1, 15)]
    if FIN:  # images calculées : la vitre avant est claire, son fond noir n'en garde que le cadre
        a_, b_ = (lambda t: dev(t) - 0.10 + 0.02 * t), (lambda t: -0.105)
        t0, t1 = T_[0], T_[4]
        bande_ = lambda u, v, p, q, n_, m_: pose("laquenoire", *_grille([[cote(u(t) + (v(t) - u(t)) * i / n_, t) for t in np.linspace(p, q, m_ + 1)] for i in range(n_ + 1)]))
        bande_(dev, a_, t0, t1, 1, 6)
        bande_(b_, dx, t0, t1, 10, 6)
        bande_(a_, b_, t0, 0.07, 6, 1)
        bande_(a_, b_, 0.92, t1, 6, 1)
    else:
        pose("laquenoire", *_grille([c[:5] for c in G_]))
    pose("caisse", *_grille([c[4:] for c in G_]))
    pose("caisse", *_grille([[cote(dx(t) + (der(t) - dx(t)) * u, t) for t in T_] for u in np.linspace(0, 1, 4)]))
    for av_, x_ in ((True, dev), (False, der)):  # montants : la vitre du côté et celle du bout suivent deux courbes, une bande de tôle un peu bombée ferme l'écart
        ligne_ = [(V(cote(x_(t), t)), V(vitre(av_, 1, t))) for t in T_]
        pose("caisse", *_grille([[tuple(a.lerp(b, u) + V((0.4 if av_ else -0.4, 0.9, 0.2)) * (0.020 * u * (1 - u) * (b - a).length / 0.042)) for a, b in ligne_] for u in (0, 0.35, 0.7, 1)]))
    for av_ in (True, False):
        for p, q, n_, V_ in ((0.93, 1.0, 1, T_), (0.0, 0.93, 8, (0, 0.05)), (0.0, 0.93, 8, (0.93, 1.0))) if FIN and av_ else ((0, 1, 8, T_),):  # pare-brise clair dans les images : il reste son bord noir
            pose("laquenoire", *_grille([[vitre(av_, u, t) for t in V_] for u in np.linspace(p, q, n_ + 1)]))
        pose("vitreclaire" if FIN and av_ else "vitreauto", *_grille([[vitre(av_, u, t, 0.003) for t in np.linspace(0.05 if av_ else 0.10, 0.93 if av_ else 0.90, 7)] for u in np.linspace(0, 0.93 if av_ else 0.88, 9)]))
    for k_, (a, b) in enumerate(((lambda t: dev(t) - 0.10 + 0.02 * t, lambda t: -0.105), (lambda t: -0.165, lambda t: -1.02 + 0.05 * t), (lambda t: -1.085 + 0.05 * t, lambda t: dx(t) + 0.035))):
        pose("vitreclaire" if FIN and k_ == 0 else "vitreauto", *_grille([[cote(a(t) + (b(t) - a(t)) * u, t, 0.003) for t in np.linspace(0.07, 0.92, 6)] for u in np.linspace(0, 1, 7)]))
    tube("inox", [cote(x, 0.035, 0.004) for x in np.linspace(0.92, -1.72, 16)], 0.0055)
    K, bord = np.linspace(0, 1, 9), lambda x: float(_YT(x))
    toit = [[(x := (0.36 - 0.16 * k * k) + ((-1.86 + 0.12 * k * k) - (0.36 - 0.16 * k * k)) * u, k * (cote(0.2, 1)[1] if u == 0 else cote(-1.74, 1)[1] if u == 1 else bord(x)), float(_ZC(x)) - (float(_ZC(x)) - float(_ZT(min(0.2, max(-1.74, x))))) * k**2.4) for k in K] for u in np.linspace(0, 1, 15)]
    toit[0], toit[-1] = [vitre(True, k, 1) for k in K], [vitre(False, k, 1) for k in K]
    pose("caisse", *_grille(toit))
    pose("caisse", *_grille([[(p[0], p[1], p[2]), (p[0] - 0.085 * (1 - 0.35 * k * k), p[1] * 0.985, p[2] - 0.004)] for k, p in zip(K, toit[-1])]), lambda c: np.array([0, 0, 1.0]))  # becquet
    pose("laquenoire", *_grille([[(p[0] - 0.085 * (1 - 0.35 * k * k), p[1] * 0.985, p[2] - 0.004), (p[0] - 0.01, p[1], p[2] - 0.028)] for k, p in zip(K, toit[-1])]), lambda c: np.array([-0.3, 0, -1.0]))
    tube("noirmat", [(x, bord(x) - 0.035, float(_ZT(x)) + (0.052 if -1.35 < x < -0.05 else 0.012)) for x in (0.06, 0.0, -0.10, -0.5, -0.9, -1.30, -1.40, -1.48)], 0.011, 7)  # barre de toit

    def projete(m: str, C_: list, axe: int, n_: int, m_: int, e: float, s: int = 1) -> None:
        """quadrilatère de coins C_ posé sur la caisse, décollé de e ; axe 0 : vu de l'avant ou de l'arrière, coins (y, z) ; axe 1 : vu de côté, coins (x, z)"""
        g = []
        for u in np.linspace(0, 1, n_ + 1):
            col = []
            for t in np.linspace(0, 1, m_ + 1):
                a, b = ((C_[0][i] * (1 - u) + C_[1][i] * u) * (1 - t) + (C_[3][i] * (1 - u) + C_[2][i] * u) * t for i in (0, 1))
                o, d = (V((3.0 * s, max(a, 0.0005), b)), V((-s, 0, 0))) if axe == 0 else (V((a, 2.0, b)), V((0, -1, 0)))
                p, nn, _, _ = arbre.ray_cast(o, d)
                if p is None:
                    p, nn = arbre.find_nearest(V((2.2 * s, a, b)) if axe == 0 else V((a, 0.9, b)))[:2]
                nn = nn if nn.dot(d) < 0 else -nn
                p = p + nn * e
                col.append((p[0], 0.0 if axe == 0 and a < 1e-6 else p[1], p[2]))
            g.append(col)
        pose(m, *_grille(g))

    # avant : optiques, calandre, prise d'air, plaque
    phare = [(0.36, 0.628), (0.815, 0.655), (0.80, 0.755), (0.38, 0.715)]
    nez = lambda y, z: arbre.ray_cast(V((3.0, y, z)), V((-1, 0, 0)))[0][0]  # abscisse de la caisse, vue de l'avant
    M["caisse"] = [_perce(V_, F_, phare) for V_, F_ in M["caisse"]]  # la tôle est ouverte au droit du phare : son logement est creux, pas dessiné
    tour_ph = [tuple(np.add(np.multiply(a, 1 - u), np.multiply(b, u))) for a, b in zip(phare, phare[1:] + phare[:1]) for u in np.arange(8) / 8]
    fond_ = lambda y, z: nez(y, z) - 0.062 + 0.030 * (y - 0.36) / 0.45
    pose("laquenoire", *_grille([[(nez(y, z), y, z), (nez(y, z) - 0.012, y, z), (fond_(y, z), 0.585 + (y - 0.585) * 0.96, 0.688 + (z - 0.688) * 0.90)] for y, z in [*tour_ph, tour_ph[0]]]), lambda c: np.array([0, 0.585 - c[1], (0.688 - c[2]) * 6]))
    pose("laquenoire", *_grille([[(fond_(y, z) + 0.001, y, z) for v in (0, 0.5, 1) for y, z in [tuple(np.add(np.multiply(a, 1 - v), np.multiply(b, v)))]] for u in np.linspace(0, 1, 11) for a, b in [(np.add(np.multiply(phare[0], 1 - u), np.multiply(phare[1], u)), np.add(np.multiply(phare[3], 1 - u), np.multiply(phare[2], u)))]]), lambda c: np.array([1.0, 0, 0]))
    for y, z, q in ((0.452, 0.682, 0.031), (0.548, 0.690, 0.031), (0.645, 0.699, 0.030)):  # trois paraboles et leur lentille
        x = fond_(y, z)
        for m, prof in (("chrome", [(1.0, 0.038), (0.93, 0.037), (0.80, 0.022), (0.58, 0.010), (0.30, 0.004)]), ("optique", [(0.52, 0.010), (0.50, 0.022), (0.40, 0.030), (0.22, 0.034), (0.0, 0.035)])):
            pose(m, *_grille([[(x + d, y + q * r_ * math.cos(a), z + q * r_ * math.sin(a)) for r_, d in prof] for a in np.linspace(0, 2 * pi, 21)]), lambda c: np.array([1.0, 0, 0]))
    pose("blanc", *_grille([[(nez(y, z) - e, y, z) for z, e in ((zb + 0.004, 0.010), (zb + 0.013, 0.013), (zb + 0.015, 0.030))] for y in np.linspace(0.375, 0.795, 15) for zb in [0.628 + (y - 0.36) * 0.0594]]), lambda c: np.array([1.0, 0, 0.4]))  # feu de jour, au bas du phare
    projete("noirmat", [(0, 0.585), (0.345, 0.600), (0.355, 0.700), (0, 0.700)], 0, 8, 4, 0.0025)
    for z_ in (0.612, 0.642, 0.672):
        projete("laquenoire", [(0, z_), (0.345, z_ + 0.006), (0.345, z_ + 0.018), (0, z_ + 0.012)], 0, 8, 1, 0.0095)
    projete("inox", [(0, 0.702), (0.36, 0.704), (0.36, 0.712), (0, 0.711)], 0, 8, 1, 0.0060)
    projete("noirmat", [(0, 0.425), (0.50, 0.425), (0.44, 0.520), (0, 0.520)], 0, 9, 3, 0.0025)
    projete("noirmat", [(0.60, 0.415), (0.79, 0.430), (0.775, 0.520), (0.615, 0.515)], 0, 5, 3, 0.0025)
    projete("optique", [(0.655, 0.445), (0.735, 0.452), (0.732, 0.495), (0.655, 0.490)], 0, 3, 2, 0.0055)
    # arrière : feux, hayon, diffuseur
    projete("feuauto", [(0.40, 0.790), (0.800, 0.775), (0.785, 0.905), (0.40, 0.890)], 0, 10, 4, 0.0040, -1)
    projete("laquenoire", [(0.43, 0.806), (0.775, 0.792), (0.768, 0.818), (0.43, 0.828)], 0, 9, 1, 0.0065, -1)
    q = [(0.40, 0.790), (0.800, 0.775), (0.785, 0.905), (0.40, 0.890)]
    tube("joint", [tuple(arbre.ray_cast(V((-3.0, y, z)), V((1, 0, 0)))[0]) for a, b in zip(q, q[1:] + q[:1]) for u in np.arange(6) / 6 for y, z in [np.add(np.multiply(a, 1 - u), np.multiply(b, u))]], 0.0036, 4)  # jeu autour du feu
    projete("laquenoire", [(0, 0.822), (0.405, 0.818), (0.405, 0.852), (0, 0.852)], 0, 8, 1, 0.0050, -1)
    projete("noirmat", [(0, 0.400), (0.62, 0.400), (0.56, 0.500), (0, 0.500)], 0, 8, 2, 0.0025, -1)
    projete("feuauto", [(0.64, 0.455), (0.77, 0.462), (0.768, 0.482), (0.64, 0.476)], 0, 4, 1, 0.0050, -1)
    # joints d'ouvrants : portières, capot, hayon
    peau = BVHTree.FromPolygons(*_soude(M["caisse"] + M["noirmat"]))  # les joints suivent le maillage, pas la courbe exacte : ils plongeraient sous les facettes

    def pose_joint(m: str, pts: list, r_: float, dessus_: bool = False) -> None:
        L_ = [V(p) for p in pts]
        L_ = [a.lerp(b, i / k) for a, b in zip(L_, L_[1:]) for k in [max(1, math.ceil((b - a).length / 0.02))] for i in range(k)] + [L_[-1]]
        o = [peau.ray_cast(V((p.x, p.y, 2.0)), V((0, 0, -1)))[0] if dessus_ else peau.ray_cast(V((p.x, 2.0, p.z)), V((0, -1, 0)))[0] for p in L_]
        tube(m, [tuple(p) for p in o if p is not None], r_, 4)

    flanc = lambda x, z: (x, 0, z)
    contour = [(XR * -1 + 0.47 * math.cos(a), RR + 0.47 * math.sin(a)) for a in np.linspace(0.95, 0.12, 7)]
    for pts in ([(0.86, 0.925), (0.855, 0.62), (0.825, 0.36), (0.79, 0.262), (-0.135, 0.262)], [(-0.135, 0.955), (-0.135, 0.262)], [(-0.985, 0.985), (-1.0, 0.86), *contour, (-0.80, 0.262), (-0.135, 0.262)]):
        pose_joint("joint", [flanc(*p) for p in pts], 0.0030)
    pose_joint("joint", [flanc(-1.47 + 0.072 * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), 0.865 + 0.066 * math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a))) for a in np.linspace(0, 2 * pi, 25)], 0.0016)  # trappe à carburant, fermée
    pose_joint("joint", [(1.02, 0.775, 0), (1.35, 0.765, 0), (1.65, 0.735, 0), (1.85, 0.665, 0), (1.97, 0.50, 0), (2.03, 0.28, 0), (2.05, 0.0, 0)], 0.0030, True)
    # essuie-glaces : pivots aux deux bouts du pare-brise, balais couchés vers le milieu
    tube("noirmat", [vitre(True, u, 0.060 + 0.055 * (0.90 - u), 0.010) for u in np.linspace(0.90, 0.06, 9)], 0.0055, 5)
    tube("noirmat", [vitre(True, u, t, e) for u, t, e in ((0.93, 0.015, 0.006), (0.90, 0.020, 0.020), (0.70, 0.050, 0.024), (0.48, 0.083, 0.018))], 0.0075, 5)
    # passages de roue, dessous
    for s in (-1, 1):
        a_ = [(s * XR + (RA + 0.006) * math.cos(a), RR + (RA + 0.006) * math.sin(a)) for a in np.linspace(-0.25, pi + 0.25, 19)]
        ax = np.array([s * XR, 0, RR])
        pose("noirmat", *_grille([[(x, y, z) for y in (0.50, 0.70, 0.888)] for x, z in a_]), lambda c, ax=ax: (ax - c) * np.array([1, 0, 1]))
        pose("noirmat", [(x, 0.50, z) for x, z in a_], [(0, i, i + 1) for i in range(1, 18)], lambda c: np.array([0, 1.0, 0]))
    pose("noirmat", *_grille([[(x, y * (1 if abs(x) < 1.6 else 0.72), 0.212) for y in (0, 0.42, 0.80)] for x in (-1.92, -1.78, -1.5, -0.9, 0, 0.9, 1.5, 1.78, 1.92)]), lambda c: np.array([0, 0, -1.0]))
    for x0, x1, y_, z0, z1 in ((-1.85, 1.85, 0.49, 0.225, 0.86), (-1.60, -0.85 if FIN else 0.12, 0.48, 0.86, 1.36)):  # volume sombre derrière les jeux entre panneaux
        c_ = np.array([(x0 + x1) / 2, 0, (z0 + z1) / 2])
        pose("noirmat", [(x, y, z) for x in (x0, x1) for y in (0, y_) for z in (z0, z1)], [(2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5), (0, 1, 3, 2), (4, 5, 7, 6)], lambda c, c_=c_: (c - c_) * np.array([1 / (x1 - x0), 1 / y_, 1 / (z1 - z0)]))
    _PEAU.append(peau)
    for m, L in M.items():
        V_, F_ = _soude(L + [([(x, -y, z) for x, y, z in P], [f[::-1] for f in F2]) for P, F2 in L])
        _AUTO[m] = (V_, F_)
    return _AUTO


def _roue() -> list:
    """roue droite, centrée sur l'origine, axe y, face visible vers +y : [(matière, sommets, faces)]"""
    def tour(prof: list, seg: int, dehors) -> tuple:
        P = [[(r * math.cos(2 * pi * k / seg), y, r * math.sin(2 * pi * k / seg)) for y, r in prof] for k in range(seg)]
        n, m = seg, len(prof)
        vs = [p for c in P for p in c]
        return vs, _oriente(vs, [(i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + j + 1, i * m + j + 1) for i in range(n) for j in range(m - 1)], dehors)

    ame = lambda c: c - np.array([c[0], 0, c[2]]) / max(1e-6, math.hypot(c[0], c[2])) * 0.285
    axe = lambda c: -np.array([c[0], 0, c[2]])
    face = lambda c: np.array([0, 1.0, 0])
    L = [("caoutchouc", *tour([(-0.100, 0.232), (-0.110, 0.262), (-0.107, 0.300), (-0.090, 0.323), (-0.045, RR), (-0.043, 0.325), (-0.036, 0.325), (-0.034, RR), (0.034, RR), (0.036, 0.325), (0.043, 0.325), (0.045, RR), (0.090, 0.323), (0.107, 0.300), (0.110, 0.262), (0.100, 0.232)], 40, ame))]
    L.append(("jante", *tour([(0.100, 0.233), (0.104, 0.226), (0.099, 0.219)], 40, lambda c: np.array([0, 1.0, 0]) - np.array([c[0], 0, c[2]]) * 0.5)))
    L.append(("noirmat", *tour([(0.099, 0.219), (0.030, 0.205), (-0.030, 0.200)], 40, axe)))
    L.append(("noirmat", *tour([(-0.030, 0.201), (-0.030, 0.10), (-0.030, 0.001)], 40, face)))
    L.append(("noirmat", *tour([(-0.100, 0.233), (-0.034, 0.201)], 40, axe)))  # dos de la roue, vu sous la voiture
    L.append(("noirmat", *tour([(-0.034, 0.201), (-0.060, 0.10), (-0.060, 0.001)], 40, lambda c: np.array([0, -1.0, 0]))))
    L.append(("acier", *tour([(-0.012, 0.150), (-0.010, 0.147), (-0.010, 0.080), (0.010, 0.074), (0.010, 0.001)], 32, face)))
    for i in range(5):
        for d in (-0.15, 0.15):  # cinq branches doubles
            a = 2 * pi * i / 5 + pi / 2
            p, q = (0.045, d * 0.16), (0.2215, d * 0.62)
            t = np.array([q[0] - p[0], q[1] - p[1]])
            nn = np.array([-t[1], t[0]]) / np.hypot(*t)
            C_ = [(*(np.array(p) - nn * 0.017), 0.080), (*(np.array(q) - nn * 0.012), 0.097), (*(np.array(q) + nn * 0.012), 0.097), (*(np.array(p) + nn * 0.017), 0.080)]
            R_ = lambda u, v, y: (u * math.cos(a) - v * math.sin(a), y, u * math.sin(a) + v * math.cos(a))
            vs = [R_(u, v, y) for u, v, y in C_] + [R_(u, v * 1.0, y - 0.030) for u, v, y in C_]
            L.append(("jante", vs, plein(vs, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)])))
    L.append(("jante", *tour([(0.060, 0.060), (0.083, 0.055), (0.086, 0.036), (0.081, 0.032), (0.081, 0.001)], 24, lambda c: np.array([0, 1.0, 0]) + np.array([c[0], 0, c[2]]))))
    return L


def _housse() -> tuple:
    """housse simulée une fois pour toutes (textile.py) : toile un peu plus grande que la voiture, tenue au bas de caisse par son élastique, qui retombe sur le capot, le toit
    et les rétroviseurs. Rend (sommets, faces, couture du toit, ourlet), en indices de sommets"""
    import textile
    from scipy.spatial import ConvexHull

    a, b, c, bas = 88, 36, 22, 0.285  # mailles de 5 cm : longueur, largeur, hauteur des côtés ; altitude de l'ourlet
    ix: dict = {}
    pt = lambda i, j, k: ix.setdefault((i, j, k), len(ix))  # couvercle de boîte : i, j sur le dessus, k rangs vers le bas
    tour = [(i, 0) for i in range(a)] + [(a, j) for j in range(b)] + [(i, b) for i in range(a, 0, -1)] + [(0, j) for j in range(b, 0, -1)]
    F_ = [tuple(pt(*q) for q in ((i, j, 0), (i + 1, j, 0), (i + 1, j + 1, 0), (i, j + 1, 0))) for i in range(a) for j in range(b)]
    F_ += [tuple(pt(*q) for q in ((*p, k + 1), (*q_, k + 1), (*q_, k), (*p, k))) for p, q_ in zip(tour, tour[1:] + tour[:1]) for k in range(c)]
    couture, ourlet = [pt(*p, 0) for p in tour], [pt(*p, c) for p in tour]
    cle = textile.cle("housse", a, b, c, bas, "v1", 46, 0.030)
    Q = textile.lit(cle)
    if Q is None:
        C_ = _carrosserie()
        V_ = np.concatenate([C_[m][0] for m in ("caisse", "laquenoire", "noirmat")])
        retro = np.concatenate([np.array(textile.boite_ronde(0.13, 0.20, 0.14, 0.045)[0]) + (0.76, s * 0.985, 0.975) for s in (-1, 1)])
        nu = np.concatenate([V_[V_[:, 2] > 0.21], retro])
        env = ConvexHull(nu)
        enveloppe = BVHTree.FromPolygons(nu.tolist(), env.simplices.tolist())
        # la boîte est rabattue sur l'enveloppe, vers l'axe de la voiture : la toile part tendue, sans toucher la tôle
        G = np.array(sorted(ix, key=ix.get), float)
        bord = np.maximum(np.abs(G[:, 0] / a * 2 - 1), np.abs(G[:, 1] / b * 2 - 1))
        P = np.c_[(G[:, 0] / a * 2 - 1) * 2.25, (G[:, 1] / b * 2 - 1) * 1.02, np.where(G[:, 2] > 0, 1.30 - (1.30 - bas) * G[:, 2] / c, 1.30 + 0.30 * np.sqrt(np.clip(1 - bord**2, 0, 1)))]
        ame = np.c_[np.clip(P[:, 0], -1.55, 1.45), np.zeros(len(P)), np.where(G[:, 2] > 0, P[:, 2] * 0.55 + 0.30, 0.95)]
        ame[:, 2] = np.minimum(ame[:, 2], 0.95)
        D_ = []
        for p, o in zip(P, ame):
            d = V(p - o).normalized()
            q = enveloppe.ray_cast(V(o) + d * 4, -d)[0] or V(p)
            D_.append(q + d * 0.012)
        P = np.array(D_)
        o_ = np.array(ourlet)
        n = np.arange(len(o_))
        P[o_, 2] = bas + 0.012 * np.sin(n * 0.9) + 0.008 * np.sin(n * 2.3)
        P[o_, :2] *= 0.985
        with textile.Atelier() as A:
            for m in ("caisse", "laquenoire"):
                A.obstacle(C_[m][0], C_[m][1], 0.006, 12)
            pr, fr = textile.boite_ronde(0.13, 0.20, 0.14, 0.045)
            for s in (-1, 1):
                A.obstacle(np.array(pr) + (0.76, s * 0.985, 0.975), fr, 0.006, 12)
            Q = A.simule(P, F_, 46, 12, 0.6, 0.35, -0.030, 5, 2, 1.0, 6, ecart=0.008, frott=12, fixe=ourlet)
        Q = textile.range_(cle, Q)
    return Q, F_, couture, ourlet


@gen
def voiture(zone, cx, cy, z, rz, L=4.40, l=1.82, h=1.56, m="auto1", devers=0.0, plies=False, housse=""):
    """voiture de gabarit L x l x h hors rétroviseurs, avant vers +x local tourné de rz ; devers = pente du sol en travers, en radians,
    positive si le côté gauche est plus haut ; plies = rétroviseurs rabattus ; housse = matière de la toile qui la couvre : seuls le dessous et les roues restent alors construits"""
    k = np.array([L / 4.40, l / 1.82, h / 1.56])
    pose = lambda P: xf(np.asarray(P, float) * k, (cx, cy, z), rz, devers)
    f = lambda a, b, c: tuple(pose([(a, b, c)])[0])
    if housse:
        Q, F_, couture, ourlet = _housse()
        if FIN:  # images calculées : zigzags d'une maille assouplis sans rétrécir la toile (filtre de Taubin), puis mailles deux fois plus serrées
            A_ = np.array([(a, b) for g in F_ for a, b in zip(g, g[1:] + g[:1])])
            n_ = np.bincount(A_.ravel(), minlength=len(Q))[:, None]
            S = Q.copy()
            for pas in (0.55, -0.58) * 5:
                M_ = np.zeros_like(S)
                np.add.at(M_, A_[:, 0], S[A_[:, 1]])
                np.add.at(M_, A_[:, 1], S[A_[:, 0]])
                S = S + pas * (M_ / n_ - S)
            S[ourlet] = Q[ourlet]
            Q = S
            bm = bmesh.new()
            v_ = [bm.verts.new(p) for p in Q]
            for g in F_:
                bm.faces.new([v_[i] for i in g])
            bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=0.6)
            bm.verts.index_update()
            P, G = np.array([p.co for p in bm.verts]), [[p.index for p in g.verts] for g in bm.faces]
            bm.free()
        else:
            P, G = Q, F_
        add(zone, housse, pose(P), G, ang=80)
        lisse = lambda I, dz=0.0: [f(*p) for p in [*(Q[I] + (0, 0, dz)), Q[I[0]] + (0, 0, dz)]]
        sweep(zone, "bac", lisse(couture, 0.001), 0.0030, 5)  # couture gansée du toit
        sweep(zone, housse, lisse(ourlet), 0.011, 6)  # ourlet, froncé par son élastique
        for s in (-1, 1):  # sangle passée sous la voiture, au milieu, avec sa boucle
            y = max(abs(Q[i][1]) for i in ourlet if abs(Q[i][0] + 0.1) < 0.1)
            tole(zone, "noir", [[f(x, s * (y + d), q) for x in (-0.122, -0.078)] for d, q in ((0.012, 0.40), (0.014, 0.33), (0.006, 0.275), (-0.10, 0.205), (-0.30, 0.185))], 0.002)
            soft(zone, "noir", f(-0.10, s * (y + 0.020), 0.350), (0.062, 0.014, 0.052), 0.005, 0, 3, rz, devers)
    for q, (P, F_) in _carrosserie().items():
        if housse:  # sous la toile, on ne garde que ce qui dépasse par en dessous
            if q not in ("caisse", "noirmat"):
                continue
            F_ = [g for g in F_ if max(P[i][2] for i in g) < 0.43]
            u_ = sorted({i for g in F_ for i in g})
            n_ = {i: j for j, i in enumerate(u_)}
            P, F_ = P[u_], [tuple(n_[i] for i in g) for g in F_]
        add(zone, m if q == "caisse" else q, pose(P), F_, ang=38)
    for s in (-1, 1) if not housse else ():
        for x in (-0.03, -0.90):  # poignées
            soft(zone, "noirmat", f(x, s * 0.899, 0.868), (0.215, 0.016, 0.050), 0.007, 0, 3, rz, devers)
            soft(zone, m, f(x, s * 0.916, 0.872), (0.195, 0.022, 0.026), 0.009, 0, 4, rz, devers)
        u, y = (0.70, 0.925) if plies else (0.76, 0.985)
        soft(zone, m, f(u, s * y, 1.045), (0.185, 0.085, 0.125) if plies else (0.115, 0.195, 0.125), 0.040, 0, 7, rz, devers)
        soft(zone, "laquenoire", f(u, s * y, 0.985), (0.150, 0.070, 0.030) if plies else (0.090, 0.150, 0.030), 0.012, 0, 3, rz, devers)
        barre(zone, f(u + 0.02, s * 0.84, 0.965), f(u, s * (y - 0.03), 0.985), "laquenoire", 0.018, 8)
        if not plies:
            soft(zone, "miroirauto", f(u - 0.0585, s * y, 1.045), (0.006, 0.160, 0.095), 0.003, 0, 3, rz, devers)
    for d, zq in ((1, 0.548), (-1, 0.700)) if not housse else ():  # plaques, sans numéro : au plus près de la caisse, sur un support sombre qui rattrape son arrondi
        x = d * (max(d * p.x for y in (0.0, 0.12, 0.24) for dz in (-0.05, 0, 0.05) for p in [_PEAU[0].ray_cast(V((d * 3.0, y, zq + dz)), V((-d, 0, 0)))[0]] if p) + 0.007)
        soft(zone, "noirmat", f(x - d * 0.012, 0, zq), (0.016, 0.512, 0.118), 0.005, 0, 3, rz, devers)
        soft(zone, "laque", f(x, 0, zq), (0.010, 0.50, 0.108), 0.004, 0, 3, rz, devers)
        for y in (-0.232, 0.232):
            soft(zone, "bleu", f(x + d * 0.002, y, zq), (0.010, 0.036, 0.104), 0.003, 0, 2, rz, devers)
    if not housse:
        soft(zone, m, f(-1.52, 0, 1.553), (0.150, 0.030, 0.052), 0.014, 0, 4, rz, devers)  # antenne
    if FIN and not housse:  # habitacle, vu par les vitres claires des images : planche de bord, volant à gauche, deux sièges, rétroviseur
        M_ = "noirmat"
        soft(zone, M_, f(0.68, 0, 0.890), (0.56, 1.38, 0.140), 0.060, 0.010, 8, rz, devers)
        soft(zone, M_, f(0.62, 0.37, 0.985), (0.20, 0.34, 0.070), 0.030, 0, 6, rz, devers)  # casquette des compteurs
        soft(zone, "laquenoire", f(0.485, 0.0, 0.985), (0.018, 0.26, 0.155), 0.008, 0, 4, rz, devers, ry=-0.12)  # écran
        for s in (-1, 1):
            y = s * 0.37
            soft(zone, "sofa2", f(-0.22, y, 0.90), (0.52, 0.50, 0.13), 0.050, 0.020, 8, rz, devers)
            soft(zone, "sofa2", f(-0.47, y, 1.100), (0.130, 0.49, 0.50), 0.055, 0.022, 9, rz, devers, ry=-0.30)
            for d in (-0.215, 0.215):
                soft(zone, "sofa2", f(-0.445, y + d, 1.080), (0.165, 0.075, 0.40), 0.035, 0, 6, rz, devers, ry=-0.30)
            soft(zone, "sofa2", f(-0.570, y, 1.408), (0.090, 0.260, 0.145), 0.040, 0.010, 7, rz, devers, ry=-0.20)
            for d in (-0.055, 0.055):
                barre(zone, f(-0.545, y + d, 1.300), f(-0.565, y + d, 1.385), "acier", 0.006, 8)
        c_, e_, h_ = np.array((0.300, 0.37, 0.985)), np.array((0.40, 0.0, 0.917)), np.array((0.0, 1.0, 0.0))  # volant : centre, haut de sa jante, sa droite
        jante_ = [f(*(c_ + 0.182 * (math.cos(q) * e_ + math.sin(q) * h_))) for q in np.linspace(0, 2 * pi, 41)]
        sweep(zone, M_, [*jante_[:-1], jante_[0]], 0.0145, 10)
        soft(zone, M_, f(*c_), (0.060, 0.150, 0.110), 0.028, 0, 6, rz, devers, ry=0.41)
        for q in (1.45, pi, -1.45):
            sweep(zone, M_, [f(*(c_ + r_ * (math.cos(q) * e_ + math.sin(q) * h_))) for r_ in (0.05, 0.12, 0.178)], [0.017, 0.012, 0.011], 8)
        soft(zone, M_, f(0.335, 0, 1.385), (0.030, 0.235, 0.070), 0.012, 0, 5, rz, devers)
        barre(zone, f(0.345, 0, 1.415), f(0.360, 0, 1.470), M_, 0.009, 8)
    for x in (-XR, XR):
        for s in (-1, 1):
            c = V(f(x, s * YR, RR / k[2]))
            for q, vs, fs in _roue():
                P = np.asarray(vs, float) * (1, s, 1)
                add(zone, q, xf(P, c, rz, devers), fs if s > 0 else [tuple(g)[::-1] for g in fs], ang=38)
    d = [xf([(sx * L / 2, sy * l / 2, 0)], (cx, cy, 0), rz)[0] for sx in (-1, 1) for sy in (-1, 1)]
    solid(zone, min(p[0] for p in d), min(p[1] for p in d), max(p[0] for p in d), max(p[1] for p in d), 0, h)
