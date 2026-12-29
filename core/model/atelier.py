"""Atelier de bricolage du propriétaire : machines à bois et à métaux, établis, outillage et menuiseries (catalogue, posé par niveau_rdc.py).

Même convention qu'equipements.py : repère local « dos à y=0, façade vers -y, x de 0 à la largeur ».
La fraiseuse existe déjà dans les garages : une Ernault-Somua Z1C (informations de l'utilisateur). Le modèle suit les photos et les fiches de Z1C
d'occasion (table 1200 x 300, courses 710, 250 et 400 mm, environ 2,1 m de long et 1,6 m de haut, 1,35 à 1,7 t, 380 V) ; les cotes de détail sont
estimées à quelques centimètres sur une vue de face. À recaler sur la machine elle-même.
"""
from equipements import *


# ---------------------------------------------------------------- petites briques
def volant(zone: str, p: tuple, r: float = 0.09, axe: str = "x", s: int = 1, m: str = "inox") -> None:
    """volant à trois branches, moyeu en p, d'axe x ou y ; la poignée sort du côté s"""
    P = (lambda u, v, w: (p[0] + u, p[1] + v, p[2] + w)) if axe == "x" else (lambda u, v, w: (p[0] + v, p[1] + u, p[2] + w))
    sweep(zone, m, [P(0, r * math.cos(q), r * math.sin(q)) for q in np.linspace(0, 2 * pi, 21)], 0.0085, 6)
    cylindre(zone, m, P(-0.020, 0, 0), P(0.020, 0, 0), 0.022, 12)
    for i in range(3):
        q = 0.5 + i * 2 * pi / 3
        barre(zone, P(0, 0, 0), P(0, r * math.cos(q), r * math.sin(q)), m, 0.006)
    cylindre(zone, "noir", P(0, r * 0.88, 0), P(s * 0.062, r * 0.88, 0), 0.011, 10)


def cabestan(zone: str, p: tuple, r: float = 0.14, m: str = "inox", tour: float = 0.4) -> None:
    """levier de descente à trois branches et boules noires, d'axe x, moyeu en p"""
    cylindre(zone, m, (p[0] - 0.045, p[1], p[2]), (p[0] + 0.018, p[1], p[2]), 0.026, 12)
    for i in range(3):
        q = tour + i * 2 * pi / 3
        b = (p[0] + 0.022, p[1] + r * math.cos(q), p[2] + r * math.sin(q))
        barre(zone, p, b, m, 0.006)
        lathe(zone, "noir", [(0.0001, -0.017), (0.012, -0.011), (0.017, 0), (0.012, 0.011), (0.0001, 0.017)], b, 10)


def secteur(zone: str, m: str, x0: float, x1: float, c: tuple, r0: float, r1: float, a0: float, a1: float, n: int = 14) -> None:
    """portion d'anneau épaisse, d'axe x, de centre c = (y, z) : carter de lame ou de meule"""
    vs = [(x, c[0] + r * math.cos(q), c[1] + r * math.sin(q)) for x in (x0, x1) for q in np.linspace(a0, a1, n + 1) for r in (r0, r1)]
    k, fs = 2 * (n + 1), []
    for i in range(n):
        a, b, d, e = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        fs += [(a, d, e, b), (k + a, k + b, k + e, k + d), (b, e, k + e, k + b), (a, k + a, k + d, d)]
    fs += [(0, 1, k + 1, k), (2 * n, k + 2 * n, k + 2 * n + 1, 2 * n + 1)]
    add(zone, m, vs, plein(vs, fs), ang=40)


def arret_urgence(zone: str, x: float, y: float, z: float) -> None:
    """coup de poing rouge sur boîtier jaune, axe x, dos au plan y"""
    rbox(zone, "jaune", (x - 0.038, y - 0.045, z - 0.038), (x + 0.038, y, z + 0.038), 0.006, 1)
    cylindre(zone, "rouge", (x, y - 0.045, z), (x, y - 0.074, z), 0.022, 16)


# ---------------------------------------------------------------- machines
def revolution(zone: str, m: str, axe: str, c: tuple, prof: list, seg: int = 28) -> None:
    """solide de révolution d'axe x ou y passant par c ; prof = [(abscisse le long de l'axe, rayon)]"""
    sweep(zone, m, [(q, c[1], c[2]) if axe == "x" else (c[0], q, c[2]) for q, _ in prof], [r for _, r in prof], seg)


def prisme_y(zone: str, m: str, P: list, y0: float, y1: float) -> None:
    """tôle pliée fermée : contour convexe P = [(x, z)], extrudé de y0 à y1"""
    n, vs = len(P), [(x, y, z) for y in (y0, y1) for x, z in P]
    add(zone, m, vs, plein(vs, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]), ang=25)


def volant_gradue(zone: str, x: float, z: float, y: float, m: str, r: float = 0.098) -> None:
    """commande de chariot : moyeu peint, tambour gradué et volant noir, d'axe y, vers l'opérateur"""
    revolution(zone, m, "y", (x, 0, z), [(y, 0.046), (y - 0.050, 0.046)], 22)
    revolution(zone, "acier", "y", (x, 0, z), [(y - 0.050, 0.049), (y - 0.078, 0.049), (y - 0.080, 0.036), (y - 0.105, 0.036)], 22)
    volant(zone, (x, y - 0.118, z), r, "y", -1, "noir")
    revolution(zone, "acier", "y", (x, 0, z), [(y - 0.136, 0.024), (y - 0.143, 0.020)], 16)


