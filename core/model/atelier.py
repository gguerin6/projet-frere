"""Atelier de bricolage du propriétaire : machines, établi, outillage et menuiseries (catalogue, posé par niveau_rdc.py).

Même convention qu'equipements.py : repère local « dos à y=0, façade vers -y, x de 0 à la largeur ».
La fraiseuse existe déjà dans les garages (information de l'utilisateur) ; son modèle, ses cotes et sa place sont inconnus. Le modèle suivant est
le gabarit d'une fraiseuse verticale courante d'environ une tonne, à remplacer par les cotes relevées.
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
@gen
def fraiseuse(zone, z, m="vert", w=1.38):
    """fraiseuse verticale à console, environ une tonne : 1,38 m de large course de table comprise, 1,22 m de profondeur, 2,15 m de haut"""
    c, yb = w / 2, -0.845  # axe de la machine, plan de la broche
    part("bati", "bâti, console et coulisseau", "equipement")
    rbox(zone, "bac", (c - 0.46, -1.16, z), (c + 0.46, -0.03, z + 0.035), 0.012, 1)
    rbox(zone, m, (c - 0.32, -1.02, z + 0.035), (c + 0.32, -0.05, z + 0.14), 0.02)
    H = np.linspace(0, 1, 6)
    loft(zone, m, [(c, -0.31 + 0.02 * h, z + 0.14 + 1.25 * h, 0.245 - 0.055 * h, 0.255 - 0.015 * h, 7) for h in H], 36)
    rbox(zone, "inox", (c - 0.085, -0.600, z + 0.40), (c + 0.085, -0.520, z + 1.30), 0.004, 1)
    cylindre(zone, "inox", (c, -0.80, z + 0.14), (c, -0.80, z + 0.50), 0.026, 14)
    rbox(zone, m, (c - 0.17, -1.03, z + 0.50), (c + 0.17, -0.575, z + 0.77), 0.03)
    rbox(zone, m, (c - 0.23, -0.99, z + 0.77), (c + 0.23, -0.64, z + 0.835), 0.012)
    rbox(zone, m, (c - 0.12, -0.75, z + 1.385), (c + 0.12, -0.02, z + 1.60), 0.03)
    cylindre(zone, "inox", (c - 0.08, -1.03, z + 0.63), (c - 0.08, -1.08, z + 0.63), 0.012, 10)
    volant(zone, (c - 0.08, -1.085, z + 0.63), 0.075, "y", -1)
    part("table", "table rainurée, chariot et étau", "equipement")
    rbox(zone, "inox", (c - 0.50, -0.965, z + 0.835), (c + 0.50, -0.725, z + 0.905), 0.005)
    for y in (-0.905, -0.845, -0.785):
        rbox(zone, "joint", (c - 0.499, y - 0.007, z + 0.900), (c + 0.499, y + 0.007, z + 0.9058), 0.001, 1)
    for s in (-1, 1):
        cylindre(zone, "inox", (c + s * 0.50, yb, z + 0.87), (c + s * 0.58, yb, z + 0.87), 0.013, 10)
        volant(zone, (c + s * 0.585, yb, z + 0.87), 0.085, "x", s)
    rbox(zone, "bleu", (c - 0.13, -0.955, z + 0.905), (c + 0.13, -0.735, z + 0.935), 0.006, 1)
    for y0, y1 in ((-0.775, -0.740), (-0.915, -0.880)):
        rbox(zone, "inox", (c - 0.08, y0, z + 0.935), (c + 0.08, y1, z + 0.985), 0.003, 1)
    rbox(zone, "laiton", (c - 0.06, -0.880, z + 0.945), (c + 0.06, -0.775, z + 1.000), 0.002, 1)
    cylindre(zone, "inox", (c, -0.915, z + 0.955), (c, -1.02, z + 0.955), 0.009, 8)
    part("tete", "tête, broche et moteur", "equipement")
    cylindre(zone, m, (c, -0.73, z + 1.49), (c, -0.785, z + 1.49), 0.125, 28)
    rbox(zone, m, (c - 0.105, yb - 0.105, z + 1.22), (c + 0.105, -0.770, z + 1.66), 0.028)
    lathe(zone, "noir", [(0.090, 0), (0.100, 0.02), (0.100, 0.38), (0.088, 0.43), (0.055, 0.45), (0.055, 0.485), (0.0001, 0.485)], (c, yb, z + 1.66), 24)
    lathe(zone, "inox", [(0.030, 0), (0.030, 0.035), (0.046, 0.045), (0.046, 0.140)], (c, yb, z + 1.085), 20)
    cylindre(zone, "noir", (c, yb, z + 1.085), (c, yb, z + 1.050), 0.024, 14)
    cylindre(zone, "laiton", (c, yb, z + 1.050), (c, yb, z + 1.001), 0.006, 8)
    cabestan(zone, (c + 0.150, yb, z + 1.36), 0.15)
    part("commande", "pupitre et affichage des cotes", "equipement")
    rbox(zone, "laque", (c + 0.185, -0.50, z + 1.02), (c + 0.335, -0.33, z + 1.36), 0.012)
    cylindre(zone, "rouge", (c + 0.26, -0.50, z + 1.28), (c + 0.26, -0.528, z + 1.28), 0.022, 16)
    for i, q in enumerate(("vert", "noir", "blanc")):
        cylindre(zone, q, (c + 0.225 + 0.035 * i, -0.50, z + 1.19), (c + 0.225 + 0.035 * i, -0.512, z + 1.19), 0.012, 10)
    sweep(zone, "noir", coude([(c - 0.17, -0.30, z + 1.30), (c - 0.42, -0.36, z + 1.34), (c - 0.46, -0.74, z + 1.42)], 0.10), 0.014, 8)
    rbox(zone, "noir", (c - 0.60, -0.80, z + 1.36), (c - 0.32, -0.74, z + 1.55), 0.010)
    rbox(zone, "verrenoir", (c - 0.585, -0.803, z + 1.375), (c - 0.335, -0.790, z + 1.535), 0.002, 1)
    for i in range(3):
        for j in range(5):
            rbox(zone, "ledvert", (c - 0.565 + 0.030 * j, -0.8045, z + 1.392 + 0.048 * i), (c - 0.545 + 0.030 * j, -0.802, z + 1.420 + 0.048 * i), 0.001, 1)
    part("protection", "écran de protection et lampe", "equipement")
    a, b, y, h0, h1 = c - 0.29, c + 0.29, -1.115, z + 0.96, z + 1.30
    for p, q in (((a, h0), (b, h0)), ((a, h1), (b, h1)), ((a, h0), (a, h1)), ((b, h0), (b, h1))):
        barre(zone, (p[0], y, p[1]), (q[0], y, q[1]), "jaune", 0.008, 8)
    sweep(zone, "noir", coude([(b, y, z + 1.22), (b + 0.12, -0.92, z + 1.22), (c + 0.22, -0.52, z + 1.10)], 0.10), 0.010, 8)
    specials.append(dict(kind="glass", zone=zone, P=[(a, y, h0), (b, y, h0), (b, y, h1), (a, y, h1)]))
    sweep(zone, "noir", coude([(c + 0.15, -0.30, z + 1.38), (c + 0.36, -0.55, z + 1.52), (c + 0.21, -0.90, z + 1.30)], 0.12), 0.009, 8)
    lathe(zone, "noir", [(0.034, 0), (0.030, 0.045), (0.012, 0.060)], (c + 0.205, -0.905, z + 1.245), 16)
    lathe(zone, "lampe", [(0.030, -0.001), (0.0001, -0.002)], (c + 0.205, -0.905, z + 1.245), 14)
    part(None)
    solid(zone, c - 0.34, -1.04, c + 0.34, 0, 0, 2.15)
    solid(zone, c - 0.65, -0.98, c + 0.65, -0.70, 0.76, 1.0)


@gen
def perceuse_colonne(zone, z, m="vert"):
    """perceuse à colonne sur socle, 0,40 x 0,55 m, 1,70 m de haut"""
    rbox(zone, "fonte", (0.03, -0.52, z), (0.37, -0.04, z + 0.055), 0.012)
    cylindre(zone, "inox", (0.20, -0.13, z + 0.05), (0.20, -0.13, z + 1.62), 0.036, 18)
    rbox(zone, "fonte", (0.145, -0.26, z + 0.86), (0.255, -0.08, z + 0.93), 0.015)
    lathe(zone, "fonte", [(0.05, 0), (0.150, 0.012), (0.150, 0.034), (0.0001, 0.034)], (0.20, -0.33, z + 0.915), 26)
    rbox(zone, m, (0.09, -0.48, z + 1.36), (0.31, -0.05, z + 1.59), 0.035)
    rbox(zone, "noir", (0.075, -0.47, z + 1.59), (0.325, -0.03, z + 1.68), 0.035)
    lathe(zone, "inox", [(0.014, 0), (0.026, 0.030), (0.026, 0.075), (0.020, 0.085), (0.020, 0.170)], (0.20, -0.33, z + 1.195), 16)
    cylindre(zone, "inox", (0.20, -0.33, z + 1.20), (0.20, -0.33, z + 1.085), 0.004, 6)
    cabestan(zone, (0.355, -0.30, z + 1.43), 0.13, tour=0.9)
    for x, q in ((0.16, "vert"), (0.235, "rouge")):
        cylindre(zone, q, (x, -0.48, z + 1.50), (x, -0.496, z + 1.50), 0.014, 12)
    solid(zone, 0.03, -0.52, 0.37, 0, 0, 1.7)


@gen
def touret(zone, z, w=0.46):
    """touret à meuler et brosse métallique sur pied, avec carters et bac d'eau"""
    c = w / 2
    rbox(zone, "noir", (c - 0.16, -0.36, z), (c + 0.16, -0.06, z + 0.018), 0.005, 1)
    rbox(zone, "noir", (c - 0.055, -0.265, z + 0.018), (c + 0.055, -0.155, z + 0.86), 0.010)
    rbox(zone, "noir", (c - 0.17, -0.34, z + 0.86), (c + 0.17, -0.08, z + 0.885), 0.006, 1)
    rbox(zone, "bleu", (c - 0.075, -0.265, z + 0.885), (c + 0.075, -0.155, z + 0.94), 0.010, 1)
    cylindre(zone, "bleu", (c - 0.10, -0.21, z + 0.99), (c + 0.10, -0.21, z + 0.99), 0.068, 22)
    for s, q in ((-1, "beton"), (1, "laiton")):
        cylindre(zone, "inox", (c + s * 0.10, -0.21, z + 0.99), (c + s * 0.19, -0.21, z + 0.99), 0.012, 10)
        cylindre(zone, q, (c + s * 0.140, -0.21, z + 0.99), (c + s * 0.165, -0.21, z + 0.99), 0.076, 26)
        secteur(zone, "noir", c + s * 0.152 - 0.026, c + s * 0.152 + 0.026, (-0.21, z + 0.99), 0.078, 0.092, -0.55, pi + 0.05)
        rbox(zone, "inox", (c + s * 0.152 - 0.028, -0.325, z + 0.955), (c + s * 0.152 + 0.028, -0.292, z + 0.963), 0.002, 1)
    lathe(zone, "inox", [(0.030, 0), (0.034, 0.05), (0.031, 0.05), (0.028, 0.012), (0.0001, 0.012)], (c, -0.312, z + 0.885), 14)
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
    cylindre(zone, "noir", (x + 0.026, *b), (x + 0.170, *b), 0.050, 18)
    sweep(zone, "noir", coude([(x, b[0] - 0.10, b[1] + 0.09), (x, b[0] - 0.20, b[1] + 0.10), (x, b[0] - 0.21, b[1] - 0.02)], 0.05), 0.014, 8)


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
def aspiration_copeaux(zone, x, y, z, vers=()):
    """aspirateur d'atelier à cyclone : la cuve, le séparateur et le conduit qui part vers les machines"""
    for a in (0.6, 2.2, 3.8, 5.4):
        cylindre(zone, "caoutchouc", (x + 0.13 * math.cos(a) - 0.012, y + 0.13 * math.sin(a), z + 0.028), (x + 0.13 * math.cos(a) + 0.012, y + 0.13 * math.sin(a), z + 0.028), 0.028, 12)
    lathe(zone, "bleu", [(0.150, 0.055), (0.178, 0.07), (0.182, 0.26), (0.182, 0.44), (0.176, 0.46)], (x, y, z), 26)
    lathe(zone, "noir", [(0.186, 0.455), (0.186, 0.485), (0.070, 0.520), (0.055, 0.530)], (x, y, z), 26)
    lathe(zone, "bac", [(0.050, 0.525), (0.060, 0.62), (0.108, 0.88), (0.108, 1.00), (0.0001, 1.00)], (x, y, z), 24)
    lathe(zone, "noir", [(0.110, 1.00), (0.135, 1.02), (0.135, 1.20), (0.100, 1.26), (0.0001, 1.27)], (x, y, z), 24)
    if vers:
        tuyau(zone, "joint", [(x + 0.06, y - 0.085, z + 0.94), (x + 0.16, y - 0.12, z + 0.94), *vers], 0.027, 10, 0.12)
    solid(zone, x - 0.18, y - 0.18, x + 0.18, y + 0.18, 0, 1.25)