@gen
def fraiseuse(zone, z, m="vertmachine", w=2.39):
    """fraiseuse d'outilleur Ernault-Somua Z1C : socle fixe, table de 1,20 m, montant arrière coulissant et tête universelle.

    w = longueur balayée par la table (course de 710 mm), dans l'axe c ; 2,00 m au repos, 1,36 m de profondeur avec les volants, 1,62 m de haut
    montant à mi-course, 1,85 m montant levé.
    """
    c = 1.155  # axe du socle
    part("bati", "socle, montant coulissant et armoire électrique", "equipement")
    for x in (c - 0.29, c + 0.29):
        for y in (-0.95, -0.32):
            cylindre(zone, "acier", (x, y, z), (x, y, z + 0.035), 0.040, 16)
    rbox(zone, m, (c - 0.35, -1.03, z + 0.035), (c + 0.35, -0.24, z + 0.665), 0.012)
    rbox(zone, m, (c - 0.225, -1.085, z + 0.555), (c + 0.3485, -0.70, z + 0.792), 0.010)
    rbox(zone, m, (c - 0.20, -1.035, z + 0.165), (c + 0.20, -1.029, z + 0.335), 0.002, 1)
    rbox(zone, "noir", (c - 0.045, -1.060, z + 0.268), (c + 0.045, -1.034, z + 0.284), 0.006, 1)
    rbox(zone, "jaune", (c - 0.10, -1.036, z + 0.382), (c + 0.225, -1.029, z + 0.426), 0.002, 1)
    for x0, x1 in ((-0.085, -0.066), (-0.052, 0.082), (0.098, 0.210)):  # l'inscription de la plaque
        rbox(zone, "noir", (c + x0, -1.0375, z + 0.397), (c + x1, -1.0355, z + 0.411), 0.0005, 1)
    for s in (-1, 1):
        rbox(zone, "joint", (c + s * 0.29 - 0.045, -1.0315, z + 0.052), (c + s * 0.29 + 0.045, -1.029, z + 0.112), 0.001, 1)
        cylindre(zone, "acier", (c + s * 0.29, -1.031, z + 0.075), (c + s * 0.29, -1.042, z + 0.075), 0.014, 6)
    # armoire électrique, à droite du socle
    rbox(zone, m, (c + 0.352, -0.985, z + 0.050), (c + 0.600, -0.250, z + 0.530), 0.010)
    rbox(zone, "laque", (c + 0.440, -0.992, z + 0.305), (c + 0.505, -0.984, z + 0.370), 0.002, 1)
    cylindre(zone, "noir", (c + 0.4725, -0.991, z + 0.3375), (c + 0.4725, -1.010, z + 0.3375), 0.016, 14)
    rbox(zone, "acier", (c + 0.599, -0.90, z + 0.24), (c + 0.618, -0.875, z + 0.34), 0.004, 1)
    colle(zone, "fraiseuse", (c + 0.472, -0.9856, z + 0.185), 0.120)
    # montant : glissières sombres à l'avant, boîte de vitesses à gauche, moteur derrière
    rbox(zone, m, (c - 0.16, -0.680, z + 0.50), (c + 0.16, -0.360, z + 1.575), 0.014)
    rbox(zone, "acier", (c - 0.118, -0.692, z + 0.66), (c + 0.118, -0.676, z + 1.56), 0.002, 1)
    for s in (-1, 1):
        rbox(zone, "fonte", (c + s * 0.146 - 0.024, -0.704, z + 0.66), (c + s * 0.146 + 0.024, -0.660, z + 1.568), 0.003, 1)
        cylindre(zone, "fonte", (c, -0.690, z + 1.055 + s * 0.045), (c, -0.6945, z + 1.055 + s * 0.045), 0.022, 18)
    revolution(zone, m, "x", (0, -0.51, z + 1.22), [(c + 0.158, 0.086), (c + 0.170, 0.084)], 26)
    rbox(zone, m, (c - 0.176, -0.635, z + 1.02), (c - 0.158, -0.415, z + 1.27), 0.006, 1)
    rbox(zone, "noir", (c - 0.1625, -0.600, z + 1.325), (c - 0.1590, -0.475, z + 1.505), 0.001, 1)
    for k in range(6):
        rbox(zone, "laque", (c - 0.1635, -0.590, z + 1.345 + 0.024 * k), (c - 0.1620, -0.485, z + 1.350 + 0.024 * k), 0.0002, 1)
    for y, h, a in ((-0.565, 1.180, 0.9), (-0.495, 1.195, 1.5), (-0.535, 1.095, 2.2)):
        revolution(zone, "acier", "x", (0, y, z + h), [(c - 0.174, 0.026), (c - 0.196, 0.024), (c - 0.206, 0.012)], 16)
        q = (c - 0.200 - 0.045, y - 0.115 * math.cos(a), z + h + 0.115 * math.sin(a))
        barre(zone, (c - 0.200, y, z + h), q, "acier", 0.006)
        lathe(zone, "noir", [(0.0001, -0.024), (0.014, -0.014), (0.017, 0.004), (0.010, 0.022), (0.0001, 0.026)], q, 12)
    revolution(zone, m, "y", (c - 0.235, 0, z + 1.02), [(-0.075, 0.060), (-0.082, 0.094), (-0.135, 0.100), (-0.140, 0.084), (-0.372, 0.084), (-0.378, 0.100), (-0.402, 0.100)], 28)
    for k in range(11):
        revolution(zone, m, "y", (c - 0.235, 0, z + 1.02), [(-0.150 - 0.0205 * k, 0.097), (-0.156 - 0.0205 * k, 0.097)], 28)
    rbox(zone, m, (c - 0.30, -0.330, z + 1.095), (c - 0.19, -0.220, z + 1.150), 0.006, 1)
    # pompe d'arrosage et tuyaux
    lathe(zone, m, [(0.070, 0), (0.070, 0.030), (0.040, 0.045), (0.046, 0.060), (0.056, 0.070), (0.056, 0.215), (0.048, 0.235), (0.0001, 0.238)], (c - 0.50, -0.36, z), 22)
    sweep(zone, "joint", coude([(c - 0.62, -0.95, z + 0.59), (c - 0.62, -0.98, z + 0.30), (c - 0.55, -0.99, z + 0.13), (c - 0.42, -0.95, z + 0.13), (c - 0.345, -0.90, z + 0.20)], 0.09), 0.019, 10)
    for d in (0.0, 0.035):
        sweep(zone, "vert", coude([(c - 0.54 + d, -0.92, z + 0.59), (c - 0.53 + d, -0.92, z + 0.47 - d), (c - 0.42, -0.88, z + 0.42 - d), (c - 0.345, -0.85, z + 0.44 - d)], 0.05), 0.008, 7)
    sweep(zone, "bleu", coude([(c - 0.165, -0.44, z + 1.47), (c - 0.30, -0.60, z + 1.53), (c - 0.30, -0.86, z + 1.44), (c - 0.12, -0.90, z + 1.17)], 0.12), 0.011, 8)
    sweep(zone, "jaune", [(c - 0.12, -0.90, z + 1.17), (c + 0.03, -0.912, z + 1.085)], [0.011, 0.005], 8)

    part("table", "table rainurée, coffre des avances et étau", "equipement")
    rbox(zone, "fonte", (c - 0.60, -1.065, z + 0.790), (c + 0.60, -0.805, z + 0.832), 0.003, 1)
    rbox(zone, "acier", (c - 0.60, -1.085, z + 0.830), (c + 0.60, -0.785, z + 0.880), 0.003, 1)
    for k in range(5):  # cinq bandes, quatre rainures en T
        y = -1.085 + 0.0632 * k
        rbox(zone, "acier", (c - 0.60, y, z + 0.879), (c + 0.60, y + 0.0472, z + 0.900), 0.0012, 1)
    for s in (-1, 1):  # rigole de retour du liquide, aux deux bouts
        rbox(zone, "acier", (c + s * 0.5926 - 0.008, -1.0855, z + 0.8795), (c + s * 0.5926 + 0.008, -0.7845, z + 0.8995), 0.001, 1)
    rbox(zone, m, (c - 0.80, -1.085, z + 0.838), (c - 0.603, -0.785, z + 0.850), 0.003, 1)
    revolution(zone, m, "y", (c - 0.80, 0, z + 0.862), [(-1.088, 0.024), (-0.782, 0.024)], 18)
    rbox(zone, m, (c + 0.603, -1.095, z + 0.822), (c + 0.880, -0.795, z + 0.833), 0.003, 1)
    prisme_y(zone, m, [(c - 1.095, z + 0.560), (c - 0.672, z + 0.547), (c - 0.672, z + 0.784), (c - 0.760, z + 0.784), (c - 1.095, z + 0.690)], -1.095, -0.800)
    rbox(zone, m, (c - 0.670, -1.100, z + 0.585), (c - 0.402, -0.800, z + 0.786), 0.007)
    rbox(zone, m, (c - 0.400, -1.095, z + 0.600), (c - 0.223, -0.800, z + 0.786), 0.007)
    for x, h, q in ((-0.500, 0.735, "rouge"), (-0.500, 0.665, "noir"), (-0.300, 0.755, "noir")):
        revolution(zone, "acier", "y", (c + x, 0, z + h), [(-1.098, 0.023), (-1.120, 0.021), (-1.130, 0.010)], 16)
        barre(zone, (c + x, -1.124, z + h), (c + x - 0.045, -1.150, z + h + 0.050), "acier", 0.005)
        lathe(zone, q, [(0.0001, -0.015), (0.011, -0.010), (0.015, 0), (0.011, 0.010), (0.0001, 0.015)], (c + x - 0.045, -1.150, z + h + 0.050), 12)
    for x0, x1, h0, h1 in ((-0.880, -0.800, 0.645, 0.725), (-0.640, -0.595, 0.700, 0.712)):
        rbox(zone, "noir", (c + x0, -1.1025, z + h0), (c + x1, -1.0945, z + h1), 0.0005, 1)
    e = c + 0.145  # axe de la broche
    rbox(zone, "fonte", (e - 0.085, -1.125, z + 0.900), (e + 0.085, -0.755, z + 0.930), 0.005, 1)
    rbox(zone, "acier", (e - 0.070, -0.865, z + 0.930), (e + 0.070, -0.765, z + 0.995), 0.004, 1)
    rbox(zone, "acier", (e - 0.070, -1.035, z + 0.930), (e + 0.070, -0.968, z + 0.988), 0.004, 1)
    rbox(zone, "laiton", (e - 0.055, -0.967, z + 0.942), (e + 0.055, -0.866, z + 1.008), 0.002, 1)
    cylindre(zone, "acier", (e, -1.035, z + 0.955), (e, -1.165, z + 0.955), 0.011, 10)
    cylindre(zone, "acier", (e, -1.165, z + 0.955), (e, -1.185, z + 0.955), 0.016, 6)

    part("tete", "tête universelle, broche et serrage", "equipement")
    h, y = z + 1.39, -0.915
    rbox(zone, m, (c - 0.145, -0.742, z + 1.175), (c + 0.145, -0.696, z + 1.565), 0.012, 1)
    for s in (-1, 1):
        for q in (1.205, 1.535):
            cylindre(zone, "acier", (c + s * 0.118, -0.740, z + q), (c + s * 0.118, -0.756, z + q), 0.014, 6)
    revolution(zone, m, "y", (c - 0.02, 0, h), [(-0.738, 0.128), (-0.772, 0.126)], 30)
    revolution(zone, "acier", "y", (c - 0.02, 0, h), [(-0.772, 0.129), (-0.786, 0.129)], 30)
    revolution(zone, m, "y", (c - 0.02, 0, h), [(-0.786, 0.122), (-0.850, 0.110)], 30)
    revolution(zone, m, "x", (0, y, h), [(c - 0.222, 0.030), (c - 0.219, 0.062), (c - 0.205, 0.090), (c - 0.182, 0.110), (c - 0.150, 0.122), (c - 0.115, 0.126), (c + 0.048, 0.126)], 32)
    revolution(zone, m, "x", (0, y, h), [(c - 0.230, 0.050), (c - 0.215, 0.052)], 22)
    revolution(zone, "acier", "x", (0, y, h), [(c + 0.048, 0.130), (c + 0.062, 0.130)], 32)
    rbox(zone, m, (c + 0.062, y - 0.092, z + 1.245), (c + 0.226, y + 0.092, z + 1.535), 0.026)
    for s in (-1, 1):
        for q in (1.285, 1.495):
            cylindre(zone, "fonte", (c + 0.112 + 0.066 * (s > 0), y - 0.090, z + q), (c + 0.112 + 0.066 * (s > 0), y - 0.104, z + q), 0.013, 6)
    lathe(zone, "acier", [(0.046, 0), (0.060, 0.010), (0.062, 0.050), (0.074, 0.056), (0.074, 0.110)], (e, y, z + 1.140), 26)
    lathe(zone, "acier", [(0.020, 0), (0.022, 0.002), (0.022, 0.060)], (e, y, z + 1.082), 16)
    cylindre(zone, "fonte", (e, y, z + 1.083), (e, y, z + 1.012), 0.008, 10)
    lathe(zone, m, [(0.040, 0), (0.036, 0.018)], (e, y, z + 1.533), 20)
    cylindre(zone, "fonte", (e, y, z + 1.550), (e, y, z + 1.605), 0.012, 12)
    cylindre(zone, "fonte", (e, y, z + 1.605), (e, y, z + 1.622), 0.019, 6)

    part("commande", "volants, manivelle et pupitre", "equipement")
    rbox(zone, m, (c - 0.225, -1.125, z + 0.455), (c + 0.190, -1.083, z + 0.700), 0.008, 1)
    volant_gradue(zone, c + 0.040, z + 0.600, -1.123, m)
    volant_gradue(zone, c + 0.300, z + 0.700, -1.083, m)
    revolution(zone, m, "y", (c - 0.136, 0, z + 0.535), [(-1.123, 0.040), (-1.175, 0.038)], 20)
    revolution(zone, "acier", "y", (c - 0.136, 0, z + 0.535), [(-1.175, 0.030), (-1.255, 0.022)], 18)
    barre(zone, (c - 0.136, -1.245, z + 0.545), (c - 0.120, -1.262, z + 0.425), "acier", 0.011, 10)
    cylindre(zone, "noir", (c - 0.120, -1.262, z + 0.428), (c - 0.120, -1.350, z + 0.428), 0.014, 12)
    rbox(zone, m, (c - 0.020, -1.225, z + 0.705), (c + 0.160, -1.083, z + 0.806), 0.008, 1)
    rbox(zone, "laque", (c + 0.042, -1.231, z + 0.728), (c + 0.098, -1.224, z + 0.784), 0.002, 1)
    cylindre(zone, "noir", (c + 0.070, -1.230, z + 0.756), (c + 0.070, -1.248, z + 0.756), 0.014, 12)
    lathe(zone, m, [(0.040, 0), (0.030, 0.022), (0.020, 0.030)], (c + 0.500, -0.920, z + 0.528), 18)
    sweep(zone, m, coude([(c + 0.500, -0.920, z + 0.545), (c + 0.520, -0.940, z + 0.580), (c + 0.760, -1.150, z + 0.680), (c + 0.800, -1.190, z + 0.720)], 0.04), 0.017, 10)
    C, a = (c + 0.800, -1.220, z + 0.810), -0.55  # le pupitre pivote sur son bras et regarde l'opérateur
    P = lambda u, v, h_: (C[0] + u * math.cos(a) - v * math.sin(a), C[1] + u * math.sin(a) + v * math.cos(a), C[2] + h_)

    def bloc(q: str, u0, u1, v0, v1, h0, h1, r=0.002, seg=1) -> None:
        o, d = P((u0 + u1) / 2, (v0 + v1) / 2, (h0 + h1) / 2), ((u1 - u0) / 2, (v1 - v0) / 2, (h1 - h0) / 2)
        rbox(zone, q, tuple(o[i] - d[i] for i in range(3)), tuple(o[i] + d[i] for i in range(3)), r, seg, a)

    bloc(m, -0.115, 0.115, -0.060, 0.060, -0.110, 0.110, 0.008, 2)
    bloc("fonte", -0.102, 0.102, -0.0635, -0.0595, -0.097, 0.097, 0.001)
    for u, h_, r, q, ep in ((-0.055, 0.060, 0.014, "acier", 0.012), (0.055, 0.060, 0.014, "signal", 0.012), (0.0, 0.010, 0.017, "acier", 0.010), (0.060, 0.010, 0.014, "acier", 0.012), (-0.055, -0.055, 0.030, "jaune", 0.004), (-0.055, -0.055, 0.021, "rouge", 0.030), (0.060, -0.055, 0.014, "noir", 0.016)):
        cylindre(zone, q, P(u, -0.063, h_), P(u, -0.063 - ep, h_), r, 16)
    sweep(zone, "noir", coude([P(-0.108, -0.063, 0.080), P(-0.108, -0.110, 0.080), P(0.108, -0.110, 0.080), P(0.108, -0.063, 0.080)], 0.02), 0.005, 8)

    part("protection", "écran de protection et lampe", "equipement")
    lathe(zone, m, [(0.080, 0), (0.078, 0.030), (0.052, 0.068), (0.026, 0.084), (0.018, 0.120)], (c - 0.02, -0.50, z + 1.572), 24)
    q0, q1, q2 = (c - 0.02, -0.50, z + 1.705), (c + 0.18, -0.60, z + 1.985), (c + 0.36, -0.86, z + 1.560)
    barre(zone, q0, q1, m, 0.012, 10)
    barre(zone, q1, q2, m, 0.012, 10)
    for q in (q0, q1, q2):
        lathe(zone, m, [(0.0001, -0.026), (0.018, -0.018), (0.026, 0), (0.018, 0.018), (0.0001, 0.026)], q, 14)
    d = (V((e, y, z + 1.0)) - V(q2)).normalized()
    A = [V(q2) + d * t for t in (0.015, 0.030, 0.060, 0.100, 0.145)]
    sweep(zone, m, A, [0.022, 0.050, 0.074, 0.086, 0.090], 24, close=False)
    sweep(zone, "laque", A[::-1], [0.088, 0.084, 0.072, 0.048, 0.020], 24, close=False)
    sweep(zone, "lampe", [V(q2) + d * t for t in (0.045, 0.060, 0.095, 0.112)], [0.016, 0.030, 0.030, 0.012], 14)
    light("spot", tuple(V(q2) + d * 0.115), 0.028, 2, vers=tuple(d))  # l'ampoule brille mais n'éclaire rien d'elle-même
    a_, b_, yp, h0, h1 = c + 0.30, c + 0.62, -1.02, z + 1.08, z + 1.34
    for p, q in (((a_, h0), (b_, h0)), ((a_, h1), (b_, h1)), ((a_, h0), (a_, h1)), ((b_, h0), (b_, h1))):
        barre(zone, (p[0], yp, p[1]), (q[0], yp, q[1]), "rouge", 0.009, 8)
    sweep(zone, "noir", coude([(c + 0.158, -0.62, z + 1.44), (c + 0.46, -0.64, z + 1.44), (c + 0.46, yp + 0.02, z + 1.42), (c + 0.46, yp, z + 1.345)], 0.06), 0.011, 8)
    specials.append(dict(kind="glass", zone=zone, P=[(a_, yp, h0), (b_, yp, h0), (b_, yp, h1), (a_, yp, h1)]))
    part(None)
    solid(zone, c - 0.36, -1.12, c + 0.61, 0, 0, 0.92)
    solid(zone, c - 0.24, -1.04, c + 0.24, 0, 0.9, 1.65)
    solid(zone, c - 1.10, -1.12, c + 0.88, -0.78, 0.53, 0.92)
    solid(zone, c - 0.24, -1.32, c + 0.41, -1.10, 0.42, 0.82)
    solid(zone, c + 0.66, -1.34, c + 0.94, -1.10, 0.66, 0.94)


@gen
def perceuse_colonne(zone, z, m="gristole"):
    """perceuse à colonne sur socle, 0,40 x 0,55 m, 1,68 m de haut : moteur debout derrière la colonne, courroie sous son carter, table réglable à la manivelle"""
    c, yc, yb = 0.20, -0.225, -0.395  # axes : colonne, broche
    rbox(zone, "fonte", (0.07, -0.530, z), (0.33, -0.085, z + 0.045), 0.012)
    for q in (-0.47, -0.36):
        rbox(zone, "joint", (0.10, q, z + 0.0445), (0.30, q + 0.014, z + 0.0455), 0.0003, 1)  # rainures du socle
    lathe(zone, "fonte", [(0.066, 0.040), (0.062, 0.060), (0.048, 0.095), (0.045, 0.130)], (c, yc, z), 24)
    cylindre(zone, "acier", (c, yc, z + 0.05), (c, yc, z + 1.52), 0.036, 24)
    rbox(zone, "acier", (c + 0.030, yc - 0.008, z + 0.46), (c + 0.043, yc + 0.008, z + 1.24), 0.001, 1)  # crémaillère
    # table et son collier, manivelle à droite, blocage à gauche
    lathe(zone, "fonte", [(0.050, 0.845), (0.054, 0.850), (0.054, 0.935), (0.050, 0.940)], (c, yc, z), 24)
    rbox(zone, "fonte", (c - 0.040, yb - 0.02, z + 0.868), (c + 0.040, yc - 0.030, z + 0.912), 0.010)
    lathe(zone, "acier", [(0.045, 0.905), (0.128, 0.912), (0.135, 0.918), (0.135, 0.934), (0.132, 0.937), (0.0001, 0.937)], (c, yb, z), 36)
    for q in (0.78, 0.78 + pi / 2):  # rainures en croix, perçage au centre
        d = (0.118 * math.cos(q), 0.118 * math.sin(q))
        sweep(zone, "joint", [(c - d[0], yb - d[1], z + 0.9352), (c + d[0], yb + d[1], z + 0.9352)], 0.0035, 6)
    lathe(zone, "joint", [(0.010, 0.9374), (0.0001, 0.9374)], (c, yb, z), 14)
    cylindre(zone, "fonte", (c + 0.050, yc, z + 0.890), (c + 0.082, yc, z + 0.890), 0.018, 14)
    barre(zone, (c + 0.080, yc, z + 0.890), (c + 0.084, yc - 0.075, z + 0.835), "acier", 0.0065, 8)
    cylindre(zone, "noir", (c + 0.084, yc - 0.075, z + 0.835), (c + 0.134, yc - 0.075, z + 0.835), 0.010, 12)
    barre(zone, (c - 0.050, yc - 0.02, z + 0.890), (c - 0.105, yc - 0.06, z + 0.915), "acier", 0.006, 8)
    # tête en fonte, moteur suspendu derrière
    loft(zone, m, [(c, -0.330, z + 1.335, 0.086, 0.122, 5), (c, -0.330, z + 1.345, 0.095, 0.130, 5), (c, -0.330, z + 1.490, 0.095, 0.130, 5), (c, -0.330, z + 1.520, 0.088, 0.120, 5)], 36)
    lathe(zone, "fonte", [(0.050, 1.318), (0.054, 1.322), (0.054, 1.350)], (c, yc, z), 24)
    lathe(zone, "fonte", [(0.030, 1.268), (0.058, 1.275), (0.070, 1.290), *[q for i in range(7) for q in ((0.075, 1.300 + 0.024 * i), (0.075, 1.313 + 0.024 * i), (0.069, 1.314 + 0.024 * i), (0.069, 1.323 + 0.024 * i))], (0.075, 1.470), (0.075, 1.490), (0.060, 1.505)], (c, -0.088, z), 28)  # moteur à ailettes
    rbox(zone, "noir", (c + 0.052, -0.120, z + 1.36), (c + 0.100, -0.055, z + 1.44), 0.008, 1)  # boîte à bornes
    for s in (-1, 1):
        cylindre(zone, "acier", (c + s * 0.045, -0.150, z + 1.42), (c + s * 0.045, -0.215, z + 1.42), 0.008, 10)
    # carter de courroie, en deux coques
    loft(zone, m, [(c, -0.245, z + 1.522, 0.104, 0.232, 4.5), (c, -0.245, z + 1.565, 0.110, 0.238, 4.5)], 40)
    loft(zone, "joint", [(c, -0.245, z + 1.563, 0.107, 0.235, 4.5), (c, -0.245, z + 1.568, 0.107, 0.235, 4.5)], 40)
    loft(zone, m, [(c, -0.245, z + 1.567, 0.111, 0.239, 4.5), (c, -0.246, z + 1.600, 0.108, 0.234, 4.2), (c, -0.248, z + 1.615, 0.098, 0.220, 3.8), (c, -0.250, z + 1.619, 0.080, 0.195, 3.4)], 40)
    # broche, mandrin à trois mors et foret
    lathe(zone, "acier", [(0.022, 1.268), (0.024, 1.272), (0.024, 1.340)], (c, yb, z), 20)
    lathe(zone, "acier", [(0.0095, 1.166), (0.018, 1.180), (0.0215, 1.196), (0.0225, 1.200), (0.0225, 1.226), (0.0205, 1.228), (0.0205, 1.252), (0.0150, 1.262), (0.0120, 1.270)], (c, yb, z), 22)
    for i in range(3):
        q = i * 2 * pi / 3
        barre(zone, (c + 0.0085 * math.cos(q), yb + 0.0085 * math.sin(q), z + 1.176), (c + 0.0050 * math.cos(q), yb + 0.0050 * math.sin(q), z + 1.156), "acier", 0.0028, 6)
    cylindre(zone, "acier", (c, yb, z + 1.170), (c, yb, z + 1.085), 0.0035, 8)
    cabestan(zone, (c + 0.140, -0.330, z + 1.415), 0.13, "acier", 0.9)
    # façade : marche, arrêt, vitesses et plaque
    rbox(zone, "noir", (c - 0.072, -0.4675, z + 1.385), (c + 0.010, -0.456, z + 1.445), 0.003, 1)
    for x, q in ((c - 0.050, "vert"), (c - 0.014, "rouge")):
        cylindre(zone, q, (x, -0.467, z + 1.415), (x, -0.476, z + 1.415), 0.0125, 14)
    colle(zone, "vitesses", (c, -0.4845, z + 1.545), 0.050)
    colle(zone, "perceuse", (c + 0.045, -0.4612, z + 1.425), 0.060)
    solid(zone, 0.03, -0.53, 0.37, 0, 0, 1.7)