# ---------------------------------------------------------------- établi, outillage et rangements
@gen
def etabli(zone, z, w=2.40, p=0.65, h=0.92, tiroirs=(0.05, 0.65), etau=2.08):
    """établi lourd : plateau épais, piétement en acier, bloc de tiroirs et étau ; tiroirs = (x0, x1), etau = abscisse de l'étau"""
    part("plateau", "plateau et piétement", "mobilier")
    rbox(zone, "chene", (0, -p, z + h - 0.055), (w, 0, z + h), 0.007)
    for x in (0.0, w - 0.06):
        for y in (-p + 0.05, -0.10):
            rbox(zone, "noir", (x, y, z), (x + 0.06, y + 0.05, z + h - 0.055), 0.004, 1)
        rbox(zone, "noir", (x + 0.01, -p + 0.10, z + 0.10), (x + 0.05, -0.10, z + 0.14), 0.004, 1)
    rbox(zone, "noir", (0.06, -0.09, z + h - 0.135), (w - 0.06, -0.06, z + h - 0.055), 0.004, 1)
    part("tiroirs", "bloc de cinq tiroirs", "mobilier")
    a, b = tiroirs
    rbox(zone, "laquev", (a, -p + 0.06, z + 0.09), (b, -0.05, z + h - 0.06), 0.006, 1)
    H = [0.10, 0.31, 0.48, 0.61, 0.73, h - 0.07]
    for q0, q1 in zip(H, H[1:]):
        facade(zone, "laquev", a, b, z + q0, z + q1, -p + 0.036)
        poignee_h(zone, a, b, -p + 0.036, z + q1 - 0.035, "inox")
    part("etau", "étau à mors parallèles", "equipement")
    e, t_ = etau, z + h
    rbox(zone, "bleu", (e - 0.085, -0.545, t_), (e + 0.085, -0.375, t_ + 0.030), 0.008, 1)
    rbox(zone, "bleu", (e - 0.070, -0.500, t_ + 0.030), (e + 0.070, -0.385, t_ + 0.125), 0.014)
    rbox(zone, "bleu", (e - 0.070, -0.690, t_ + 0.035), (e + 0.070, -0.590, t_ + 0.125), 0.014)
    rbox(zone, "bleu", (e - 0.035, -0.690, t_ + 0.022), (e + 0.035, -0.400, t_ + 0.070), 0.006, 1)
    for y in (-0.507, -0.590):
        rbox(zone, "inox", (e - 0.066, y, t_ + 0.085), (e + 0.066, y + 0.008, t_ + 0.126), 0.001, 1)
    cylindre(zone, "inox", (e, -0.69, t_ + 0.058), (e, -0.775, t_ + 0.058), 0.012, 10)
    cylindre(zone, "inox", (e - 0.105, -0.765, t_ + 0.058), (e + 0.105, -0.765, t_ + 0.058), 0.006, 8)
    part(None)
    solid(zone, 0, -p, w, 0, 0, 1.0)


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
        x, l = 0.07 + 0.045 * i, 0.25 - 0.016 * i
        barre(zone, (x, y, z + h - 0.05), (x, y, z + h - 0.05 - l), "inox", 0.0055 - 0.0003 * i)
        for q in (0, l):
            cylindre(zone, "inox", (x, y - 0.004, z + h - 0.05 - q), (x, y + 0.004, z + h - 0.05 - q), 0.0165 - 0.0008 * i, 10)
    for i, (l, q) in enumerate(((0.30, "noir"), (0.27, "noir"), (0.33, "jaune"))):  # marteaux et maillet
        x = 0.55 + 0.12 * i
        barre(zone, (x, y - 0.012, z + h - 0.07), (x, y - 0.012, z + h - 0.07 - l), "chene", 0.012, 8)
        rbox(zone, q, (x - 0.052, y - 0.028, z + h - 0.085), (x + 0.052, y + 0.004, z + h - 0.052), 0.006, 1)
    for i, l in enumerate((0.62, 0.62, 0.46, 0.46)):  # serre-joints
        x = 0.96 + 0.085 * i
        rbox(zone, "inox", (x - 0.010, y - 0.004, z + h - 0.06 - l), (x + 0.010, y + 0.004, z + h - 0.06), 0.001, 1)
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
            rbox(zone, rnd.choice(["bleu", "bleu", "rouge", "jaune", "laquev"]), (a + 0.004, -p + 0.012, z + q + 0.018), (a + d - 0.004, -0.05, z + q + 0.135), 0.006, 1)
            rbox(zone, "laque", (a + 0.030, -p + 0.0095, z + q + 0.060), (a + d - 0.030, -p + 0.013, z + q + 0.090), 0.001, 1)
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
    rbox(zone, "vert", (0.05, -0.085, b + 0.02), (0.11, -0.030, b + 0.15), 0.012)  # savon d'atelier
    cylindre(zone, "blanc", (w - 0.13, -0.075, b + 0.40), (w - 0.13 + 0.10, -0.075, b + 0.40), 0.055, 18)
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
    manteau(zone, 0.13, -0.105, z + 1.74, "bleu", 0.0, 0.92, 0.80)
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