@gen
def touret(zone, z, w=0.46):
    """touret à meuler et brosse métallique sur pied, avec carters et bac d'eau"""
    c = w / 2
    rbox(zone, "noir", (c - 0.16, -0.36, z), (c + 0.16, -0.06, z + 0.018), 0.005, 1)
    rbox(zone, "noir", (c - 0.055, -0.265, z + 0.018), (c + 0.055, -0.155, z + 0.86), 0.010)
    rbox(zone, "noir", (c - 0.17, -0.34, z + 0.86), (c + 0.17, -0.08, z + 0.885), 0.006, 1)
    rbox(zone, "bleumachine", (c - 0.075, -0.265, z + 0.885), (c + 0.075, -0.155, z + 0.94), 0.010, 1)
    cylindre(zone, "bleumachine", (c - 0.10, -0.21, z + 0.99), (c + 0.10, -0.21, z + 0.99), 0.068, 22)
    colle(zone, "touret", (c, -0.2657, z + 0.913), 0.070)
    for s, q in ((-1, "beton"), (1, "laiton")):
        cylindre(zone, "inox", (c + s * 0.10, -0.21, z + 0.99), (c + s * 0.19, -0.21, z + 0.99), 0.012, 10)
        cylindre(zone, q, (c + s * 0.140, -0.21, z + 0.99), (c + s * 0.165, -0.21, z + 0.99), 0.076, 26)
        secteur(zone, "noir", c + s * 0.152 - 0.026, c + s * 0.152 + 0.026, (-0.21, z + 0.99), 0.078, 0.092, -0.55, pi + 0.05)
        rbox(zone, "inox", (c + s * 0.152 - 0.028, -0.325, z + 0.955), (c + s * 0.152 + 0.028, -0.292, z + 0.963), 0.002, 1)
    lathe(zone, "inox", [(0.030, 0), (0.034, 0.05), (0.031, 0.05), (0.028, 0.012), (0.0001, 0.012)], (c, -0.312, z + 0.885), 14)
    rbox(zone, "laque", (c + 0.066, -0.002, z + 1.426), (c + 0.220, 0, z + 1.580), 0.0005, 1)
    colle(zone, "lunettes", (c + 0.143, -0.0024, z + 1.503), 0.150)  # panneau au mur, à côté de la meule
    solid(zone, c - 0.21, -0.36, c + 0.21, -0.05, 0, 1.08)


@gen
def scie_onglet(zone, x, y, z):
    """scie à onglet posée, tête relevée ; axe de coupe en x, guide au plan y ; la pièce à couper s'étend des deux côtés"""
    rbox(zone, "fonte", (x - 0.25, y - 0.18, z), (x + 0.25, y + 0.03, z + 0.055), 0.010)
    lathe(zone, "inox", [(0.150, 0), (0.150, 0.057), (0.0001, 0.057)], (x, y - 0.12, z + 0.002), 30)
    for s in (-1, 1):
        rbox(zone, "inox", (x + min(s * 0.022, s * 0.25), y - 0.004, z + 0.055), (x + max(s * 0.022, s * 0.25), y + 0.018, z + 0.115), 0.003, 1)
    rbox(zone, "noir", (x - 0.028, y - 0.330, z + 0.012), (x + 0.028, y - 0.250, z + 0.045), 0.010, 1)
    sweep(zone, "fonte", [(x, y + 0.055, z + 0.03), (x, y + 0.075, z + 0.16), (x, y + 0.02, z + 0.30)], [0.030, 0.028, 0.026], 10)
    b = (y - 0.10, z + 0.33)
    cylindre(zone, "inox", (x - 0.0016, *b), (x + 0.0016, *b), 0.127, 40)
    secteur(zone, "jaune", x - 0.026, x + 0.026, b, 0.020, 0.140, -0.35, pi - 0.25, 20)
    secteur(zone, "bac", x - 0.014, x + 0.014, b, 0.045, 0.134, pi - 0.25, 2 * pi - 0.42, 20)  # carter mobile : tête relevée, il couvre tout le bas de la lame
    cylindre(zone, "noir", (x + 0.026, *b), (x + 0.150, *b), 0.050, 20)  # moteur
    cylindre(zone, "bac", (x + 0.150, *b), (x + 0.168, *b), 0.046, 20)
    for i in range(6):
        q = i * pi / 3
        cylindre(zone, "joint", (x + 0.167, b[0] + 0.026 * math.cos(q), b[1] + 0.026 * math.sin(q)), (x + 0.1686, b[0] + 0.026 * math.cos(q), b[1] + 0.026 * math.sin(q)), 0.007, 8)
    cylindre(zone, "acier", (x - 0.027, *b), (x - 0.034, *b), 0.016, 6)
    # poignée fermée à gâchette
    sweep(zone, "noir", coude([(x, b[0] - 0.085, b[1] + 0.105), (x, b[0] - 0.175, b[1] + 0.120), (x, b[0] - 0.215, b[1] + 0.055), (x, b[0] - 0.195, b[1] - 0.030), (x, b[0] - 0.115, b[1] - 0.010)], 0.045), 0.0155, 10)
    rbox(zone, "rouge", (x - 0.007, b[0] - 0.196, b[1] + 0.032), (x + 0.007, b[0] - 0.180, b[1] + 0.074), 0.003, 1)
    # sac à poussière sur sa buse, presse verticale
    sweep(zone, "noir", [(x, b[0] + 0.095, b[1] + 0.085), (x + 0.010, b[0] + 0.135, b[1] + 0.095)], 0.020, 12)
    loft(zone, "toilebleue", [(x + 0.012, b[0] + 0.185, b[1] - 0.045, 0.020, 0.018, 2.4), (x + 0.012, b[0] + 0.188, b[1] - 0.030, 0.044, 0.038, 2.8), (x + 0.012, b[0] + 0.185, b[1] + 0.045, 0.050, 0.044, 2.8), (x + 0.012, b[0] + 0.178, b[1] + 0.105, 0.040, 0.036, 2.6), (x + 0.012, b[0] + 0.174, b[1] + 0.122, 0.018, 0.016, 2.4)], 24)
    cylindre(zone, "acier", (x - 0.175, y + 0.008, z + 0.05), (x - 0.175, y + 0.008, z + 0.235), 0.007, 10)
    rbox(zone, "noir", (x - 0.187, y - 0.085, z + 0.185), (x - 0.163, y + 0.020, z + 0.207), 0.005, 1)
    cylindre(zone, "acier", (x - 0.175, y - 0.070, z + 0.110), (x - 0.175, y - 0.070, z + 0.240), 0.0055, 10)
    lathe(zone, "noir", [(0.0001, 0), (0.019, 0.003), (0.019, 0.015), (0.0001, 0.018)], (x - 0.175, y - 0.070, z + 0.238), 14)
    lathe(zone, "noir", [(0.017, 0), (0.017, 0.007), (0.0001, 0.009)], (x - 0.175, y - 0.070, z + 0.103), 14)


@gen
def compresseur(zone, x, y, z):
    """compresseur silencieux de 24 L, réservoir couché selon x"""
    lathe_ = [(-0.24, 0.05), (-0.235, 0.09), (-0.20, 0.125), (0.20, 0.125), (0.235, 0.09), (0.24, 0.05)]
    sweep(zone, "rouge", [(x + u, y, z + 0.20) for u, _ in lathe_], [r for _, r in lathe_], 22)
    for s in (-1, 1):
        cylindre(zone, "caoutchouc", (x + 0.15, y + s * 0.125, z + 0.075), (x + 0.15, y + s * 0.165, z + 0.075), 0.075, 18)
        rbox(zone, "noir", (x - 0.18, y + s * 0.07 - 0.015, z), (x - 0.14, y + s * 0.07 + 0.015, z + 0.10), 0.005, 1)
    rbox(zone, "noir", (x - 0.17, y - 0.10, z + 0.325), (x + 0.14, y + 0.10, z + 0.52), 0.03)
    for i in range(5):
        rbox(zone, "joint", (x - 0.12 + i * 0.045, y - 0.102, z + 0.36), (x - 0.10 + i * 0.045, y - 0.099, z + 0.47), 0.001, 1)
    cylindre(zone, "blanc", (x + 0.19, y - 0.13, z + 0.30), (x + 0.19, y - 0.142, z + 0.30), 0.026, 16)
    sweep(zone, "noir", [(x + 0.20, y - 0.09, z + 0.32), (x + 0.24, y - 0.09, z + 0.56), (x + 0.24, y + 0.09, z + 0.56), (x + 0.20, y + 0.09, z + 0.32)], 0.010, 8)


@gen
def aspiration_copeaux(zone, x, y, z):
    """aspirateur d'atelier à cyclone : la cuve, le séparateur et son flexible, enroulé sur la tête quand il ne sert pas"""
    for a in (0.6, 2.2, 3.8, 5.4):
        cylindre(zone, "caoutchouc", (x + 0.13 * math.cos(a) - 0.012, y + 0.13 * math.sin(a), z + 0.028), (x + 0.13 * math.cos(a) + 0.012, y + 0.13 * math.sin(a), z + 0.028), 0.028, 12)
    lathe(zone, "bleu", [(0.150, 0.055), (0.178, 0.07), (0.182, 0.26), (0.182, 0.44), (0.176, 0.46)], (x, y, z), 26)
    lathe(zone, "noir", [(0.186, 0.455), (0.186, 0.485), (0.070, 0.520), (0.055, 0.530)], (x, y, z), 26)
    lathe(zone, "bac", [(0.050, 0.525), (0.060, 0.62), (0.108, 0.88), (0.108, 1.00), (0.0001, 1.00)], (x, y, z), 24)
    lathe(zone, "noir", [(0.110, 1.00), (0.135, 1.02), (0.135, 1.20), (0.100, 1.26), (0.0001, 1.27)], (x, y, z), 24)
    T = np.linspace(-0.55, -0.55 + 3.72 * pi, 64)  # deux tours autour de la tête, sur deux crochets
    P = [(x + 0.060, y - 0.088, z + 0.945), (x + 0.120, y - 0.100, z + 0.965), *[(x + 0.170 * math.cos(q), y + 0.170 * math.sin(q), z + 1.035 + 0.064 * (q - T[0]) / (2 * pi)) for q in T]]
    e = P[-1]
    P += [(e[0] - 0.050, e[1] - 0.030, e[2] - 0.045), (x - 0.050, y - 0.224, z + 0.90), (x - 0.046, y - 0.217, z + 0.60), (x - 0.045, y - 0.213, z + 0.46)]  # il redescend côté passage, l'établi touche presque l'autre côté
    P = souple(P, 420 if FIN else 110)  # flexible annelé : une onde tous les 8 mm dans les images
    sweep(zone, "joint", [tuple(p) for p in P], [0.0245 + 0.0025 * (i % 2) for i in range(len(P))] if FIN else 0.026, 10)
    sweep(zone, "noir", [(x - 0.045, y - 0.212, z + 0.475), (x - 0.045, y - 0.212, z + 0.36), (x - 0.045, y - 0.212, z + 0.20)], [0.029, 0.024, 0.017], 14)  # suceur long, dans sa pince
    rbox(zone, "noir", (x - 0.072, y - 0.240, z + 0.33), (x - 0.018, y - 0.172, z + 0.355), 0.005, 1)
    for q in (0.9, 3.9):
        barre(zone, (x + 0.128 * math.cos(q), y + 0.128 * math.sin(q), z + 1.055), (x + 0.205 * math.cos(q), y + 0.205 * math.sin(q), z + 1.005), "noir", 0.007, 8)
    solid(zone, x - 0.19, y - 0.21, x + 0.19, y + 0.19, 0, 1.25)


# ---------------------------------------------------------------- travail du bois (tour demandé par l'utilisateur, modèle non précisé : gabarit courant)
@gen
def tour_bois(zone, z, m="grismachine", w=1.60):
    """tour à bois, 1 m entre pointes, axe à 1,08 m du sol : poupée fixe à gauche de l'opérateur, banc et pieds en fonte, une pièce en cours"""
    y, h = -0.27, z + 1.08  # axe de broche
    part("bati", "banc, pieds et poupée fixe", "equipement")
    for x in (0.12, w - 0.36):  # deux pieds évasés
        vs = [(x + a, b, z + c) for c, d, e in ((0.03, 0.0, 0.0), (0.80, 0.045, 0.085)) for a, b in ((d, -0.49 + e), (0.24 - d, -0.49 + e), (0.24 - d, -0.05 - e), (d, -0.05 - e))]
        add(zone, m, vs, plein(vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), ang=30)
        for b in (-0.46, -0.08):
            cylindre(zone, "caoutchouc", (x + 0.12, b, z), (x + 0.12, b, z + 0.032), 0.032, 14)
    rbox(zone, "noir", (0.30, -0.32, z + 0.24), (w - 0.30, -0.22, z + 0.275), 0.004, 1)  # entretoise
    for a, b in ((-0.365, -0.295), (-0.245, -0.175)):
        rbox(zone, "acier", (0.05, a, z + 0.855), (w - 0.02, b, z + 0.895), 0.003, 1)
        rbox(zone, m, (0.06, a + 0.008, z + 0.795), (w - 0.03, b - 0.008, z + 0.857), 0.005, 1)
    for x in (0.52, 0.86, 1.20):
        rbox(zone, m, (x, -0.300, z + 0.80), (x + 0.05, -0.240, z + 0.85), 0.003, 1)
    rbox(zone, m, (0.03, y - 0.105, z + 0.895), (0.36, y + 0.110, h + 0.135), 0.030)
    rbox(zone, "laque", (0.06, y - 0.110, h + 0.030), (0.24, y - 0.103, h + 0.105), 0.002, 1)
    for x, q, r in ((0.095, "rouge", 0.016), (0.150, "ledvert", 0.012), (0.205, "noir", 0.017)):
        cylindre(zone, q, (x, y - 0.110, h + 0.068), (x, y - 0.124, h + 0.068), r, 14)
    rbox(zone, "laquenoire", (0.075, y - 0.1085, h - 0.070), (0.175, y - 0.103, h - 0.025), 0.001, 1)  # afficheur de vitesse
    colle(zone, "tour", (0.285, y - 0.1056, h + 0.045), 0.085)
    volant(zone, (-0.005, y, h), 0.075, "x", -1, "acier")
    cylindre(zone, "noir", (0.06, -0.15, z + 0.63), (0.33, -0.15, z + 0.63), 0.085, 22)  # moteur, sous la poupée
    rbox(zone, m, (0.335, -0.235, z + 0.52), (0.375, -0.075, h - 0.04), 0.012)
    part("travail", "mandrin et pièce en cours", "equipement")
    revolution(zone, "acier", "x", (0, y, h), [(0.36, 0.024), (0.385, 0.026), (0.387, 0.050), (0.440, 0.052), (0.442, 0.040)], 28)
    for i in range(4):
        q = i * pi / 2 + 0.5
        rbox(zone, "acier", (0.440, y + 0.026 * math.cos(q) - 0.012, h + 0.026 * math.sin(q) - 0.012), (0.462, y + 0.026 * math.cos(q) + 0.012, h + 0.026 * math.sin(q) + 0.012), 0.002, 1)
    P = [(0.455, 0.030), (0.505, 0.031), (0.512, 0.024), (0.520, 0.036), (0.540, 0.041), (0.560, 0.036), (0.566, 0.024), (0.574, 0.025), (0.600, 0.034), (0.650, 0.042), (0.700, 0.041), (0.760, 0.033), (0.830, 0.026), (0.866, 0.023), (0.874, 0.034), (0.890, 0.038), (0.906, 0.034), (0.914, 0.022), (0.930, 0.030), (0.990, 0.031), (1.050, 0.031)]
    revolution(zone, "chene", "x", (0, y, h), P, 30)  # un balustre
    part("contrepointe", "poupée mobile, éventail et porte-outil", "equipement")
    rbox(zone, m, (1.155, y - 0.075, z + 0.895), (1.365, y + 0.080, h - 0.050), 0.022)
    revolution(zone, m, "x", (0, y, h), [(1.150, 0.044), (1.156, 0.052), (1.352, 0.052), (1.358, 0.044)], 24)
    revolution(zone, "acier", "x", (0, y, h), [(1.047, 0.0015), (1.078, 0.013), (1.084, 0.022), (1.152, 0.022)], 18)
    volant(zone, (1.405, y, h), 0.070, "x", 1, "acier")
    barre(zone, (1.25, y - 0.075, z + 0.935), (1.25, y - 0.170, z + 0.985), "acier", 0.009, 8)
    lathe(zone, "noir", [(0.0001, -0.018), (0.013, -0.011), (0.018, 0), (0.013, 0.011), (0.0001, 0.018)], (1.25, y - 0.170, z + 0.985), 12)
    rbox(zone, m, (0.700, y - 0.225, z + 0.895), (0.785, y + 0.060, z + 0.935), 0.010, 1)
    cylindre(zone, m, (0.742, y - 0.150, z + 0.935), (0.742, y - 0.150, z + 0.985), 0.028, 18)
    cylindre(zone, "acier", (0.742, y - 0.150, z + 0.985), (0.742, y - 0.150, h - 0.045), 0.012, 12)
    rbox(zone, "acier", (0.560, y - 0.162, h - 0.050), (0.925, y - 0.120, h - 0.012), 0.008)
    part(None)
    solid(zone, 0, -0.50, w, 0, 0, 1.24)


@gen
def outils_tour(zone, z, w=0.86, n=7):
    """râtelier mural des gouges, planes et bédanes, manches vers le bas, dans des encoches ouvertes devant ; z = bas du râtelier"""
    for q in (0.03, 0.30):
        rbox(zone, "chene", (0, -0.052, z + q), (w, 0, z + q + 0.028), 0.004, 1)
    for i in range(n):
        x, l = w * (i + 0.5) / n, 0.20 + 0.025 * ((i * 3) % 4)
        sweep(zone, "chenefonce" if i % 3 else "chene", [(x, -0.052, z + 0.005 + q) for q in (0.0, 0.02, 0.10, 0.19, 0.27, 0.285)], [0.010, 0.016, 0.014, 0.018, 0.015, 0.012], 12)
        cylindre(zone, "laiton", (x, -0.052, z + 0.285), (x, -0.052, z + 0.312), 0.0125, 12)
        rbox(zone, "acier", (x - 0.009, -0.057, z + 0.31), (x + 0.009, -0.047, z + 0.31 + l), 0.002, 1)
    solid(zone, 0, -0.08, w, 0, 1.2, 1.9)


@gen
def etabli_menuisier(zone, z, w=1.62, p=0.70, h=0.92):
    """établi de menuisier en hêtre : plateau épais percé de trous de valet, presse de bout, piétement et tablette basse ; long bord en façade"""
    part("plateau", "plateau, piétement et tablette", "mobilier")
    lamelles(zone, w, p, z + h - 0.075, z + h, round(p / 0.058))
    for i in range(9):  # trous de valet, le long du bord avant
        lathe(zone, "joint", [(0.0125, 0.0006), (0.0001, 0.0006)], (0.14 + 0.165 * i, -p + 0.10, z + h), 14)
    for x in (0.12, w - 0.21):
        for y in (-p + 0.06, -0.15):
            rbox(zone, "chene", (x, y, z), (x + 0.09, y + 0.09, z + h - 0.075), 0.005, 1)
        rbox(zone, "chene", (x + 0.02, -p + 0.15, z + 0.13), (x + 0.07, -0.15, z + 0.22), 0.004, 1)
    for y in (-p + 0.08, -0.13):
        rbox(zone, "chene", (0.21, y, z + 0.14), (w - 0.21, y + 0.045, z + 0.23), 0.004, 1)
    rbox(zone, "chene", (0.14, -p + 0.12, z + 0.225), (w - 0.14, -0.12, z + 0.245), 0.003, 1)
    part("presse", "presse et valet", "equipement")
    rbox(zone, "chene", (0.10, -p - 0.085, z + h - 0.150), (0.42, -p - 0.035, z + h - 0.004), 0.006)
    for x in (0.16, 0.36):
        cylindre(zone, "acier", (x, -p - 0.045, z + h - 0.105), (x, -p + 0.02, z + h - 0.105), 0.011, 10)
    cylindre(zone, "acier", (0.26, -p - 0.140, z + h - 0.085), (0.26, -p + 0.02, z + h - 0.085), 0.014, 12)
    cylindre(zone, "chenefonce", (0.13, -p - 0.128, z + h - 0.085), (0.39, -p - 0.128, z + h - 0.085), 0.011, 10)
    part("ouvrage", "rabot, maillet, serre-joints et pièces en cours", "decoration")
    q = z + h
    rbox(zone, "chene", (0.60, -0.30, q), (1.36, -0.13, q + 0.027), 0.002, 1)
    rbox(zone, "bardage", (0.66, -0.29, q + 0.027), (1.28, -0.16, q + 0.054), 0.002, 1)
    rbox(zone, "chenefonce", (0.72, -0.52, q), (0.96, -0.455, q + 0.055), 0.008)  # rabot
    rbox(zone, "acier", (0.82, -0.515, q + 0.050), (0.835, -0.460, q + 0.105), 0.002, 1)
    sweep(zone, "chene", [(0.90, -0.488, q + 0.055), (0.905, -0.488, q + 0.095), (0.925, -0.488, q + 0.120)], [0.016, 0.013, 0.010], 10)
    cylindre(zone, "chene", (1.10, -0.47, q + 0.024), (1.33, -0.40, q + 0.012), 0.012, 10)  # maillet
    rbox(zone, "chenefonce", (1.03, -0.545, q), (1.11, -0.415, q + 0.062), 0.008, 1, 0.3)
    for i in range(3):  # serre-joints rangés sur la tablette
        rbox(zone, "acier", (0.28, -0.52 + 0.06 * i, z + 0.246), (1.18, -0.512 + 0.06 * i, z + 0.272), 0.001, 1)
        for x in (0.30, 0.98 - 0.06 * i):
            rbox(zone, "rouge", (x, -0.535 + 0.06 * i, z + 0.246), (x + 0.03, -0.497 + 0.06 * i, z + 0.315), 0.004, 1)
    part(None)
    solid(zone, 0, -p, w, 0, 0, 1.0)
    solid(zone, 0.10, -p - 0.10, 0.42, -p, 0.7, 0.94)