@gen
def cloison_coulissante(id, x, y0, y1, h, zone="G", ouverte=False):
    """deux vantaux pleins et isolants suspendus, dans le plan x, qui s'écartent devant les parties fixes ; baie de y0 à y1, 5 cm de recouvrement"""
    m, e, f = (y0 + y1) / 2, 0.05, 0.050
    L = m - y0 + f
    box(zone, "noir", (x - 0.030, y0 - f - L - 0.02, h + 0.010), (x + 0.028, y1 + f + L + 0.02, h + 0.078), skip="T", lm=0.4)
    for k, (a, b, g) in enumerate(((y0 - f, m - 0.002, -L + 0.004), (m + 0.002, y1 + f, L - 0.004))):
        with dyn(f"{id}{k}", zone, (x, a, 0), 0, ouverte, f"{id}{1 - k}", (0, g)):
            part(f"vantail-{k + 1}", f"vantail coulissant {k + 1}", "porte")
            rbox(zone, "chene", (x - e / 2, a, 0.012), (x + e / 2, b, h), 0.005)
            for z0, z1 in ((0.012, 0.16), (h - 0.10, h)):
                for s in (-1, 1):
                    rbox(zone, "bac", (x + min(s * e / 2, s * (e / 2 + 0.0025)), a + 0.004, z0 + 0.004), (x + max(s * e / 2, s * (e / 2 + 0.0025)), b - 0.004, z1 - 0.004), 0.001, 1)
            c = b - 0.075 if k == 0 else a + 0.075
            for s in (-1, 1):
                rbox(zone, "noir", (x + min(s * e / 2, s * (e / 2 + 0.004)), c - 0.022, 0.92), (x + max(s * e / 2, s * (e / 2 + 0.004)), c + 0.022, 1.18), 0.002, 1)
    part(None)
    solids.append(dict(door=f"{id}0", r=[x - 0.05, y0, x + 0.05, y1, 0, h]))