# ---------------------------------------------------------------- établi, outillage et rangements
def etau_etabli(zone: str, e: float, y: float, z: float, m: str = "bleumachine", ouvert: float = 0.030) -> None:
    """étau de 125 mm sur socle tournant, axe x=e, centre du socle en y, posé à l'altitude z ; les mors passent devant le bord de l'établi : une pièce longue y pend"""
    lathe(zone, m, [(0.075, 0), (0.075, 0.014), (0.070, 0.019), (0.052, 0.024), (0.050, 0.034)], (e, y, z), 28)
    for q in (0.5, 2.6, 4.7):
        cylindre(zone, "acier", (e + 0.062 * math.cos(q), y + 0.062 * math.sin(q), z + 0.018), (e + 0.062 * math.cos(q), y + 0.062 * math.sin(q), z + 0.027), 0.008, 6)
    loft(zone, m, [(e, y, z + 0.030, 0.040, 0.048, 3), (e, y - 0.006, z + 0.052, 0.036, 0.044, 3), (e, y - 0.020, z + 0.082, 0.040, 0.046, 3.5), (e, y - 0.040, z + 0.106, 0.056, 0.036, 6), (e, y - 0.050, z + 0.122, 0.0625, 0.030, 9), (e, y - 0.052, z + 0.153, 0.0625, 0.027, 9)], 28)  # corps et mors fixe
    rbox(zone, m, (e - 0.030, y - 0.030, z + 0.104), (e + 0.030, y + 0.046, z + 0.136), 0.007)  # enclume
    a = y - 0.079 - 0.012 - ouvert - 0.012  # nu arrière du mors mobile
    rbox(zone, m, (e - 0.0225, a - 0.040, z + 0.046), (e + 0.0225, y - 0.010, z + 0.091), 0.005)  # coulisseau
    loft(zone, m, [(e, a - 0.030, z + 0.036, 0.030, 0.026, 3), (e, a - 0.030, z + 0.070, 0.036, 0.030, 3), (e, a - 0.024, z + 0.104, 0.054, 0.028, 6), (e, a - 0.022, z + 0.122, 0.0625, 0.022, 9), (e, a - 0.020, z + 0.153, 0.0625, 0.020, 9)], 28)
    for q, s in ((y - 0.079, -1), (a, 1)):  # mors rapportés en acier, une vis à chaque bout
        rbox(zone, "acier", (e - 0.0625, min(q, q + s * 0.012), z + 0.126), (e + 0.0625, max(q, q + s * 0.012), z + 0.154), 0.0012, 1)
    revolution(zone, m, "y", (e, 0, z + 0.068), [(a - 0.050, 0.027), (a - 0.066, 0.025), (a - 0.070, 0.019)], 20)
    cylindre(zone, "acier", (e, a - 0.068, z + 0.068), (e, a - 0.098, z + 0.068), 0.011, 14)
    revolution(zone, "acier", "y", (e, 0, z + 0.068), [(a - 0.094, 0.014), (a - 0.097, 0.0165), (a - 0.121, 0.0165), (a - 0.124, 0.013)], 18)
    b, c, s = a - 0.109, math.cos(0.42), math.sin(0.42)  # levier : il a glissé vers le bas, comme toujours
    p, q = (e - 0.078 * c, b, z + 0.068 + 0.078 * s), (e + 0.142 * c, b, z + 0.068 - 0.142 * s)
    cylindre(zone, "acier", p, q, 0.006, 10)
    for o in (p, q):
        lathe(zone, "acier", [(0.0001, -0.010), (0.0075, -0.007), (0.010, 0), (0.0075, 0.007), (0.0001, 0.010)], o, 12)


def lamelles(zone: str, w: float, p: float, z0: float, z1: float, n: int, m: str = "chene") -> None:
    """plateau d'établi en bois massif : n lamelles collées côte à côte, chacune avec son fil ; joints de 0,3 mm"""
    for i in range(n):
        rbox(zone, m, (0, -p + p * i / n + 0.00015, z0), (w, -p + p * (i + 1) / n - 0.00015, z1), 0.0011 if 0 < i < n - 1 else 0.003, 1)


@gen
def etabli(zone, z, w=2.40, p=0.65, h=0.92, tiroirs=(0.05, 0.65), etau=2.08):
    """établi lourd : plateau épais, piétement en acier, bloc de tiroirs et étau ; tiroirs = (x0, x1), etau = abscisse de l'étau"""
    part("plateau", "plateau et piétement", "mobilier")
    lamelles(zone, w, p, z + h - 0.055, z + h, round(p / 0.058))
    for x in (0.0, w - 0.06):
        for y in (-p + 0.05, -0.10):
            rbox(zone, "noir", (x, y, z), (x + 0.06, y + 0.05, z + h - 0.055), 0.004, 1)
        rbox(zone, "noir", (x + 0.01, -p + 0.10, z + 0.10), (x + 0.05, -0.10, z + 0.14), 0.004, 1)
    rbox(zone, "noir", (0.06, -0.09, z + h - 0.135), (w - 0.06, -0.06, z + h - 0.055), 0.004, 1)
    part("tiroirs", "bloc de cinq tiroirs", "mobilier")
    a, b = tiroirs
    rbox(zone, "laquev", (a, -p + 0.06, z + 0.09), (b, -0.05, z + h - 0.06), 0.006, 1)
    H = [0.10, 0.31, 0.48, 0.61, 0.73, h - 0.07]
    for i, (q0, q1) in enumerate(zip(H, H[1:])):
        d = 0.024 if i == 3 and w > 2 else 0.0  # un tiroir mal refermé
        facade(zone, "laquev", a, b, z + q0, z + q1, -p + 0.036 - d)
        poignee_h(zone, a, b, -p + 0.036 - d, z + q1 - 0.035, "inox")
        if d:
            rbox(zone, "bac", (a + 0.014, -p + 0.056 - d, z + q0 + 0.014), (b - 0.014, -p + 0.064, z + q1 - 0.030), 0.002, 1)
    part("etau", "étau à mors parallèles", "equipement")
    etau_etabli(zone, etau, -p + 0.079, z + h)
    part(None)
    solid(zone, 0, -p, w, 0, 0, 1.0)


def crochet(zone: str, x: float, y: float, z: float, l: float = 0.026) -> None:
    """crochet de panneau perforé : la tige sort du plan y, son bout remonte"""
    sweep(zone, "inox", [(x, y, z), (x, y - l, z), (x, y - l - 0.004, z + 0.003), (x, y - l - 0.005, z + 0.011)], 0.0024, 6)


def cle_mixte(zone: str, l: float, k: float) -> None:
    """clé mixte de longueur l, pendue par son œil à l'origine, fourche en bas ; k = échelle des têtes"""
    e, r = 0.0032, 0.0165 * k
    tourne(zone, "inox", [(r * 0.62, -e), (r, -e * 0.7), (r, e * 0.7), (r * 0.62, e), (r * 0.62, -e)], (0, 0, 0), (0, -1, 0), 18)
    rbox(zone, "inox", (-0.0052 * k, -e * 0.62, -l + r * 0.9), (0.0052 * k, e * 0.62, -r * 0.86), 0.0015, 1)
    A = np.linspace(-pi / 2 + 0.26 + 0.62, 1.5 * pi + 0.26 - 0.62, 15)  # tête à fourche, ouverte de biais
    P = [(1.18 * r * math.cos(a), 1.12 * r * math.sin(a)) for a in A]
    d, n_ = (math.sin(0.26), -math.cos(0.26)), (math.cos(0.26), math.sin(0.26))
    P += [(n_[0] * s * r * 0.60 + d[0] * t_ * r, n_[1] * s * r * 0.60 + d[1] * t_ * r) for s, t_ in ((-1, 0.10), (0, -0.16), (1, 0.10))]
    n = len(P)
    vs = [(p, y_, q - l) for y_ in (-e, e) for p, q in P]
    add(zone, "inox", vs, plein(vs, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]), ang=35)


@gen
def panneau_outils(zone, z, w=1.70, h=0.80, m="laquev"):
    """panneau mural et outils à main accrochés ; z = bas du panneau"""
    part("panneau", "panneau", "mobilier")
    rbox(zone, m, (0, -0.020, z), (w, 0, z + h), 0.004, 1)
    for i in (1, 2):
        rbox(zone, "inox", (0.02, -0.027, z + h * i / 3 - 0.006), (w - 0.02, -0.020, z + h * i / 3 + 0.006), 0.002, 1)
    part("outils", "clés, marteaux, serre-joints, scies, tournevis et pinces", "decoration")
    y = -0.032
    for i in range(9):  # clés plates
        x, l, k = 0.07 + 0.045 * i, 0.25 - 0.016 * i, 1 - 0.045 * i
        crochet(zone, x, y + 0.012, z + h - 0.050 + 0.006 * k)
        if i == 6:  # celle-ci n'est pas à sa place : elle sert
            continue
        with penche((x, y, z + h - 0.050), ry=(0.022, -0.014, 0.030, -0.026, 0.010, -0.018, 0, 0.024, -0.030)[i]):
            cle_mixte(zone, l, k)
    for i, (l, q) in enumerate(((0.30, "noir"), (0.27, "noir"), (0.33, "jaune"))):  # marteaux et maillet
        x = 0.55 + 0.12 * i
        for s in (-1, 1):  # la tête repose sur deux crochets
            crochet(zone, x + s * 0.024, y + 0.012, z + h - 0.088, 0.040)
        with penche((x, y - 0.012, z + h - 0.070), ry=(0.030, -0.022, 0.018)[i]):
            sweep(zone, "chene", [(0, 0, -q_ * l) for q_ in (0.0, 0.25, 0.55, 0.85, 1.0)], [0.0105, 0.0095, 0.0125, 0.0145, 0.0120], 12)
            if i < 2:  # marteaux : table carrée d'un côté, panne de l'autre
                rbox(zone, "acier", (-0.014, -0.014, -0.016), (0.014, 0.014, 0.018), 0.003, 1)
                sweep(zone, "acier", [(-0.012, 0, 0), (-0.030, 0, 0), (-0.034, 0, 0), (-0.056, 0, 0)], [0.013, 0.011, 0.0145, 0.0145], 12)
                sweep(zone, "acier", [(0.012, 0, 0), (0.030, 0, -0.001), (0.058, 0, -0.006)], [0.011, 0.0095, 0.004], 10)
            else:
                cylindre(zone, q, (-0.052, 0, 0), (0.052, 0, 0), 0.022, 16)
    for i, l in enumerate((0.62, 0.62, 0.46, 0.46)):  # serre-joints
        x = 0.93 + 0.085 * i
        rbox(zone, "inox", (x - 0.010, y - 0.004, z + h - 0.06 - l), (x + 0.010, y + 0.004, z + h - 0.06), 0.001, 1)
        crochet(zone, x, y + 0.012, z + h - 0.062, 0.030)
        for d in (0.03, 0.62 * l):
            rbox(zone, "rouge", (x - 0.013, y - 0.085, z + h - 0.06 - d - 0.028), (x + 0.013, y + 0.004, z + h - 0.06 - d), 0.004, 1)
        cylindre(zone, "noir", (x, y - 0.072, z + h - 0.06 - 0.62 * l - 0.03), (x, y - 0.072, z + h - 0.06 - 0.62 * l - 0.14), 0.011, 8)
    for i, (L_, q) in enumerate(((0.42, 0.115), (0.34, 0.095))):  # scies à main
        x, zz = w - 0.40, z + h - 0.10 - 0.19 * i
        vs = [(x + u, y + v, zz + s) for v in (-0.0015, 0.0015) for u, s in ((0, -q), (0, 0), (L_ - 0.05, -0.030), (L_ - 0.05, -0.062))]
        fs = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        add(zone, "inox", vs, plein(vs, fs), ang=30)
        rbox(zone, "chene", (x - 0.085, y - 0.014, zz - q - 0.006), (x + 0.018, y + 0.014, zz + 0.010), 0.016)
    for i in range(8):  # tournevis
        x, l = 0.08 + 0.052 * i, 0.15 - 0.010 * (i % 4)
        cylindre(zone, ("rouge", "jaune", "bleu", "noir")[i % 4], (x, y - 0.006, z + 0.255), (x, y - 0.006, z + 0.345), 0.0135, 10)
        barre(zone, (x, y - 0.006, z + 0.255), (x, y - 0.006, z + 0.255 - l), "inox", 0.0035)
    for i, q in enumerate(("rouge", "bleu", "noir", "rouge")):  # pinces
        x = 0.56 + 0.095 * i
        for s in (-1, 1):
            sweep(zone, q, [(x, y - 0.006, z + 0.250), (x + s * 0.024, y - 0.006, z + 0.200), (x + s * 0.014, y - 0.006, z + 0.110)], 0.0075, 6)
        rbox(zone, "inox", (x - 0.013, y - 0.012, z + 0.245), (x + 0.013, y, z + 0.305), 0.005, 1)
    rbox(zone, "jaune", (w - 0.72, y - 0.012, z + 0.075), (w - 0.10, y + 0.010, z + 0.135), 0.004, 1)  # niveau
    cylindre(zone, "ledvert", (w - 0.43, y - 0.0125, z + 0.105), (w - 0.39, y - 0.0125, z + 0.105), 0.006, 8)
    for a, b in (((0.06, 0.05), (0.42, 0.075)), ((0.06, 0.05), (0.085, 0.13))):  # équerre
        rbox(zone, "inox", (a[0], y - 0.003, z + a[1]), (b[0], y + 0.003, z + b[1]), 0.001, 1)
    part(None)
    solid(zone, 0, -0.10, w, 0, 1.15, 2.0)


@gen
def tapis_pastilles(zone, x0, y0, x1, y1, z, h=0.014, b=0.040):
    """tapis en caoutchouc à pastilles, bords biseautés sur 4 cm"""
    e = MAT["tapis"]["scale"]
    P = [(x0, y0, z + 0.001), (x1, y0, z + 0.001), (x1, y1, z + 0.001), (x0, y1, z + 0.001), (x0 + b, y0 + b, z + h), (x1 - b, y0 + b, z + h), (x1 - b, y1 - b, z + h), (x0 + b, y1 - b, z + h)]
    poly(zone, "tapis", (x0 + b, y0 + b, z + h), (1, 0, 0), (0, 1, 0), [(0, 0), (x1 - x0 - 2 * b, 0), (x1 - x0 - 2 * b, y1 - y0 - 2 * b), (0, y1 - y0 - 2 * b)], lm=1)
    for i in range(4):
        j = (i + 1) % 4
        a, c = V(P[i]), V(P[j])
        n = max(1, round((c - a).length / 0.10))
        vs = [tuple(V(p).lerp(V(q), k / n)) for p, q in ((P[i], P[j]), (P[4 + i], P[4 + j])) for k in range(n + 1)]
        add(zone, "caoutchouc", vs, [(k, k + 1, n + 2 + k, n + 1 + k) for k in range(n)], ang=30)


@gen
def copeaux(zone, x, y, rx, ry, z, n, graine):
    """copeaux de bois frisés tombés autour de (x, y), plus serrés au centre"""
    rnd = random.Random(graine)
    for _ in range(n):
        a, d = rnd.uniform(0, 2 * pi), rnd.gauss(0, 0.55)
        cx, cy, q = x + rx * d * math.cos(a), y + ry * rnd.gauss(0, 0.55) * math.sin(a), rnd.uniform(0, 2 * pi)
        r, l, t = rnd.uniform(0.003, 0.0085), rnd.uniform(0.005, 0.014), rnd.uniform(2.2, 7.5)
        k, pas = max(4, int(t / 0.85)), rnd.uniform(0.0, 0.004)
        vs = [(s * l / 2 + pas * u, r * (1 + 0.09 * u) * math.sin(u), r * (1 + 0.09 * t) - r * (1 + 0.09 * u) * math.cos(u) + 0.0004) for u in np.linspace(0, t, k + 1) for s in (-1, 1)]
        add(zone, "lambris" if rnd.random() < 0.45 else "chene", xf(vs, (cx, cy, z), q), [f for i in range(k) for f in ((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2), (2 * i + 2, 2 * i + 3, 2 * i + 1, 2 * i))[: 1 if FIN else 2]], ang=70)  # images : une seule face, deux faces confondues se font de l'ombre


@gen
def visserie(zone, z, w=0.80, p=0.34, h=1.96, colonnes=5):
    """rayonnage étroit : bacs de visserie par taille, mallettes d'outils électroportatifs en haut"""
    N_ = (0.10, 0.44, 0.68, 0.90, 1.12, 1.34, 1.66)
    for x in (0.0, w - 0.03):
        for y in (-p, -0.03):
            rbox(zone, "noir", (x, y, z), (x + 0.03, y + 0.03, z + h), 0.002, 1)
    for q in N_:
        rbox(zone, "bac", (0.003, -p + 0.003, z + q), (w - 0.003, -0.003, z + q + 0.018), 0.002, 1)
    rnd, d = random.Random(12), (w - 0.07) / colonnes
    for q in N_[1:5]:
        for i in range(colonnes):
            a = 0.035 + d * i
            rbox(zone, ("bleu", "bac", "joint", "bac")[N_.index(q) - 1], (a + 0.004, -p + 0.012, z + q + 0.018), (a + d - 0.004, -0.05, z + q + 0.135), 0.006, 1)
            colle(zone, f"bac{(N_.index(q) - 1) * colonnes + i}", (a + d / 2, -p + 0.0114, z + q + 0.075), d - 0.056)
    for x0, x1, q, l, m in ((0.05, 0.40, N_[5], 0.115, "laquev"), (0.05, 0.40, N_[5] + 0.118, 0.115, "noir"), (0.44, 0.76, N_[5], 0.20, "bleu"), (0.06, 0.42, N_[6], 0.13, "rouge"), (0.46, 0.75, N_[6], 0.22, "joint"), (0.04, 0.38, N_[0], 0.24, "joint"), (0.42, 0.76, N_[0], 0.20, "laque")):
        rbox(zone, m, (x0, -p + 0.02, z + q + 0.018), (x1, -0.04, z + q + 0.018 + l), 0.012)
        rbox(zone, "noir", ((x0 + x1) / 2 - 0.06, -p + 0.008, z + q + 0.018 + l * 0.60), ((x0 + x1) / 2 + 0.06, -p + 0.021, z + q + 0.018 + l * 0.60 + 0.022), 0.004, 1)
    solid(zone, 0, -p, w, 0, 0, h)


@gen
def ratelier_long(zone, z, w, p=0.30, etages=(0.0, 0.17), consoles=3, contenu="barres"):
    """consoles murales pour les longueurs, z = dessous du premier bras ; contenu : barres (profilés, tubes) ou planches"""
    H = etages[-1] + 0.12
    for i in range(consoles):
        x = 0.10 + (w - 0.23) * i / (consoles - 1)
        rbox(zone, "noir", (x, -0.022, z - 0.10), (x + 0.03, 0, z + H), 0.003, 1)
        for q in etages:
            rbox(zone, "noir", (x, -p, z + q), (x + 0.03, -0.015, z + q + 0.022), 0.003, 1)
            rbox(zone, "noir", (x, -p, z + q + 0.022), (x + 0.03, -p + 0.012, z + q + 0.050), 0.003, 1)
    rnd = random.Random(31)
    for k, q in enumerate(etages):
        y, b = -p + 0.03, z + q + 0.022
        while y < -0.05:
            if contenu == "barres":
                r, l = rnd.choice((0.009, 0.012, 0.016)), w * rnd.uniform(0.72, 0.98)
                cylindre(zone, rnd.choice(["inox", "inox", "bac", "laiton", "cuivre"]), ((w - l) / 2, y + r, b + r), ((w + l) / 2, y + r, b + r), r, 10)
                y += 2 * r + rnd.uniform(0.006, 0.018)
            else:
                e, l = rnd.choice((0.10, 0.12, 0.145)), w * rnd.uniform(0.80, 0.99)
                for j in range(rnd.choice((1, 2, 3))):
                    rbox(zone, rnd.choice(["chene", "bardage"]) if k == 0 else rnd.choice(["laque", "chene"]), ((w - l) / 2, y, b + 0.028 * j), ((w + l) / 2, min(y + e, -0.025), b + 0.028 * j + 0.026), 0.002, 1)
                y += e + 0.010
    solid(zone, 0, -p, w, 0, z, z + H)


@gen
def coffre_roulant(zone, x, y, z, w=0.72, p=0.44):
    """châssis à roulettes et poignée pour le coffre à outils, centré en (x, y), façade vers -y"""
    rbox(zone, "noir", (x - w / 2, y - p / 2, z + 0.095), (x + w / 2, y + p / 2, z + 0.130), 0.008, 1)
    for a in (-1, 1):
        for b in (-1, 1):
            cylindre(zone, "caoutchouc", (x + a * (w / 2 - 0.07) - 0.014, y + b * (p / 2 - 0.06), z + 0.046), (x + a * (w / 2 - 0.07) + 0.014, y + b * (p / 2 - 0.06), z + 0.046), 0.046, 16)
            rbox(zone, "bac", (x + a * (w / 2 - 0.07) - 0.022, y + b * (p / 2 - 0.06) - 0.018, z + 0.05), (x + a * (w / 2 - 0.07) + 0.022, y + b * (p / 2 - 0.06) + 0.018, z + 0.096), 0.004, 1)
    solid(zone, x - w / 2, y - p / 2, x + w / 2, y + p / 2, 0, 0.80)


@gen
def bac_laver(zone, z, w=0.60, p=0.50):
    """timbre d'office mural profond, mitigeur, étagère et dosseret : mains, chaînes, pinceaux et bottes"""
    b, e, h = z + 0.86, 0.022, 0.30
    rbox(zone, "ceram", (0, -p, b - h), (w, 0, b - h + e), 0.008)
    for q0, q1 in (((0, -p), (w, -p + e)), ((0, -e), (w, 0)), ((0, -p + e), (e, -e)), ((w - e, -p + e), (w, -e))):
        rbox(zone, "ceram", (*q0, b - h + e), (*q1, b), 0.007)
    lathe(zone, "inox", [(0.034, 0), (0.034, 0.003), (0.0001, 0.002)], (w / 2, -p / 2, b - h + e), 18)
    rbox(zone, "ceram", (0, -0.012, b + 0.02), (w, 0, b + 0.46), 0.003, 1)
    for x, m in ((w / 2 - 0.075, "rouge"), (w / 2 + 0.075, "bleu")):
        cylindre(zone, "laiton", (x, -0.012, b + 0.18), (x, -0.055, b + 0.18), 0.014, 10)
        cylindre(zone, m, (x, -0.055, b + 0.18), (x, -0.070, b + 0.18), 0.016, 10)
    cylindre(zone, "laiton", (w / 2 - 0.095, -0.058, b + 0.18), (w / 2 + 0.095, -0.058, b + 0.18), 0.012, 10)
    sweep(zone, "laiton", coude([(w / 2, -0.058, b + 0.18), (w / 2, -0.058, b + 0.32), (w / 2, -0.26, b + 0.32), (w / 2, -0.26, b + 0.24)], 0.06), 0.010, 10)
    tuyau(zone, "laque", [(w / 2, -p / 2, b - h), (w / 2, -p / 2, b - h - 0.16), (w / 2, -0.015, b - h - 0.16)], 0.021, 10, 0.05)
    for x in (0.05, w - 0.08):
        rbox(zone, "noir", (x, -p + 0.06, b - h - 0.035), (x + 0.03, 0, b - h), 0.004, 1)
        sweep(zone, "noir", [(x + 0.015, -p + 0.10, b - h - 0.03), (x + 0.015, -0.01, b - h - 0.26)], 0.011, 8)
    rbox(zone, "inox", (0.030, -0.105, b + 0.014), (0.130, -0.010, b + 0.020), 0.002, 1)  # tablette du savon
    rbox(zone, "vert", (0.05, -0.085, b + 0.02), (0.11, -0.030, b + 0.15), 0.012)  # savon d'atelier
    cylindre(zone, "blanc", (w - 0.13, -0.075, b + 0.40), (w - 0.13 + 0.10, -0.075, b + 0.40), 0.055, 24)
    cylindre(zone, "pages", (w - 0.131, -0.075, b + 0.40), (w - 0.029, -0.075, b + 0.40), 0.020, 14)  # mandrin du rouleau, porté par deux pattes
    for x in (w - 0.138, w - 0.022):
        barre(zone, (x, -0.075, b + 0.40), (x, -0.010, b + 0.412), "inox", 0.0045, 8)
    barre(zone, (w - 0.140, -0.075, b + 0.40), (w - 0.020, -0.075, b + 0.40), "inox", 0.0045, 8)
    solid(zone, 0, -p, w, 0, 0.3, 0.95)


@gen
def trousse_secours(zone, z, w=0.30, h=0.30):
    """armoire à pharmacie murale, croix verte"""
    rbox(zone, "blanc", (0, -0.11, z), (w, 0, z + h), 0.008)
    cx, cz = w / 2, z + h / 2
    for x0, x1, z0, z1 in ((-0.082, 0.082, -0.028, 0.028), (-0.028, 0.028, 0.028, 0.082), (-0.028, 0.028, -0.082, -0.028)):
        box(zone, "vert", (cx + x0, -0.1125, cz + z0), (cx + x1, -0.110, cz + z1), skip="N", lm=0.3)


@gen
def tenue(zone, z, w=0.42):
    """patères de l'atelier : blouse, casque antibruit et lunettes"""
    rbox(zone, "chene", (0, -0.022, z + 1.70), (w, 0, z + 1.79), 0.004, 1)
    for x in (0.10, w - 0.09):
        cylindre(zone, "noir", (x, -0.02, z + 1.745), (x, -0.075, z + 1.755), 0.008, 8)
    manteau(zone, 0.10, -0.062, z + 1.760, "toilebleue", 0.82, 4)
    x = w - 0.09
    sweep(zone, "noir", [(x + 0.075 * math.cos(q), -0.070, z + 1.685 + 0.085 * math.sin(q)) for q in np.linspace(-0.15, pi + 0.15, 15)], 0.007, 6)
    for s in (-1, 1):
        rbox(zone, "jaune", (x + s * 0.075 - 0.024, -0.112, z + 1.615), (x + s * 0.075 + 0.024, -0.030, z + 1.705), 0.018)


@gen
def rayonnant(x0, y0, x1, y1, z, zone="G"):
    """panneau rayonnant électrique affleurant sous plafond : chauffe sans souffler la poussière"""
    box(zone, "blanc", (x0, y0, z - 0.032), (x1, y1, z), skip="T", lm=0.4, grp="plaf")
    box(zone, "laque", (x0 + 0.02, y0 + 0.02, z - 0.0335), (x1 - 0.02, y1 - 0.02, z - 0.032), skip="TNSEW", lm=0.4, grp="plaf")


# ---------------------------------------------------------------- menuiseries
@gen
def porte_atelier(id, a, b, h, y, zone="G"):
    """porte vitrée isolée au rythme de l'existante : un vantail de service (1/3) et un double (2/3), vers l'extérieur ;
    panneau plein en bas, verre dépoli à hauteur d'yeux, verre clair au-dessus"""
    e = 0.05
    for p, q in ((a, a + e), (b - e, b)):
        box(zone, "bac", (p, y - 0.03, 0), (q, 0.20, h - e), skip="B", lm=0.5)
    box(zone, "bac", (a, y - 0.03, h - e), (b, 0.20, h), lm=0.5)
    u0, L = a + e + 0.004, (b - a - 2 * e - 0.008) / 3
    top, mi, bas = h - e - 0.008, 1.64, 0.92
    for k, (i0, i1, piv, ang) in enumerate(((0, 1, u0 + 0.002, -95), (1, 3, u0 + 3 * L - 0.002, 95))):
        with dyn(f"{id}{k}", zone, (piv, y - 0.028, 0), ang, False, f"{id}{1 - k}"):
            part(f"vantail-{k + 1}", f"vantail {k + 1}", "porte")
            for i in range(i0, i1):
                p, q = u0 + L * i + 0.002, u0 + L * (i + 1) - 0.002
                for v0, v1, z0, z1 in ((p, p + 0.055, 0.02, top), (q - 0.055, q, 0.02, top), (p + 0.055, q - 0.055, 0.02, 0.10), (p + 0.055, q - 0.055, bas - 0.04, bas + 0.03), (p + 0.055, q - 0.055, mi - 0.022, mi + 0.022), (p + 0.055, q - 0.055, top - 0.07, top)):
                    rbox(zone, "bac", (v0, y - 0.028, z0), (v1, y + 0.028, z1), 0.004, 1)
                for v0, v1, z0, z1 in ((p, q, 0.002, 0.02), (p, q, top, h - e - 0.001), (a + e + 0.001 if i == 0 else p - 0.004, p, 0.002, h - e - 0.001), *([(q, b - e - 0.001, 0.002, h - e - 0.001)] if i == 2 else [])):
                    box(zone, "joint", (v0, y - 0.006, z0), (v1, y + 0.006, z1), lm=0.2)  # joints : aucun jour autour des vantaux
                rbox(zone, "volet", (p + 0.055, y - 0.020, 0.10), (q - 0.055, y + 0.020, bas - 0.04), 0.003, 1)
                for r in range(1, 5):
                    v = p + 0.055 + (q - p - 0.11) * r / 5
                    box(zone, "joint", (v - 0.003, y - 0.0212, 0.105), (v + 0.003, y + 0.0212, bas - 0.045), skip="TBEW", lm=0.3)
                for z0, z1, d in ((bas + 0.03, mi - 0.022, True), (mi + 0.022, top - 0.07, False)):
                    specials.append(dict(kind="glass", zone=zone, dyn=f"{id}{k}", frost=d, P=[(p + 0.055, y, z0), (q - 0.055, y, z0), (q - 0.055, y, z1), (p + 0.055, y, z1)]))
            if k == 0:  # entrée d'air réglable au bas du vantail de service
                m = (u0 + u0 + L) / 2
                box(zone, "bac", (m - 0.17, y - 0.0235, 0.14), (m + 0.17, y + 0.0235, 0.27), lm=0.5)
                for r in range(4):
                    box(zone, "joint", (m - 0.15, y - 0.0245, 0.155 + r * 0.027), (m + 0.15, y + 0.0245, 0.168 + r * 0.027), skip="TBEW", lm=0.2)
            hx, s_ = (u0 + L - 0.030, -1) if k == 0 else (u0 + L + 0.030, 1)
            for t_ in (-1, 1):
                rbox(zone, "noir", (hx - 0.016, y + min(t_ * 0.028, t_ * 0.034), 0.93), (hx + 0.016, y + max(t_ * 0.028, t_ * 0.034), 1.13), 0.003, 1)
                sweep(zone, "noir", [(hx, y + t_ * 0.034, 1.06), (hx, y + t_ * 0.075, 1.06), (hx + s_ * 0.115, y + t_ * 0.075, 1.06)], 0.009, 8)
    part(None)
    solids.append(dict(door=f"{id}0", r=[a, y - 0.10, b, y + 0.10, 0, h]))
