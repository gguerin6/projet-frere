"""Équipements paramétriques : cuisines, sanitaires, lits, rangements, local à skis, technique.

Convention : repère local « dos à y=0, façade vers -y, x de 0 à la largeur » ; `place(k, x, y)` pose l'ensemble dans la maison
(k=0 dos au nord, 1 dos à l'ouest, 2 dos au sud, 3 dos à l'est). Les dimensions sont celles d'équipements courants du commerce.
"""
from house import *

J = 0.0022  # demi-joint entre façades


# ---------------------------------------------------------------- petites briques
def facade(zone: str, m: str, x0: float, x1: float, z0: float, z1: float, y: float, ep: float = 0.02) -> None:
    box(zone, m, (x0 + J, y, z0 + J), (x1 - J, y + ep, z1 - J), skip="N")


def barre(zone: str, p: tuple, q: tuple, m: str = "noir", r: float = 0.007, seg: int = 6) -> None:
    sweep(zone, m, [p, q], r, seg)


def poignee_h(zone: str, x0: float, x1: float, y: float, z: float, m: str = "noir") -> None:
    """poignée horizontale centrée"""
    c, l = (x0 + x1) / 2, min(0.32, (x1 - x0) * 0.5) / 2
    barre(zone, (c - l, y - 0.028, z), (c + l, y - 0.028, z), m, 0.006)


def poignee_v(zone: str, x: float, y: float, z0: float, z1: float, m: str = "noir") -> None:
    barre(zone, (x, y - 0.028, z0), (x, y - 0.028, z1), m, 0.006)


def fond(zone: str, x0: float, x1: float, z0: float, z1: float, y: float) -> None:
    """plan sombre derrière les façades : visible seulement dans les joints"""
    rect(zone, "joint", (x0, y, z0), (1, 0, 0), (0, 0, 1), x1 - x0, z1 - z0, lm=0.15)


def coude(pts: list, r: float = 0.05, n: int = 4) -> list:
    """polyligne aux angles arrondis"""
    P = [V(p) for p in pts]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b
        k = min(r, u.length / 2, v.length / 2)
        if u.length < 1e-6 or v.length < 1e-6:
            continue
        out += [V(q) for q in arc(b + u.normalized() * k, b + v.normalized() * k, b, n)]
    return [tuple(p) for p in [*out, P[-1]]]


def tuyau(zone: str, m: str, pts: list, r: float = 0.014, seg: int = 7, rayon: float = 0.05) -> None:
    sweep(zone, m, coude(pts, rayon), r, seg)


def cylindre(zone: str, m: str, p: tuple, q: tuple, r: float, seg: int = 16) -> None:
    sweep(zone, m, [p, q], r, seg)


def douchette(zone: str, x: float, z: float, metal: str, flexible: list) -> None:
    """douchette en bâton sur son support mural, le bas à la hauteur z ; flexible = suite de points depuis la sortie d'eau, sans le dernier"""
    cylindre(zone, metal, (x, 0, z + 0.085), (x, -0.006, z + 0.085), 0.024, 20)
    cylindre(zone, metal, (x, -0.006, z + 0.085), (x, -0.042, z + 0.085), 0.011, 14)
    lathe(zone, metal, [(0.0125, 0.070), (0.0185, 0.071), (0.0185, 0.099), (0.0125, 0.100)], (x, -0.056, z), 18)
    sweep(zone, metal, [(x, -0.056, z - 0.016), (x, -0.056, z), (x, -0.056, z + 0.006), (x, -0.056, z + 0.205), (x, -0.056, z + 0.215), (x, -0.056, z + 0.219)], [0.0085, 0.0085, 0.0122, 0.0122, 0.0105, 0.006], 16)
    sweep(zone, metal, souple([*flexible, (x, -0.056, z - 0.060), (x, -0.056, z - 0.014)], 26), 0.0062, 8)


def livre(zone: str, o: tuple, w: float, p: float, h: float, k: int, couche: float | None = None) -> None:
    """livre relié : dos arrondi, plats et tranche ; k = reliure (0 à 63, texture projet_reliures) ; o = angle bas avant gauche, dos vers -y.
    couche = angle en plan d'un livre posé à plat, o étant alors son centre au niveau de la table"""
    e, c = 0.0022, 0.0035
    # contour de la reliure en plan : plat gauche, dos arrondi, plat droit
    n = 6
    dehors = [(0, p)] + [(w / 2 - w / 2 * math.cos(pi * i / n), 0.006 - 0.006 * math.sin(pi * i / n)) for i in range(n + 1)] + [(w, p)]
    dedans = [(e, p)] + [(w / 2 - (w / 2 - e) * math.cos(pi * i / n), 0.0085 - 0.006 * math.sin(pi * i / n)) for i in range(n + 1)] + [(w - e, p)]
    m = len(dehors)
    vs = [(x, y, 0) for x, y in dehors] + [(x, y, h) for x, y in dehors] + [(x, y, 0) for x, y in dedans] + [(x, y, h) for x, y in dedans]
    u0, v0 = (k % 16) / 16, 0.75 - (k // 16) / 4
    fs, uv = [], []
    for i in range(m - 1):
        dos = 0 < i < m - 2
        fs.append((i, i + 1, m + i + 1, m + i))
        a, b = ((i - 1) / n, i / n) if dos else (0.02, 0.05)
        uv += [(u0 + (0.04 + 0.92 * a) / 16, v0 + 0.004), (u0 + (0.04 + 0.92 * b) / 16, v0 + 0.004), (u0 + (0.04 + 0.92 * b) / 16, v0 + 0.246), (u0 + (0.04 + 0.92 * a) / 16, v0 + 0.246)] if dos else [(u0 + 0.004, v0 + 0.01), (u0 + 0.006, v0 + 0.01), (u0 + 0.006, v0 + 0.24), (u0 + 0.004, v0 + 0.24)]
        fs += [(2 * m + i + 1, 2 * m + i, 3 * m + i, 3 * m + i + 1), (m + i, m + i + 1, 3 * m + i + 1, 3 * m + i), (i + 1, i, 2 * m + i, 2 * m + i + 1)]
        uv += [(u0 + 0.005, v0 + 0.02)] * 12
    for a, b in ((0, 2 * m), (m - 1, 3 * m - 1)):
        g = (a, a + m, b + m, b)
        fs.append(g if a else g[::-1])
        uv += [(u0 + 0.005, v0 + 0.02)] * 4
    q = [(e, 0.007, c), (w - e, 0.007, c), (w - e, p - c, c), (e, p - c, c)]
    bloc = [*q, *[(x, y, h - c) for x, y, _ in q]]
    fb = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    if couche is None:
        pose = lambda P: xf(P, o)
    else:  # à plat : l'épaisseur devient la hauteur
        pose = lambda P: xf([(y - p / 2, z - h / 2, x) for x, y, z in P], o, couche)
        add(zone, "couverture", pose([(w + 0.0003, 0.012, 0.002), (w + 0.0003, p - 0.001, 0.002), (w + 0.0003, p - 0.001, h - 0.002), (w + 0.0003, 0.012, h - 0.002)]), [(0, 1, 2, 3)], [((k % 2) / 2 + a / 2, b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
    add(zone, "reliures", pose(vs), fs, uv, ang=50)
    add(zone, "pages", pose(bloc), fb, ang=30)


def livres(zone: str, x0: float, x1: float, y: float, z: float, graine: int, prof: float = 0.16) -> None:
    """rangée de livres, tranches vers -y, dos des livres au nu y"""
    rnd = random.Random(graine)
    x = x0
    if zone == "C":  # combles : boîtes planes, la lumière de cet étage est déjà calculée avec elles
        while x < x1 - 0.03:
            w, h = rnd.uniform(0.018, 0.042), rnd.uniform(0.17, 0.26)
            box(zone, rnd.choice(["bleu", "rouge", "laquev", "laque", "linocre", "joint", "jaune"]), (x, y, z), (x + w, y + prof, z + h), skip="BN", lm=0.4)
            x += w + 0.002
        return
    while x < x1 - 0.03:
        w, h, p = rnd.uniform(0.014, 0.040), rnd.uniform(0.18, 0.265), prof * rnd.uniform(0.80, 1.0)
        livre(zone, (x, y + rnd.uniform(0, 0.012), z), w, p, h, rnd.randrange(64))
        x += w + rnd.uniform(0.0006, 0.0025)


# ---------------------------------------------------------------- cuisine
def _four(zone: str, a: float, b: float, y: float, z0: float, z1: float) -> None:
    box(zone, "inox", (a + J, y, z1 - 0.10), (b - J, y + 0.02, z1 - J), skip="N")
    box(zone, "verrenoir", (a + J, y, z0 + J), (b - J, y + 0.02, z1 - 0.102), skip="N")
    barre(zone, (a + 0.05, y - 0.04, z1 - 0.155), (b - 0.05, y - 0.04, z1 - 0.155), "inox", 0.009, 8)
    for q in (a + 0.08, b - 0.08):
        barre(zone, (q, y, z1 - 0.155), (q, y - 0.04, z1 - 0.155), "inox", 0.006)
    serviette(zone, "linblanc", b - 0.42, b - 0.13, y - 0.04, z1 - 0.155, 0.37, 0.27, 0.0145, 3)  # torchon
    m = (a + b) / 2
    box(zone, "signal", (m - 0.035, y - 0.002, z1 - 0.065), (m + 0.035, y, z1 - 0.042), skip="N", lm=0.2)
    for q in (a + 0.09, b - 0.09):
        cylindre(zone, "noir", (q, y, z1 - 0.053), (q, y - 0.02, z1 - 0.053), 0.017, 12)


def _micro_ondes(zone: str, a: float, b: float, y: float, z0: float, z1: float) -> None:
    box(zone, "inox", (a + J, y, z0 + J), (b - J, y + 0.02, z1 - J), skip="N")
    box(zone, "verrenoir", (a + 0.03, y - 0.007, z0 + 0.035), (b - 0.16, y, z1 - 0.035), skip="N")
    box(zone, "noir", (b - 0.14, y - 0.007, z0 + 0.035), (b - 0.03, y, z1 - 0.035), skip="N")
    box(zone, "ledvert", (b - 0.12, y - 0.009, z1 - 0.085), (b - 0.05, y - 0.007, z1 - 0.06), skip="N", lm=0.2)
    cylindre(zone, "inox", (b - 0.085, y - 0.007, z0 + 0.11), (b - 0.085, y - 0.026, z0 + 0.11), 0.021, 14)
    barre(zone, (b - 0.168, y - 0.035, z0 + 0.06), (b - 0.168, y - 0.035, z1 - 0.06), "inox", 0.007)


def _evier(zone: str, cx: float, zt: float, w: float = 0.50, metal: str = "noir") -> tuple:
    """cuve sous plan ; renvoie le trou à percer dans le plan de travail"""
    a, b, c, d = cx - w / 2, -0.50, cx + w / 2, -0.11
    q = 0.19
    part("evier", "évier et mitigeur", "sanitaire")
    rect(zone, "inox", (a, b, zt - q), (1, 0, 0), (0, 1, 0), c - a, d - b)
    rect(zone, "inox", (c, b, zt - q), (-1, 0, 0), (0, 0, 1), c - a, q)
    rect(zone, "inox", (a, d, zt - q), (1, 0, 0), (0, 0, 1), c - a, q)
    rect(zone, "inox", (a, b, zt - q), (0, 1, 0), (0, 0, 1), d - b, q)
    rect(zone, "inox", (c, d, zt - q), (0, -1, 0), (0, 0, 1), d - b, q)
    lathe(zone, "noir", [(0.028, 0.001), (0.028, 0.004), (0.0001, 0.004)], (cx, (b + d) / 2, zt - q), 14)
    tap(zone, cx, -0.06, zt, m=metal)
    return a, b, c, d


COLONNES = ("froid", "four_mo", "mo", "rangement")


@gen
def lineaire(zone, z, H, modules, front="laque", hauts=(), hotte=None, fenetre=None, plan=None, cred="quartzite", joues=(False, False), sens=1, retour=0.0, motif=(0.0, 0.095)):
    """Linéaire de cuisine, dos à y=0. modules : [(type, largeur)] de gauche à droite, vu de face.

    Types : froid, four_mo, mo, rangement (colonnes) ; tiroirs, porte, evier, lv, four_plaque, plaque, angle (bas).
    hauts : [(x0, x1, 'meuble' | 'mo' | 'etagere')] ; fenetre : (x0, x1, hauteur d'allège) ; plan : (x0, x1) du plan de travail ; retour : crédence prolongée dans l'angle ;
    motif : endroit de la plaque de pierre où la crédence est taillée.
    """
    P, zt = 0.60, z + 0.90
    x, pos = 0.0, []
    for ty, w in modules:
        pos.append((ty, x, x + w))
        x += w
    L, hc = x, 2.38
    for ty, a, b in pos:
        if ty not in COLONNES:
            continue
        nom, lib, cat = {"froid": ("colonne-froid", "réfrigérateur-congélateur intégré", "electromenager"), "four_mo": ("colonne-four", "colonne four et micro-ondes", "mobilier"),
                         "mo": ("colonne-rangement", "colonne épicerie et micro-ondes", "mobilier"), "rangement": ("colonne-rangement", "colonne de rangement", "mobilier")}[ty]
        part(nom, lib, cat)
        box(zone, front, (a, -P + 0.021, z), (b, 0, z + H), skip="NBST")
        fond(zone, a, b, z, z + H, -P + 0.0205)
        c = {"froid": [(0.08, 0.78), (0.78, 2.02), (2.02, hc)], "four_mo": [(0.08, 0.36), (0.36, 0.66), (1.66, hc)], "mo": [(0.08, 1.16), (1.56, hc)], "rangement": [(0.08, 1.30), (1.30, hc)]}[ty]
        for p, q in [*c, (hc, H)]:
            facade(zone, front, a, b, z + p, z + q, -P)
        hx = b - 0.045 if sens > 0 else a + 0.045
        if ty == "froid":
            poignee_v(zone, hx, -P, z + 0.42, z + 0.74)
            poignee_v(zone, hx, -P, z + 0.82, z + 1.25)
        elif ty == "four_mo":
            for q in (0.33, 0.63):
                poignee_h(zone, a, b, -P, z + q)
            poignee_v(zone, hx, -P, z + 1.70, z + 1.95)
            part("four", "four encastré", "electromenager")
            _four(zone, a, b, -P, z + 0.66, z + 1.26)
            part("micro-ondes", "micro-ondes encastré", "electromenager")
            _micro_ondes(zone, a, b, -P, z + 1.265, z + 1.655)
        else:
            poignee_v(zone, hx, -P, z + 0.85, z + 1.12)
            poignee_v(zone, hx, -P, z + 1.62, z + 1.88)
            if ty == "mo":
                part("micro-ondes", "micro-ondes encastré", "electromenager")
                _micro_ondes(zone, a, b, -P, z + 1.165, z + 1.555)
    bas = [p for p in pos if p[0] not in COLONNES]
    if bas:
        b0, b1 = bas[0][1], bas[-1][2]
        part("meubles-bas", "meubles bas", "mobilier")
        rect(zone, "joint", (b0, -P + 0.05, z), (1, 0, 0), (0, 0, 1), b1 - b0, 0.10, lm=0.2)
        fond(zone, b0, b1, z + 0.10, z + 0.865, -P + 0.0205)
        for on, xj in zip(joues, (b0, b1 - 0.018)):
            if on:
                box(zone, front, (xj, -P + 0.021, z), (xj + 0.018, 0, z + 0.865), skip="NB")
        trous = []
        for ty, a, b in bas:
            part("meubles-bas")
            if ty in ("tiroirs", "plaque"):
                for c, d in ((0.105, 0.36), (0.36, 0.615), (0.615, 0.862)) if ty == "tiroirs" else ((0.105, 0.484), (0.484, 0.862)):
                    facade(zone, front, a, b, z + c, z + d, -P)
                    poignee_h(zone, a, b, -P, z + d - 0.035)
            elif ty in ("porte", "evier"):
                n = 2 if b - a > 0.65 else 1
                for i in range(n):
                    p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                    facade(zone, front, p, q, z + 0.105, z + 0.862, -P)
                    poignee_h(zone, p, q, -P, z + 0.827)
            elif ty == "angle":
                facade(zone, front, a, b, z + 0.105, z + 0.862, -P)
            elif ty == "lv":
                part("lave-vaisselle", "lave-vaisselle 60 cm", "electromenager")
                facade(zone, front, a, b, z + 0.105, z + 0.862, -P)  # entièrement intégré : la même façade que les meubles
                poignee_h(zone, a, b, -P, z + 0.827)
            elif ty == "four_plaque":
                part("four", "four encastré", "electromenager")
                facade(zone, front, a, b, z + 0.105, z + 0.255, -P)
                _four(zone, a, b, -P, z + 0.255, z + 0.862)
            if ty == "evier":
                trous.append(_evier(zone, (a + b) / 2, zt, 0.54 if b - a >= 0.75 else 0.46))
            if ty in ("plaque", "four_plaque"):
                part("plaque", "plaque de cuisson à induction", "electromenager")
                m, r_ = (a + b) / 2, min(0.38, (b - a) / 2 - 0.01)
                box(zone, "verrenoir", (m - r_, -0.555, zt), (m + r_, -0.045, zt + 0.006), skip="B")
                for u, v_, q in ((-0.17, -0.17, 0.085), (0.17, -0.17, 0.07), (-0.17, -0.42, 0.07), (0.17, -0.42, 0.095)):
                    lathe(zone, "joint", [(q, 0.0065), (q - 0.004, 0.0068)], (m + u * r_ / 0.29 * 0.8, v_, zt), 24)
        part("plan-de-travail", "plan de travail", "mobilier")
        p0, p1 = plan or (b0, b1)
        rect(zone, "plan", (p0, -P - 0.025, zt), (1, 0, 0), (0, 1, 0), p1 - p0, P + 0.025, [(a - p0, b + P + 0.025, c - p0, d + P + 0.025) for a, b, c, d in trous])
        box(zone, "plan", (p0, -P - 0.025, zt - 0.035), (p1, 0, zt), skip="TNB")
        rect(zone, "plan", (p0, -P, zt - 0.035), (1, 0, 0), (0, -1, 0), p1 - p0, 0.025, lm=0.3)
        part("credence", "crédence", "revetement")
        c0 = b0 - retour
        cc = [(c0, b1, 0.55)] if not fenetre else [(c0, fenetre[0], 0.55), (fenetre[0], fenetre[1], fenetre[2] - 0.90), (fenetre[1], b1, 0.55)]
        for a, b, h in cc:
            if b - a > 0.02 and h > 0.02:
                rect(zone, cred, (a, -0.008, zt), (1, 0, 0), (0, 0, 1), b - a, h, off=(motif[0] + (a - c0) / MAT[cred]["scale"], motif[1]))  # une seule plaque : les veines se suivent
                rect(zone, cred, (a, -0.008, zt + h), (1, 0, 0), (0, 1, 0), b - a, 0.008, lm=0.2)
    if hotte:
        part("hotte", "hotte intégrée", "electromenager")
        a, b = hotte
        box(zone, front, (a + J, -0.36, z + 1.50), (b - J, 0, z + H), skip="NBT")
        box(zone, "inox", (a + 0.03, -0.345, z + 1.488), (b - 0.03, -0.01, z + 1.50), skip="T")
        light("area", ((a + b) / 2, -0.20, z + 1.47), (b - a - 0.2, 0.05), 3)
    for a, b, k in hauts:
        zb = z + 1.45
        if k == "meuble":
            part("meubles-hauts", "meubles hauts", "mobilier")
            box(zone, front, (a, -0.329, zb), (b, 0, z + H), skip="NSTB")
            rect(zone, "chene", (a, 0, zb), (1, 0, 0), (0, -1, 0), b - a, 0.329, lm=0.5)
            fond(zone, a, b, zb, z + H, -0.3295)
            n = max(1, round((b - a) / 0.50))
            for i in range(n):
                p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                facade(zone, front, p, q, zb, z + hc, -0.35)
                facade(zone, front, p, q, z + hc, z + H, -0.35)
                poignee_h(zone, p, q, -0.35, zb + 0.03)
        elif k == "mo":  # micro-ondes encastré peu profond, à hauteur des yeux
            part("meubles-hauts", "meubles hauts", "mobilier")
            box(zone, front, (a, -0.329, zb), (b, 0, z + H), skip="NSTB")
            rect(zone, "chene", (a, 0, zb), (1, 0, 0), (0, -1, 0), b - a, 0.329, lm=0.5)
            fond(zone, a, b, zb, z + H, -0.3295)
            facade(zone, front, a, b, zb + 0.395, z + hc, -0.35)
            facade(zone, front, a, b, z + hc, z + H, -0.35)
            poignee_h(zone, a, b, -0.35, zb + 0.425)
            part("micro-ondes", "micro-ondes encastré", "electromenager")
            _micro_ondes(zone, a, b, -0.35, zb + 0.004, zb + 0.392)
        else:
            part("etageres", "étagères et bandeau lumineux", "mobilier")
            for zz in (1.45, 1.80, 2.15):
                box(zone, "chene", (a + 0.01, -0.24, z + zz), (b - 0.01, 0, z + zz + 0.03), skip="N")
        part("bandeau-lumineux", "bandeau lumineux", "eclairage")
        box(zone, "lampe", (a + 0.04, -0.12, zb - 0.006), (b - 0.04, -0.10, zb - 0.001), skip="T", lm=0.2)
        light("area", ((a + b) / 2, -0.11, zb - 0.02), (b - a - 0.08, 0.03), 5 * (b - a))
    part(None)
    solid(zone, 0, -P - 0.02, L, 0, 0, H)


def vaisselle(zone: str, x: float, y: float, z: float, n: int = 5) -> None:
    for i in range(n):
        lathe(zone, "ceram", [(0.03, 0), (0.04, 0.01), (0.043, 0.08), (0.04, 0.085), (0.037, 0.08), (0.034, 0.012), (0.0001, 0.01)], (x + i * 0.10, y, z), 14)


def assiettes(zone: str, x: float, y: float, z: float, n: int = 8, r: float = 0.125) -> None:
    for i in range(n):
        lathe(zone, "blanc", [(r * 0.4, 0), (r, 0.018), (r * 1.01, 0.022), (r * 0.4, 0.006), (0.0001, 0.005)], (x, y, z + i * 0.011), 20)


def bouilloire(zone: str, x: float, y: float, z: float, m: str = "inox") -> None:
    lathe(zone, m, [(0.075, 0), (0.08, 0.02), (0.068, 0.17), (0.05, 0.19), (0.0001, 0.20)], (x, y, z), 20)
    sweep(zone, "noir", [(x + 0.07, y, z + 0.17), (x + 0.13, y, z + 0.16), (x + 0.13, y, z + 0.06), (x + 0.078, y, z + 0.04)], 0.009, 6)


def bouteille(zone: str, x: float, y: float, z: float, m: str = "laquev", h: float = 0.29, r: float = 0.036) -> None:
    lathe(zone, m, [(r * 0.86, 0), (r, 0.006), (r, h * 0.60), (r * 0.86, h * 0.68), (r * 0.42, h * 0.78), (r * 0.36, h * 0.84), (r * 0.36, h * 0.955), (r * 0.44, h * 0.96), (r * 0.44, h * 0.985), (0.0001, h * 0.985)], (x, y, z), 24)
    lathe(zone, "chene", [(r * 0.30, h * 0.985), (r * 0.30, h * 1.03), (0.0001, h * 1.03)], (x, y, z), 12)


def bocal(zone: str, x: float, y: float, z: float, h: float = 0.15, r: float = 0.05, m: str = "ceram") -> None:
    """pot à provisions, couvercle de bois"""
    lathe(zone, m, [(r * 0.92, 0), (r, 0.006), (r, h * 0.94), (r * 0.95, h), (0.0001, h)], (x, y, z), 28)
    lathe(zone, "chene", [(r * 0.97, h), (r * 0.99, h + 0.004), (r * 0.99, h + 0.016), (r * 0.92, h + 0.021), (0.0001, h + 0.021)], (x, y, z), 28)


def moulin(zone: str, x: float, y: float, z: float) -> None:
    lathe(zone, "chenefonce", [(0.027, 0), (0.028, 0.01), (0.022, 0.05), (0.019, 0.09), (0.026, 0.125), (0.027, 0.14), (0.018, 0.152), (0.023, 0.17), (0.021, 0.19), (0.008, 0.20), (0.0001, 0.203)], (x, y, z), 20)


def savon(zone: str, x: float, y: float, z: float, m: str = "laquev") -> None:
    """flacon à pompe, bec tourné vers -y"""
    lathe(zone, m, [(0.030, 0), (0.033, 0.006), (0.033, 0.115), (0.026, 0.130), (0.011, 0.136), (0.011, 0.150), (0.0001, 0.150)], (x, y, z), 24)
    sweep(zone, "noir", [(x, y, z + 0.150), (x, y, z + 0.176), (x, y - 0.012, z + 0.182), (x, y - 0.045, z + 0.178)], 0.0045, 8)


def panier(zone: str, a: tuple, b: tuple, linge: str = "") -> None:
    """panier d'osier légèrement évasé, bord roulé ; linge = matière de ce qui dépasse"""
    (x0, y0, z0), (x1, y1, z1) = a, b
    cx, cy, w, l, h = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2, z1 - z0
    n, r = 8, min(w, l) * 0.42
    coin = [(sx * (w - r) + r * math.cos(q), sy * (l - r) + r * math.sin(q)) for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for q in (pi / 2 * (i + k / n) for k in range(n + 1))]
    d = [0.0]
    for p, q in zip(coin, coin[1:] + coin[:1]):
        d.append(d[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
    N, s, e = len(coin), MAT["osier"]["scale"], 0.012
    rang = [(0.86, 0.0), (0.93, h * 0.5), (0.985, h - 0.012), (0.985 - e / w, h - 0.012), (0.93 - e / w, h * 0.45), (0.87 - e / w, 0.02)]
    vs = [(cx + x * k, cy + y * k, z0 + z) for k, z in rang for x, y in coin]
    fs, uv = [], []
    for j in range(len(rang) - 1):
        for i in range(N):
            i2 = (i + 1) % N
            fs.append((j * N + i, j * N + i2, (j + 1) * N + i2, (j + 1) * N + i))
            uv += [(d[i] / s, rang[j][1] / s), (d[i + 1] / s, rang[j][1] / s), (d[i + 1] / s, rang[j + 1][1] / s), (d[i] / s, rang[j + 1][1] / s)]
    fs.append(tuple((len(rang) - 1) * N + i for i in range(N)))
    uv += [(x / s, y / s) for x, y in coin]
    add(zone, "osier", vs, fs, uv, ang=70)
    bord = [(cx + x * 0.98, cy + y * 0.98, z1 - 0.010) for x, y in coin]
    sweep(zone, "osier", bord + bord[:2], 0.010, 6)
    if linge:
        soft(zone, linge, (cx, cy, z1 - 0.035), (w * 1.62, l * 1.62, 0.09), 0.035, 0.010, 8)


def gobelet(zone: str, x: float, y: float, z: float) -> None:
    """gobelet de céramique et deux brosses à dents"""
    lathe(zone, "ceram", [(0.031, 0), (0.034, 0.004), (0.036, 0.095), (0.033, 0.095), (0.031, 0.008), (0.0001, 0.008)], (x, y, z), 24)
    for a, m in ((0.5, "chene"), (2.6, "blanc")):
        c, s_ = math.cos(a), math.sin(a)
        sweep(zone, m, [(x - 0.018 * c, y - 0.018 * s_, z + 0.012), (x + 0.026 * c, y + 0.026 * s_, z + 0.10), (x + 0.040 * c, y + 0.040 * s_, z + 0.178)], [0.0045, 0.0035, 0.004], 6)
        soft(zone, "blanc", (x + 0.036 * c - 0.007 * s_, y + 0.036 * s_ + 0.007 * c, z + 0.165), (0.010, 0.012, 0.026), 0.003, 0, 3)


def verre_eau(zone: str, x: float, y: float, z: float) -> None:
    lathe(zone, "ceram", [(0.030, 0), (0.033, 0.003), (0.036, 0.085), (0.0345, 0.085), (0.0315, 0.006), (0.0001, 0.006)], (x, y, z), 28)


def cafetiere(zone: str, x: float, y: float, z: float) -> None:
    rbox(zone, "noir", (x - 0.10, y - 0.12, z), (x + 0.10, y + 0.12, z + 0.03), 0.008)
    rbox(zone, "noir", (x - 0.10, y + 0.02, z + 0.03), (x + 0.10, y + 0.12, z + 0.34), 0.012)
    rbox(zone, "inox", (x - 0.10, y - 0.12, z + 0.25), (x + 0.10, y + 0.02, z + 0.34), 0.012)
    lathe(zone, "verrenoir", [(0.05, 0.03), (0.062, 0.06), (0.058, 0.14), (0.045, 0.16)], (x, y - 0.05, z), 18)


def pot_ustensiles(zone: str, x: float, y: float, z: float) -> None:
    lathe(zone, "ceram", [(0.05, 0), (0.055, 0.01), (0.055, 0.14), (0.05, 0.14), (0.048, 0.02), (0.0001, 0.02)], (x, y, z), 18)
    for i in range(5):
        a = i * 1.3
        sweep(zone, "chene" if i % 2 else "inox", [(x + 0.02 * math.cos(a), y + 0.02 * math.sin(a), z + 0.03), (x + 0.06 * math.cos(a), y + 0.06 * math.sin(a), z + 0.30)], [0.004, 0.012], 6)


# ---------------------------------------------------------------- repas et séjour
@gen
def tasse(zone, x, y, z, rz=0.0, m="ceram"):
    """tasse à café et sa soucoupe"""
    lathe(zone, m, [(0.030, 0.0), (0.034, 0.002), (0.060, 0.008), (0.073, 0.014), (0.072, 0.016), (0.058, 0.011), (0.030, 0.006), (0.0001, 0.006)], (x, y, z), 32)
    lathe(zone, m, [(0.022, 0.006), (0.026, 0.008), (0.034, 0.024), (0.039, 0.048), (0.0405, 0.066), (0.0385, 0.066), (0.036, 0.048), (0.031, 0.026), (0.020, 0.012), (0.0001, 0.011)], (x, y, z), 32)
    lathe(zone, "cafe", [(0.0365, 0.052), (0.0001, 0.0522)], (x, y, z), 24)
    c, s = math.cos(rz), math.sin(rz)
    sweep(zone, m, [(x + c * r, y + s * r, z + h) for r, h in ((0.038, 0.056), (0.052, 0.058), (0.061, 0.048), (0.060, 0.034), (0.050, 0.024), (0.034, 0.024))], [0.0045, 0.0042, 0.004, 0.004, 0.0042, 0.0045], 8)


@gen
def table_ovale(zone, cx, cy, L, l=0.52, z=0.0, h=0.39, m="chene"):
    """table basse ovale : plateau massif à chant arrondi, quatre pieds fuselés inclinés ; longueur selon x"""
    n, seg, s = 2.7, 72, MAT[m]["scale"]
    C = [(math.copysign(abs(math.cos(q)) ** (2 / n), math.cos(q)), math.copysign(abs(math.sin(q)) ** (2 / n), math.sin(q))) for q in (2 * pi * k / seg for k in range(seg))]
    R = [(0.28, -0.030), (0.66, -0.030), (0.90, -0.030), (0.965, -0.029), (0.988, -0.024), (1.0, -0.015), (0.994, -0.006), (0.978, -0.0008), (0.955, 0.0), (0.80, 0.0), (0.55, 0.0), (0.28, 0.0)]
    vs = [(cx + L / 2 * r * a, cy + l / 2 * r * b, z + h + dz) for r, dz in R for a, b in C]
    fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(R) - 1) for k in range(seg)]
    fs += [tuple(range(seg))[::-1], tuple((len(R) - 1) * seg + k for k in range(seg))]
    fs = plein(vs, fs)
    add(zone, m, vs, fs, [((vs[q][1] + vs[q][2]) / s, vs[q][0] / s) for g in fs for q in g], ang=60)  # fil du bois dans la longueur
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = (cx + sx * L * 0.30, cy + sy * l * 0.27, z + h - 0.028), (cx + sx * L * 0.385, cy + sy * l * 0.37, z)
            sweep(zone, m, [a, tuple((p + 3 * q) / 4 for p, q in zip(b, a)), tuple((p + q) / 2 for p, q in zip(a, b)), b], [0.021, 0.021, 0.018, 0.0115], 16)


@gen
def table_seule(zone, cx, cy, L, l, z, rz=0.0, m="chene", pieds="noir", chemin=""):
    """table rectangulaire, grand axe le long de x local ; chemin = matière du chemin de table"""
    deb = len(dense.get(cur[0] or zone, []))
    f = lambda x, y, h: tuple(xf([(x, y, h)], (cx, cy, z), rz)[0])
    a, b = f(-L / 2, -l / 2, 0.71), f(L / 2, l / 2, 0.75)
    part("plateau", "plateau", "mobilier")
    rbox(zone, m, tuple(min(p, q) for p, q in zip(a, b)), tuple(max(p, q) for p, q in zip(a, b)), 0.012)
    for sx in (-1, 1):
        for sy in (-1, 1):
            sweep(zone, pieds, [f(sx * (L / 2 - 0.14), sy * (l / 2 - 0.12), 0.71), f(sx * (L / 2 - 0.07), sy * (l / 2 - 0.08), 0)], 0.017, 8)
    if chemin:
        part("chemin", "chemin de table", "decoration")
        jete(zone, chemin, deb, lambda c: f(*c), rz, (0.36, L + 0.30), (0, 0, pi / 2), 0.765, ("table", L, l), fronce=0.0, franges=False, ep=0.0025)
    part(None)
    solid(zone, a[0], a[1], b[0], b[1], 0, 0.8)


@gen
def table_ronde(zone, cx, cy, d, z, m="chene", pieds="noir", h=0.75):
    """table ronde à pied central : rien ne gêne les genoux, on s'assoit tout autour ; d = diamètre"""
    r = d / 2
    part("plateau", "plateau", "mobilier")
    lathe(zone, m, [(r * 0.30, h - 0.034), (r * 0.62, h - 0.034), (r - 0.030, h - 0.034), (r - 0.008, h - 0.029), (r, h - 0.018), (r - 0.002, h - 0.007), (r - 0.010, h), (r * 0.80, h), (r * 0.60, h), (r * 0.40, h)], (cx, cy, z), 72)
    part("pied", "pied central", "mobilier")
    lathe(zone, pieds, [(0.185, h - 0.050), (0.185, h - 0.035)], (cx, cy, z), 28)
    lathe(zone, pieds, [(0.052, 0.10), (0.046, 0.22), (0.046, h - 0.12), (0.080, h - 0.052)], (cx, cy, z), 24)
    for i in range(4):
        q = pi / 4 + i * pi / 2
        P = lambda a, b: (cx + a * math.cos(q), cy + a * math.sin(q), z + b)
        sweep(zone, pieds, [P(0.02, 0.19), P(0.14, 0.135), P(0.26, 0.065), P(0.375, 0.022)], [0.030, 0.026, 0.021, 0.018], 12)
    part(None)
    solid(zone, cx - r * 0.80, cy - r * 0.80, cx + r * 0.80, cy + r * 0.80, 0, h)


@gen
def banquette(zone, z, L, prof=0.45, m="linvert", n=None, dossier=True, bois="chene", h=0.45):
    """banquette-coffre : caisson à abattants, assise et dossiers"""
    part("coffre", "coffre de la banquette", "mobilier")
    box(zone, bois, (0, -prof, z), (L, 0, z + h - 0.095), skip="NBST")
    k = n or max(1, round(L / 0.65))
    fond(zone, 0, L, z, z + h - 0.075, -prof + 0.0205)
    for i in range(k):
        facade(zone, bois, L * i / k, L * (i + 1) / k, z + 0.06, z + h - 0.095, -prof)
    box(zone, bois, (-0.0, -prof - 0.01, z + h - 0.095), (L, 0, z + h - 0.075), skip="N")
    part("assise", "assise", "mobilier")
    for i in range(k):
        a, b = L * i / k, L * (i + 1) / k
        gonfle(zone, m, "assise", ((a + b) / 2, -prof / 2 - 0.005, z + h - 0.028), (b - a - 0.006, prof - 0.02, 0.10), mou=0.70, ganse=m)
        if dossier:
            gonfle(zone, m, "dossier", ((a + b) / 2, -0.066, z + h + 0.215), (b - a - 0.012, 0.37, 0.125), rx=pi / 2 - 0.10, mou=0.85, ganse=m)
    part(None)
    solid(zone, 0, -prof, L, 0, 0, h)


@gen
def ecran(zone, x, z, w=1.22, y=0.0):
    """écran mural, dos à y"""
    h = w * 0.5625 + 0.02
    rbox(zone, "ecran", (x - w / 2, y - 0.045, z), (x + w / 2, y - 0.008, z + h), 0.006)


@gen
def bibliotheque(zone, z, L, prof, H, colonnes=3, niveaux=(0.42, 0.80, 1.18, 1.56, 1.94), m="chene", bas=True, graine=3):
    """bibliothèque : rangement fermé en bas, étagères au-dessus"""
    part("structure", "structure", "mobilier")
    for i in range(colonnes + 1):
        x = L * i / colonnes
        a = min(max(x - 0.011, 0), L - 0.022)
        box(zone, m, (a, -prof, z), (a + 0.022, 0, z + H + 0.002), skip="NB")
    for h in (*niveaux, H - 0.022):
        box(zone, m, (0.022, -prof, z + h), (L - 0.022, 0, z + h + 0.022), skip="NEW")
    if bas:
        n = colonnes * 2
        fond(zone, 0, L, z, z + niveaux[0], -prof + 0.012)
        for i in range(n):
            facade(zone, m, L * i / n, L * (i + 1) / n, z + 0.05, z + niveaux[0], -prof - 0.008)
    part("livres", "livres et objets", "decoration")
    rnd = random.Random(graine)
    w = L / colonnes
    for k, h in enumerate(niveaux[:-1] if niveaux[-1] + 0.3 > H else niveaux):
        for i in range(colonnes):
            t_ = rnd.random()
            a = i * w + 0.03
            if t_ < 0.62:
                livres(zone, a, a + w * rnd.uniform(0.45, 0.9), -prof + 0.05, z + h + 0.022, graine * 31 + k * 7 + i, min(0.16, prof - 0.07))
            elif t_ < 0.82:
                rbox(zone, rnd.choice(["linblanc", "chenefonce", "laquev"]), (a + 0.02, -prof + 0.03, z + h + 0.022), (a + w * 0.72, -0.03, z + h + 0.022 + 0.18), 0.012)
            else:
                lathe(zone, "ceram", [(0.04, 0), (0.07, 0.04), (0.075, 0.10), (0.03, 0.17), (0.035, 0.20)], (a + w * 0.4, -prof / 2, z + h + 0.022), 18)
    part(None)
    solid(zone, 0, -prof, L, 0, 0, H)


@gen
def meuble_tele(zone, z, L, H, niche=1.20, m="chene", graine=5):
    """meuble mural : caissons bas fermés, deux colonnes d'étagères, niche pour l'écran et étagère haute ; dos à y=0"""
    c, e, zb, zn = (L - niche) / 2, 0.022, 0.43, 1.62
    part("caissons", "caissons bas", "mobilier")
    box(zone, m, (0, -0.37, z + zb - 0.03), (L, 0, z + zb), skip="N")
    for x in (0, L - e):
        box(zone, m, (x, -0.34, z), (x + e, 0, z + zb - 0.03), skip="NBT")
    fond(zone, 0, L, z, z + zb - 0.03, -0.3395)
    for i in range(3):
        facade(zone, m, L * i / 3, L * (i + 1) / 3, z + 0.05, z + zb - 0.03, -0.36)
    part("structure", "montants et étagères", "mobilier")
    for x in (0, c - e, L - c, L - e):
        box(zone, m, (x, -0.28, z + zb), (x + e, 0, z + H), skip="NB")
    box(zone, m, (e, -0.28, z + H - e), (L - e, 0, z + H), skip="NEW")
    box(zone, m, (c, -0.28, z + zn), (L - c, 0, z + zn + e), skip="NEW")
    rect(zone, "chenefonce", (c, -0.004, z + zb), (1, 0, 0), (0, 0, 1), niche, zn - zb)
    H_ = (0.80, 1.17, 1.54, 1.90)
    for a in (e, L - c):
        for h in H_:
            box(zone, m, (a, -0.27, z + h), (a + c - 2 * e, 0, z + h + 0.02), skip="NEW")
    part("livres", "livres et objets", "decoration")
    rnd = random.Random(graine)
    for k, a in enumerate((e, L - c)):
        for i, h in enumerate((zb, *(v + 0.02 for v in H_[:-1]))):
            if (i + k) % 3 == 2:
                rbox(zone, rnd.choice(["linblanc", "laquev", "teddy"]), (a + 0.02, -0.24, z + h), (a + c - 2 * e - 0.02, -0.03, z + h + 0.17), 0.012)
            else:
                livres(zone, a + 0.012, a + (c - 2 * e) * rnd.uniform(0.62, 0.98), -0.23, z + h, graine * 17 + i * 5 + k, 0.17)
    livres(zone, c + 0.05, c + 0.05 + niche * 0.36, -0.23, z + zn + e, graine + 90, 0.17)
    part(None)
    solid(zone, 0, -0.37, L, 0, 0, H)


@gen
def pouf(zone, x, y, z, l=0.45, m="linocre", h=0.40):
    """pouf rond à huit quartiers cousus, l de diamètre"""
    r, seg = l / 2, 64
    P = [(0.30, 0.0), (0.80, 0.0), (0.90, 0.03), (0.975, 0.14), (1.0, 0.36), (0.995, 0.62), (0.955, 0.83), (0.87, 0.945), (0.72, 0.988), (0.45, 1.0), (0.18, 1.0)]
    vs, fs = [], []
    for a, b in P:
        for k in range(seg):
            q = 2 * pi * k / seg
            couture = 1 - 0.030 * max(0.0, 1 - abs(((k + 4) % 8) - 4) / 1.5) * min(1, a * 1.3)
            vs.append((x + r * a * couture * math.cos(q), y + r * a * couture * math.sin(q), z + 0.006 + h * b))
    for i in range(len(P) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            fs.append((i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k))
    n = (len(P) - 1) * seg
    fs += [tuple(range(seg))[::-1], tuple(n + k for k in range(seg))]
    add(zone, m, vs, plein(vs, fs), ang=60)
    solid(zone, x - l * 0.42, y - l * 0.42, x + l * 0.42, y + l * 0.42, 0, h)  # rond : le carré qui l'enferme fermerait des passages réels


# ---------------------------------------------------------------- sanitaires
@gen
def vasque(zone, z, w, n=1, prof=0.48, m="chene", miroir=(1.20, 2.05), metal="laiton", puissance=9, joues=(True, True), dessus="quartzite", motif=(0.10, 0.55)):
    """meuble vasque suspendu, plateau et dosseret d'une même plaque jusqu'au miroir éclairé (bas, haut) ; n vasques ; motif : endroit de la plaque où il est taillé"""
    part("meuble-vasque", "meuble vasque", "sanitaire")
    box(zone, m, (0, -prof + 0.02, z + 0.36), (w, 0, z + 0.82), skip="NS" + ("" if joues[0] else "W") + ("" if joues[1] else "E"))
    fond(zone, 0, w, z + 0.36, z + 0.82, -prof + 0.0205)
    k = max(1, round(w / 0.55))
    for i in range(k):
        for c, d in ((0.36, 0.59), (0.59, 0.82)):
            facade(zone, m, w * i / k, w * (i + 1) / k, z + c, z + d, -prof)
            poignee_h(zone, w * i / k, w * (i + 1) / k, -prof, z + d - 0.03, metal)
    box(zone, dessus, (0, -prof - 0.01, z + 0.82), (w, 0, z + 0.85), skip="NT")
    rect(zone, dessus, (0, -prof - 0.01, z + 0.85), (1, 0, 0), (0, 1, 0), w, prof + 0.01, off=motif)
    k = (miroir[0] if miroir else 1.15) - 0.85
    rect(zone, dessus, (0, -0.012, z + 0.85), (1, 0, 0), (0, 0, 1), w, k, off=(motif[0], motif[1] + (prof + 0.01) / MAT[dessus]["scale"]))
    rect(zone, dessus, (0, -0.012, z + 0.85 + k), (1, 0, 0), (0, 1, 0), w, 0.012, lm=0.2)
    R_ = min(0.215, prof / 2 - 0.02, w / n / 2 - 0.02)
    for i in range(n):
        cx, cy = w * (i + 0.5) / n, -prof / 2 - 0.005
        s = R_ / 0.215
        lathe(zone, "ceram", [(0.13 * s, 0), (0.19 * s, 0.03), (0.215 * s, 0.10), (0.217 * s, 0.125), (0.207 * s, 0.125), (0.198 * s, 0.10), (0.16 * s, 0.035), (0.10 * s, 0.026), (0.045 * s, 0.021), (0.0001, 0.02)], (cx, cy, z + 0.85), 32)
        sweep(zone, metal, [(cx, 0, z + 1.08), (cx, -0.13, z + 1.08), (cx, -0.15, z + 1.065)], 0.011, 8)
        barre(zone, (cx + 0.09, 0, z + 1.08), (cx + 0.09, -0.05, z + 1.08), metal, 0.014, 10)
    if miroir:
        part("miroir", "miroir éclairé", "sanitaire")
        a, b, z0, z1 = 0.05, w - 0.05, z + miroir[0], z + miroir[1]
        specials.append(dict(kind="mirror", zone=zone, P=[(a, -0.031, z0), (b, -0.031, z0), (b, -0.031, z1), (a, -0.031, z1)]))
        box(zone, "noir", (a - 0.01, -0.03, z0 - 0.01), (b + 0.01, -0.005, z1 + 0.01), skip="N")
        box(zone, "lampe", (a, -0.05, z1 + 0.012), (b, -0.03, z1 + 0.022), skip="N", lm=0.2)
        light("area", (w / 2, -0.12, z1 + 0.02), (min(1.0, w - 0.1), 0.04), puissance)
    part("objets", "objets de toilette", "decoration")
    savon(zone, 0.05, -0.07, z + 0.85, "ceram" if m != "blanc" else "laquev")
    gobelet(zone, w / 2 if n == 2 else w - 0.055, -0.065, z + 0.85)
    part(None)
    solid(zone, 0, -prof, w, 0, 0, 1.0)


@gen
def lave_mains(zone, z, w=0.36, prof=0.22):
    part("lave-mains", "lave-mains", "sanitaire")
    box(zone, "chene", (0, -prof, z + 0.45), (w, 0, z + 0.80), skip="N")
    rbox(zone, "ceram", (0, -prof - 0.01, z + 0.80), (w, 0, z + 0.88), 0.012)
    box(zone, "blanc", (0.05, -prof + 0.03, z + 0.879), (w - 0.05, -0.05, z + 0.8815), skip="B")
    sweep(zone, "laiton", [(w / 2, 0, z + 1.02), (w / 2, -0.10, z + 1.02), (w / 2, -0.11, z + 1.005)], 0.009, 8)
    part("miroir", "miroir", "sanitaire")
    specials.append(dict(kind="mirror", zone=zone, P=[(0.02, -0.02, z + 1.15), (w - 0.02, -0.02, z + 1.15), (w - 0.02, -0.02, z + 1.85), (0.02, -0.02, z + 1.85)]))
    box(zone, "noir", (0.01, -0.019, z + 1.14), (w - 0.01, 0, z + 1.86), skip="N")
    part(None)
    solid(zone, 0, -prof, w, 0, 0, 0.9)


@gen
def douche(zone, z, w, d, vitres=(), cx=None, metal="laiton", niche=None, hv=2.0, hh=2.10):
    """receveur extra-plat de w x d, colonne au dos (y=0). vitres : segments [(x0,y0,x1,y1)] de paroi fixe, de hauteur hv ; niche : abscisse d'une niche ; hh : hauteur de la pomme"""
    part("douche", "douche", "sanitaire")
    box(zone, "calcaire", (0, -d, z), (w, 0, z + 0.014), skip="B", lm=1)
    cx = w / 2 if cx is None else cx
    box(zone, "noir", (cx - 0.32, -0.11, z + 0.014), (cx + 0.32, -0.05, z + 0.017), skip="B", lm=0.4)
    poteaux = set()
    for x0, y0, x1, y1 in vitres:
        lx = abs(x1 - x0) > abs(y1 - y0)
        specials.append(dict(kind="glass", zone=zone, P=[(x0, y0, z + 0.03), (x1, y1, z + 0.03), (x1, y1, z + hv), (x0, y0, z + hv)]))
        e = 0.0065  # profilés de 13 mm
        a, b = (min(x0, x1), min(y0, y1)), (max(x0, x1), max(y0, y1))
        for q in ((z + 0.014, z + 0.032), (z + hv, z + hv + 0.013)):
            box(zone, metal, (a[0] - (0 if lx else e), a[1] - (e if lx else 0), q[0]), (b[0] + (0 if lx else e), b[1] + (e if lx else 0), q[1]))
        for px, py in {(x0, y0), (x1, y1)} - poteaux:
            box(zone, metal, (px - e, py - e, z + 0.032), (px + e, py + e, z + hv), skip="TB")
        poteaux |= {(x0, y0), (x1, y1)}
        solids.append([a[0] - 0.03, a[1] - 0.03, b[0] + 0.03, b[1] + 0.03, z, z + 2])
    sweep(zone, metal, [(cx, -0.004, z + 1.05), (cx, -0.06, z + 1.05), (cx, -0.06, z + hh - 0.05), *arc((cx, -0.06, z + hh - 0.05), (cx, -0.12, z + hh), (cx, -0.06, z + hh), 5), (cx, -0.38, z + hh)], 0.011, 8)
    lathe(zone, metal, [(0.12, -0.03), (0.12, -0.018), (0.02, -0.01), (0.012, 0.0)], (cx, -0.38, z + hh), 28)
    box(zone, metal, (cx - 0.14, -0.05, z + 1.02), (cx + 0.14, 0, z + 1.06), skip="N")
    douchette(zone, cx + 0.205, z + 1.42, metal, [(cx + 0.10, -0.030, z + 1.022), (cx + 0.10, -0.036, z + 0.90), (cx + 0.112, -0.046, z + 0.72), (cx + 0.150, -0.054, z + 0.645), (cx + 0.190, -0.058, z + 0.72), (cx + 0.205, -0.058, z + 0.95)])
    if niche is not None:
        box(zone, "chene", (niche, -0.10, z + 1.12), (niche + 0.32, 0, z + 1.14), skip="N")
        for i, m in enumerate(("laquev", "blanc", "laiton")):
            lathe(zone, m, [(0.026, 0), (0.028, 0.13), (0.01, 0.145), (0.01, 0.17), (0.0001, 0.17)], (niche + 0.07 + i * 0.08, -0.05, z + 1.14), 12)
    part(None)


@gen
def baignoire(zone, z, L=1.70, l=0.75, h=0.57, metal="laiton", pierre="quartzite", bloc=(0.0, 1.70, 0.75), x0=0.0, y0=0.0, robinet=None, motif=(0.0, 0.0)):
    """baignoire encastrée dans un bloc de pierre, dos à y=0 ; bloc : abscisses de ses bouts, profondeur ; x0, y0 : écart de la cuve au bout gauche et au mur ;
    dossier en pente côté x=0, robinet mural à l'abscisse robinet ; pied en creux, pour approcher ; motif : endroit de la plaque où le bloc est taillé"""
    part("bloc", "bloc de pierre et banc", "mobilier")
    zr, c, m, a, b = z + h, x0 + L / 2, -y0 - l / 2, L / 2, l / 2
    p, q, d = bloc
    zd, s = zr - 0.010, MAT[pierre]["scale"]  # le rebord de la cuve dépasse d'un centimètre
    rect(zone, pierre, (p, -d, zd), (1, 0, 0), (0, 1, 0), q - p, d, [(x0 - p + 0.025, d - y0 - l + 0.025, x0 - p + L - 0.025, d - y0 - 0.025)], off=(motif[0], motif[1] + (zd - z) / s))
    rect(zone, pierre, (p, -d, z + 0.07), (1, 0, 0), (0, 0, 1), q - p, zd - z - 0.07, off=(motif[0], motif[1] + 0.07 / s))
    rect(zone, pierre, (p, -d + 0.05, z + 0.07), (1, 0, 0), (0, -1, 0), q - p, 0.05, lm=0.3)
    rect(zone, "noirmat", (p, -d + 0.05, z), (1, 0, 0), (0, 0, 1), q - p, 0.07, lm=0.4)
    part("baignoire", "baignoire", "sanitaire")
    # rebord plat aux arêtes rondes, puis cuve : sections emboîtées (centre, altitude, demi-axes, carrure des angles)
    loft(zone, "ceram", [(c, m, zr - 0.032, a, b, 28), (c, m, zr - 0.012, a, b, 28), (c, m, zr - 0.0035, a - 0.0035, b - 0.0035, 26), (c, m, zr, a - 0.012, b - 0.012, 24),
                         (c, m, zr, a - 0.046, b - 0.046, 8), (c, m, zr - 0.003, a - 0.054, b - 0.054, 7.2), (c + 0.002, m, zr - 0.014, a - 0.062, b - 0.060, 6.8), (c + 0.010, m, zr - 0.08, a - 0.084, b - 0.072, 6.2),
                         (c + 0.024, m, zr - 0.18, a - 0.122, b - 0.088, 5.6), (c + 0.042, m, zr - 0.29, a - 0.172, b - 0.110, 5.0), (c + 0.056, m, zr - 0.365, a - 0.218, b - 0.136, 4.6),
                         (c + 0.066, m, zr - 0.408, a - 0.262, b - 0.172, 4.2), (c + 0.072, m, zr - 0.424, a - 0.315, b - 0.215, 3.8), (c + 0.075, m, zr - 0.428, a - 0.40, b - 0.28, 3.2)], 84, cap0=False)
    cylindre(zone, metal, (c + 0.40, m, zr - 0.429), (c + 0.40, m, zr - 0.424), 0.030, 24)
    x = c if robinet is None else robinet
    zf = z + 0.80
    sweep(zone, metal, [(x, 0, zf), (x, -0.135, zf), *arc((x, -0.135, zf), (x, -0.160, zf - 0.025), (x, -0.135, zf - 0.025), 4)], 0.013, 12)
    for e in (-0.12, 0.12):
        cylindre(zone, metal, (x + e, 0, zf), (x + e, -0.012, zf), 0.030, 24)
        cylindre(zone, metal, (x + e, -0.012, zf), (x + e, -0.060, zf), 0.019, 20)
    xs, xd = x + 0.23, x + 0.34  # sortie d'eau, puis douchette sur son support, flexible en boucle
    cylindre(zone, metal, (xs, 0, zf), (xs, -0.012, zf), 0.024, 20)
    sweep(zone, metal, [(xs, -0.012, zf), (xs, -0.026, zf), *arc((xs, -0.026, zf), (xs, -0.040, zf - 0.014), (xs, -0.040, zf), 4), (xs, -0.040, zf - 0.028)], 0.0095, 12)
    douchette(zone, xd, zf - 0.085, metal, [(xs, -0.040, zf - 0.022), (xs + 0.002, -0.042, zf - 0.085), (xs + 0.020, -0.048, zf - 0.158), (xs + 0.055, -0.053, zf - 0.192), (xs + 0.090, -0.056, zf - 0.182)])
    part(None)
    solid(zone, p, -d, q, 0, 0, h)


@gen
def wc_mural(zone, z, larg=0.64, fond_="teinte"):
    """WC suspendu, axe x=0 ; bâti-support de la teinte du mur, tablette de chêne"""
    part("wc", "WC suspendu", "sanitaire")
    wc(zone, 0, -0.31, z, 0)
    a = larg / 2
    box(zone, fond_, (-a, -0.12, z), (a, 0, z + 1.08), skip="NB")
    box(zone, "chene", (-a, -0.13, z + 1.08), (a, 0, z + 1.10), skip="N")
    box(zone, "blanc", (-0.12, -0.127, z + 0.90), (0.12, -0.12, z + 1.02), skip="N")
    barre(zone, (0.26, -0.12, z + 0.72), (0.26, -0.20, z + 0.72), "noir", 0.006)
    cylindre(zone, "blanc", (0.20, -0.20, z + 0.72), (0.31, -0.20, z + 0.72), 0.05, 14)
    part(None)
    solid(zone, -0.2, -0.62, 0.2, 0, 0, 1.0)


@gen
def porte_serviettes(zone, z, w=0.50, z0=0.60, n=10, linge="linvert"):
    """échelle porte-serviettes murale, non chauffante"""
    part("seche-serviettes", "échelle porte-serviettes", "equipement")
    for k in range(n):
        barre(zone, (0, -0.06, z + z0 + 0.06 + k * 0.105), (w, -0.06, z + z0 + 0.06 + k * 0.105), "noir", 0.009, 6)
    for q in (0, w):
        barre(zone, (q, -0.06, z + z0), (q, -0.06, z + z0 + 0.12 + (n - 1) * 0.105), "noir", 0.013, 8)
        for h in (0.1, 0.9):
            barre(zone, (q, 0, z + z0 + h), (q, -0.06, z + z0 + h), "noir", 0.007)
    k = min(n - 2, 7)
    serviette(zone, linge, w * 0.10, w * 0.90, -0.06, z + z0 + 0.06 + k * 0.105, 0.50, 0.41, 0.0155, n)
    part(None)


def machine(zone: str, x: float, z: float, seche: bool = False, w: float = 0.60, p: float = 0.60) -> None:
    """lave-linge ou sèche-linge, dos à y=0"""
    y = -p
    rbox(zone, "blanc", (x + 0.004, y, z + 0.008), (x + w - 0.004, -0.02, z + 0.85), 0.012)
    cx, cz, R_ = x + w / 2, z + 0.40, 0.17
    sweep(zone, "inox" if not seche else "noir", [(cx + R_ * math.cos(a), y - 0.008, cz + R_ * math.sin(a)) for a in np.linspace(0, 2 * pi, 49)], 0.02, 10)
    poly(zone, "verrenoir", (cx, y - 0.006, cz), (1, 0, 0), (0, 0, 1), [(0.16 * math.cos(a), 0.16 * math.sin(a)) for a in np.linspace(0, 2 * pi, 20, endpoint=False)])
    box(zone, "noir", (x + 0.33, y - 0.004, z + 0.745), (x + w - 0.04, y, z + 0.815), skip="N", lm=0.3)
    box(zone, "ledvert", (x + 0.36, y - 0.006, z + 0.77), (x + 0.42, y - 0.004, z + 0.79), skip="N", lm=0.2)
    cylindre(zone, "inox", (x + 0.13, y, z + 0.78), (x + 0.13, y - 0.022, z + 0.78), 0.026, 14)


@gen
def colonne_linge(zone, z, w=0.60, p=0.60, etagere=True):
    """lave-linge et sèche-linge superposés"""
    part("lave-linge", "lave-linge", "electromenager")
    machine(zone, 0, z, False, w, p)
    box(zone, "inox", (0.004, -p, z + 0.852), (w - 0.004, -0.02, z + 0.872), skip="N", lm=0.3)
    part("seche-linge", "sèche-linge", "electromenager")
    machine(zone, 0, z + 0.872, True, w, p)
    if etagere:
        part("etagere", "étagère et panier", "mobilier")
        box(zone, "chene", (0, -0.40, z + 1.80), (w, 0, z + 1.825), skip="N")
        soft(zone, "linblanc", (w * 0.3, -0.2, z + 1.875), (0.30, 0.26, 0.10), 0.03, 0.005, 6)
        soft(zone, "linvert", (w * 0.3, -0.2, z + 1.965), (0.30, 0.26, 0.08), 0.03, 0.005, 6)
        soft(zone, "teddy", (w * 0.75, -0.2, z + 1.89), (0.24, 0.26, 0.13), 0.03, 0.005, 6)
    part(None)
    solid(zone, 0, -p - 0.02, w, 0, 0, 1.75)


# ---------------------------------------------------------------- couchages
def _matelas(zone: str, a: tuple, b: tuple, z: float, tete: str, couette: str = "linvert", ep: float = 0.16) -> None:
    """matelas, oreiller et couette pliée ; tete = O ou E (extrémité de l'oreiller, axe x)"""
    x0, x1, y0, y1 = a[0], b[0], a[1], b[1]
    L, l = x1 - x0, y1 - y0
    soft(zone, "linblanc", ((x0 + x1) / 2, (y0 + y1) / 2, z + ep / 2), (L, l, ep), 0.04, 0, 8)
    q = pi / 2 if tete == "O" else -pi / 2
    f = lambda p: tuple(xf([p], ((x0 + x1) / 2, (y0 + y1) / 2, z), q)[0])
    literie(zone, f, q, l, L, ep, couette, -0.005, 0.56, 0.24, graine=round(z * 100) % 97)
    gonfle(zone, "linblanc", "oreiller", f((0, L / 2 - 0.255, ep + 0.082)), (min(0.62, l - 0.10), 0.44, 0.15), q + 0.03, rx=0.26, mou=1.0)


def liseuse(zone: str, x: float, y: float, z: float, dx: float = 0.0, dy: float = -1.0) -> None:
    """applique de lecture orientable : platine, bras, tête"""
    n = (dx, dy)
    rbox(zone, "laiton", (x - 0.025 - abs(dy) * 0.005, y - 0.025, z - 0.04), (x + 0.025, y + 0.025, z + 0.04), 0.006)
    q = (x + n[0] * 0.13, y + n[1] * 0.13, z + 0.05)
    sweep(zone, "laiton", [(x, y, z), (x + n[0] * 0.07, y + n[1] * 0.07, z + 0.03), q], 0.006, 6)
    lathe(zone, "laiton", [(0.032, -0.05), (0.030, 0.0), (0.012, 0.012), (0.0001, 0.013)], q, 14)
    lathe(zone, "lampe", [(0.0001, -0.046), (0.027, -0.046)], q, 12)


@gen
def superposes(zone, z, L=1.98, l=0.97, tete="O", echelle="E", zhaut=1.42, m="chene", couettes=("linvert", "linocre")):
    """deux lits superposés pour matelas de 90 × 190, dos à y=0, longueur le long de x. Barrière haute de plus de 16 cm au-dessus du matelas"""
    p, q = 0.06, 0.04  # montants : 6 cm dans la largeur, 4 cm dans la longueur ; 1,90 m et 0,90 m restent libres entre eux
    part("structure", "structure des lits superposés", "mobilier")
    for x in (0, L - q):
        for y in (-l, -p):
            rbox(zone, m, (x, y, z), (x + q, y + p, z + 1.92), 0.006)
    for zz in (0.22, zhaut - 0.02):
        for y in (-l + 0.004, -0.029):
            box(zone, m, (q, y, z + zz), (L - q, y + 0.025, z + zz + 0.13))
        for x in (0.005, L - 0.035):
            box(zone, m, (x, -l + p, z + zz), (x + 0.030, -p, z + zz + 0.13))
        box(zone, "chenefonce", (q, -l + 0.029, z + zz + 0.02), (L - q, -0.029, z + zz + 0.05), lm=0.4)
    # barrières du lit haut : 28 cm au-dessus du matelas, ouverture à l'échelle
    e0, e1 = (L - 0.52, L - q) if echelle == "E" else (q, 0.52)
    b0, b1 = (q, e0) if echelle == "E" else (e1, L - q)
    for zz in (zhaut + 0.27, zhaut + 0.40):
        box(zone, m, (b0 - 0.0005, -l + 0.004, z + zz), (b1 - 0.0005, -l + 0.026, z + zz + 0.07))
        for x in (0.008, L - 0.030):
            box(zone, m, (x, -l + p, z + zz), (x + 0.022, -p, z + zz + 0.07))
    box(zone, m, (b1 - 0.03 if echelle == "E" else b0, -l + 0.002, z + zhaut + 0.11), (b1 if echelle == "E" else b0 + 0.03, -l + 0.028, z + zhaut + 0.47))
    part("echelle", "échelle", "mobilier")
    for x in (e0 + 0.04, e1 - 0.07):
        rbox(zone, m, (x, -l - 0.045, z), (x + 0.03, -l - 0.005, z + zhaut + 0.47), 0.004)
    for i in range(5):
        h = 0.27 + i * (zhaut - 0.10) / 5
        rbox(zone, m, (e0 + 0.07, -l - 0.05, z + h), (e1 - 0.07, -l - 0.005, z + h + 0.028), 0.004)
    part("literie", "literie", "mobilier")
    for zz, c in ((0.27, couettes[0]), (zhaut + 0.03, couettes[1])):
        _matelas(zone, (q + 0.003, -l + 0.033), (L - q - 0.003, -0.033), z + zz, tete, c)
    part("liseuses", "liseuses, prises et tablettes", "eclairage")
    xl = 0.30 if tete == "O" else L - 0.30
    for zz in (0.95, zhaut + 0.62):
        liseuse(zone, xl, -0.02, z + zz)
        light("point", (xl, -0.17, z + zz - 0.02), 0.03, 3)
        a = xl + (0.12 if tete == "O" else -0.42)
        box(zone, m, (a, -0.10, z + zz - 0.10), (a + 0.30, 0, z + zz - 0.08), skip="N")
        prise(zone, a + 0.15, z + zz, usb=True)
    part(None)
    solid(zone, 0, -l, L, 0, 0, 1.9)


@gen
def bacs_lit(zone, z, x0, w, y, n=2, p=0.70, m="chene"):
    """bacs à roulettes sous un lit bas : façades au nu y, de x0 à x0+w, profondeur p vers le mur"""
    for i in range(n):
        a, b = x0 + w * i / n, x0 + w * (i + 1) / n
        facade(zone, m, a + 0.004, b - 0.004, z + 0.030, z + 0.208, y)
        box(zone, "chenefonce", (a + 0.02, y + 0.0205, z + 0.045), (b - 0.02, y + p, z + 0.175), skip="S", lm=0.3)
        box(zone, "joint", ((a + b) / 2 - 0.065, y - 0.0008, z + 0.150), ((a + b) / 2 + 0.065, y, z + 0.178), skip="NTBEW", lm=0.2)  # prise de main
        for u in (a + 0.06, b - 0.06):
            for v in (y + 0.06, y + p - 0.06):
                cylindre(zone, "noir", (u - 0.012, v, z + 0.021), (u + 0.012, v, z + 0.021), 0.021, 10)


@gen
def tete_coffre(zone, z, L, prof=0.40, h=1.05, m="chene", n=4, coussin="linvert"):
    """tête de lit-coffre sous pente : façades basses, dessus tablette"""
    part("coffre", "coffre", "mobilier")
    box(zone, m, (0, -prof + 0.021, z), (L, 0, z + h), skip="NBST")
    fond(zone, 0, L, z, z + h, -prof + 0.0205)
    for i in range(n):
        for c, d in ((0.05, h * 0.52), (h * 0.52, h)):
            facade(zone, m, L * i / n, L * (i + 1) / n, z + c, z + d, -prof)
    box(zone, m, (-0.005, -prof - 0.012, z + h), (L + 0.005, 0, z + h + 0.022), skip="N")
    part(None)
    solid(zone, 0, -prof, L, 0, 0, h)


@gen
def coffre_bas(zone, z, L, prof=0.60, h=0.55, m="chene"):
    """coffre de bout de lit : on lève le couvercle, charnière au mur"""
    box(zone, m, (0, -prof + 0.012, z), (L, 0, z + h - 0.034), skip="NBT", lm=0.7)
    box(zone, "joint", (0.004, -prof + 0.016, z + h - 0.034), (L - 0.004, -0.001, z + h - 0.026), skip="NTB", lm=0.2)
    rbox(zone, m, (-0.004, -prof, z + h - 0.026), (L + 0.004, 0, z + h), 0.004)
    solid(zone, 0, -prof, L, 0, 0, h)


# ---------------------------------------------------------------- rangements
@gen
def placard(zone, z, w, prof, h, n=None, m="chene", poignees=True, jusqu_a=None):
    """placard à portes battantes, dos à y=0 ; jusqu_a : hauteur d'un bandeau de finition"""
    n = n or max(1, round(w / 0.5))
    box(zone, m, (0, -prof + 0.021, z), (w, 0, z + h), skip="NBS")
    fond(zone, 0, w, z, z + h, -prof + 0.0205)
    for i in range(n):
        facade(zone, m, w * i / n, w * (i + 1) / n, z + 0.06, z + h, -prof)
        if poignees:
            poignee_v(zone, w * (i + (0.90 if i % 2 == 0 and n > 1 else 0.10)) / n, -prof, z + min(h * 0.45, 0.95), z + min(h * 0.45, 0.95) + 0.25)
    if jusqu_a:
        box(zone, "mur", (0, -prof + 0.02, z + h), (w, 0, z + jusqu_a), skip="NBT")
    solid(zone, 0, -prof, w, 0, 0, max(h, 0.4))


@gen
def placard_linge(zone, id, objet, z, w, prof, h, m="laque", etagere=True):
    """placard à linge, dos à y=0 : caisse ouverte devant, lave-linge et sèche-linge superposés sur un socle, porte qui s'ouvre dans
    l'application, charnières côté x=w ; fermé, il ressemble à placard()"""
    e, f = 0.010, -prof + 0.0205
    for a, b, dos in (((0, f, z), (e, 0, z + h), "WTB"), ((w - e, f, z), (w, 0, z + h), "ETB"), ((e, -0.006, z), (w - e, 0, z + h), "NEWTB"), ((e, f, z + h - e), (w - e, -0.006, z + h), "NEWT"), ((e, f, z), (w - e, -0.006, z + 0.06), "NEWB")):
        box(zone, m, a, b, skip=dos, lm=0.6)
    solid(zone, 0, -prof, w, 0, 0, h)
    with place(0, (w - 0.60) / 2, 0):
        colonne_linge(zone, z + 0.06, 0.60, min(0.60, prof - 0.06), etagere)
    part("vantail", "porte", "porte")
    with dyn(id, zone, (w - J, -prof + 0.010, z), 95, False, dedans=objet):
        rbox(zone, m, (J, -prof, z + 0.06 + J), (w - J, -prof + 0.02, z + h - J), 0.0015, 1)  # subdivisée : la lumière y dessine le même dégradé que sur les portes voisines
        poignee_v(zone, w * 0.10, -prof, z + 0.95, z + 1.20)
    part(None)
    solids.append(dict(door=id, r=[0, -prof - 0.02, w, -prof + 0.03, z, z + h]))


def pulverisateur(zone: str, x: float, y: float, z: float, m: str = "blanc", tete: str = "bleu") -> None:
    """flacon à gâchette, bec tourné vers -y"""
    lathe(zone, m, [(0.033, 0), (0.037, 0.005), (0.037, 0.115), (0.034, 0.140), (0.019, 0.168), (0.013, 0.176), (0.013, 0.190), (0.0001, 0.190)], (x, y, z), 24)
    lathe(zone, tete, [(0.0165, 0.186), (0.0165, 0.206), (0.0001, 0.206)], (x, y, z), 20)
    rbox(zone, tete, (x - 0.013, y - 0.050, z + 0.205), (x + 0.013, y + 0.030, z + 0.234), 0.007, 3)
    cylindre(zone, tete, (x, y - 0.048, z + 0.222), (x, y - 0.062, z + 0.222), 0.0075, 14)
    sweep(zone, tete, [(x, y - 0.030, z + 0.208), (x, y - 0.040, z + 0.188), (x, y - 0.036, z + 0.166)], 0.0048, 8)


def bidon(zone: str, x: float, y: float, z: float, m: str = "bleu", bouchon: str = "blanc", w: float = 0.150, p: float = 0.085, h: float = 0.205) -> None:
    """bidon de lessive : corps à arêtes rondes, étiquette, bouchon doseur à gauche, poignée à droite"""
    rbox(zone, m, (x - w / 2, y - p / 2, z), (x + w / 2, y + p / 2, z + h), 0.022, 4)
    rbox(zone, "blanc", (x - w * 0.34, y - p / 2 - 0.0012, z + h * 0.22), (x + w * 0.34, y - p / 2 + 0.004, z + h * 0.72), 0.0009, 1)
    lathe(zone, bouchon, [(0.024, 0), (0.027, 0.003), (0.027, 0.036), (0.024, 0.040), (0.0001, 0.040)], (x - w * 0.24, y, z + h - 0.003), 24)
    sweep(zone, m, [(x - w * 0.02, y, z + h - 0.010), (x + w * 0.02, y, z + h + 0.026), (x + w * 0.16, y, z + h + 0.034), (x + w * 0.32, y, z + h + 0.022), (x + w * 0.36, y, z + h - 0.010)], 0.0085, 10)


def seau(zone: str, x: float, y: float, z: float, m: str = "bleu", torchon: str = "linocre") -> None:
    """seau de ménage, anse rabattue devant, serpillière pliée sur le bord"""
    lathe(zone, m, [(0.0001, 0.0), (0.094, 0.0), (0.098, 0.004), (0.121, 0.228), (0.129, 0.232), (0.129, 0.243), (0.120, 0.244), (0.117, 0.230), (0.095, 0.010), (0.0001, 0.010)], (x, y, z), 40)
    sweep(zone, "noir", [(x + 0.131 * math.cos(q), y - 0.030 * math.sin(q) - 0.106 * math.sin(q), z + 0.228 - 0.085 * math.sin(q)) for q in np.linspace(0, pi, 17)], 0.0035, 8)
    serviette(zone, torchon, x - 0.065, x + 0.075, y + 0.113, z + 0.249, 0.13, 0.15, 0.011, 7)


def aspirateur_balai(zone: str, x: float, y: float, z: float, m: str = "bleu") -> None:
    """aspirateur-balai de 1,09 m sur son pied de charge, brosse tournée dans la profondeur, face vers -y"""
    rbox(zone, "noir", (x - 0.070, y - 0.115, z), (x + 0.070, y + 0.166, z + 0.012), 0.005, 2)
    sweep(zone, "noir", [(x, y + 0.146, z + 0.008), (x, y + 0.146, z + 0.735), (x, y + 0.130, z + 0.757), (x, y + 0.030, z + 0.757)], 0.0095, 12)
    z += 0.012
    rbox(zone, "noir", (x - 0.047, y - 0.125, z), (x + 0.047, y + 0.125, z + 0.048), 0.014, 3)
    cylindre(zone, m, (x, y - 0.128, z + 0.026), (x, y + 0.128, z + 0.026), 0.021, 18)
    sweep(zone, "noir", [(x, y, z + 0.040), (x, y + 0.004, z + 0.075), (x, y + 0.014, z + 0.125)], [0.020, 0.019, 0.021], 14)
    cylindre(zone, m, (x, y + 0.014, z + 0.120), (x, y + 0.014, z + 0.745), 0.0165, 18)
    sweep(zone, "noir", [(x, y + 0.014, z + 0.715), (x, y + 0.014, z + 0.760), (x, y - 0.012, z + 0.800)], [0.021, 0.023, 0.030], 16)
    lathe(zone, "verrenoir", [(0.0001, 0.780), (0.044, 0.780), (0.050, 0.788), (0.050, 0.930), (0.0001, 0.930)], (x, y - 0.018, z), 32)  # bac à poussière
    lathe(zone, m, [(0.050, 0.928), (0.053, 0.932), (0.053, 0.946), (0.050, 0.950)], (x, y - 0.018, z), 32)
    lathe(zone, "noir", [(0.051, 0.948), (0.054, 0.954), (0.054, 1.030), (0.046, 1.062), (0.020, 1.078), (0.0001, 1.080)], (x, y - 0.018, z), 32)  # moteur et filtre
    sweep(zone, "noir", [(x, y + 0.022, z + 1.030), (x, y + 0.070, z + 1.036), (x, y + 0.112, z + 1.010), (x, y + 0.122, z + 0.955), (x, y + 0.112, z + 0.880), (x, y + 0.092, z + 0.835)], 0.0150, 14)
    rbox(zone, "noir", (x - 0.030, y + 0.018, z + 0.778), (x + 0.030, y + 0.130, z + 0.842), 0.012, 3)  # batterie, sous la poignée


@gen
def placard_menage(zone, id, objet, z, w, prof, h, m="laque"):
    """placard à linge et à ménage, dos à y=0 : à gauche une case pour l'aspirateur-balai, à droite des étagères ; s'il est plus haut que 1,80 m, deux étagères
    de plus d'un mur à l'autre. Une porte qui s'ouvre dans l'application, charnières côté x=w ; fermé, il ressemble à placard()"""
    etat = random.getstate()  # le fil du bois des meubles suivants ne dépend pas de ce que l'on range ici
    e, f, fs, haut = 0.010, -prof + 0.0205, -prof + 0.050, h > 1.80
    H1 = 1.42 if haut else h - e  # dessus de la case de l'aspirateur
    for a, b, dos in (((0, f, z), (e, 0, z + h), "WTB"), ((w - e, f, z), (w, 0, z + h), "ETB"), ((e, -0.006, z), (w - e, 0, z + h), "NEWTB"), ((e, f, z + h - e), (w - e, -0.006, z + h), "NEWT"), ((e, f, z), (w - e, -0.006, z + 0.06), "NEWB")):
        box(zone, m, a, b, skip=dos, lm=0.6)
    solid(zone, 0, -prof, w, 0, 0, h)
    part("etageres", "étagères", "mobilier")
    rbox(zone, "joint", (0.002, -prof + 0.022, z + h - 0.006), (w - 0.002, -prof + 0.040, z + h + 0.0045), 0.001, 1)  # ferme le jeu sous le linteau : on y voyait la pièce de derrière
    xs, p = 0.200, 0.018  # séparation de la case
    box(zone, "chene", (xs, fs, z + 0.06), (xs + p, -0.006, z + H1), skip="NTB", lm=0.6)
    x0, x1 = xs + p, w - e
    for k in (0.44, 0.80, 1.13):
        box(zone, "chene", (x0, fs, z + k - p), (x1, -0.006, z + k), skip="NEW", lm=0.6)
    if haut:
        for k in (H1 + p, 1.80):
            box(zone, "chene", (e, fs, z + k - p), (x1, -0.006, z + k), skip="NEW", lm=0.6)
    c, d, y = (x0 + x1) / 2, x1 - x0, fs + 0.165  # milieu et largeur des étagères, profondeur des piles
    part("menage", "aspirateur-balai, seau et produits d’entretien", "decoration")
    aspirateur_balai(zone, (e + xs) / 2, fs + 0.150, z + 0.06)
    seau(zone, c, fs + 0.150, z + 0.06, "laquev")
    bidon(zone, x0 + 0.095, fs + 0.110, z + 1.13, "bleu", "blanc")
    pulverisateur(zone, x0 + 0.225, fs + 0.105, z + 1.13, "blanc", "laquev")
    pulverisateur(zone, x0 + 0.310, fs + 0.125, z + 1.13, "laquev", "noir")
    part("linge", "linge de maison plié", "decoration")
    linge_plie(zone, c, y, z + 0.44, 12, 5, d - 0.07, 0.30, True)
    linge_plie(zone, c, y, z + 0.80, 15, 4, d - 0.07, 0.30, True)
    if haut:
        t = (x1 - e) / 4
        linge_plie(zone, e + t, y, z + H1 + p, 22, 5, 2 * t - 0.05, 0.32, True)
        linge_plie(zone, e + 3 * t, y, z + H1 + p, 27, 4, 2 * t - 0.05, 0.32, True)
        panier(zone, (e + 0.05, fs + 0.035, z + 1.80), (x1 - 0.05, fs + 0.375, z + 2.04), "linblanc")
    part("vantail", "porte", "porte")
    with dyn(id, zone, (w - J, -prof + 0.010, z), 95, False, dedans=objet):
        rbox(zone, m, (J, -prof, z + 0.06 + J), (w - J, -prof + 0.02, z + h - J), 0.0015, 1)
        poignee_v(zone, w * 0.10, -prof, z + min(h * 0.45, 0.95), z + min(h * 0.45, 0.95) + 0.25)
    part(None)
    solids.append(dict(door=id, r=[0, -prof - 0.02, w, -prof + 0.03, z, z + h]))
    random.setstate(etat)


@gen
def etageres(zone, z, w, prof, hauteurs, m="chene", montants=True, ep=0.022):
    e = 0.02 if montants else 0
    for h in hauteurs:
        box(zone, m, (e, -prof + 0.004, z + h), (w - e, 0, z + h + ep), skip="NEW" if montants else "N")
    if montants:
        for x in (0, w - 0.02):
            box(zone, m, (x, -prof, z), (x + 0.02, 0, z + max(hauteurs) + ep), skip="NB")
    solid(zone, 0, -prof, w, 0, 0, max(hauteurs))


def linge_plie(zone: str, x: float, y: float, z: float, graine: int = 1, n: int = 3, w: float = 0.30, d: float = 0.25, leger: bool = False) -> None:
    """pile de n serviettes éponge pliées en quatre, le gros pli devant (-y) ; w, d : largeur et profondeur ; leger : maillage simple, pour les piles d'un placard"""
    rnd, nx, c, m0, pas = np.random.default_rng(graine), fin(6 if leger else 12, 24), fin(5 if leger else 7, 13), fin(4 if leger else 12, 24), 0.0128
    for i in range(n):
        L, P, D, k = w * rnd.uniform(0.95, 1.0), d * rnd.uniform(0.95, 1.0), rnd.uniform(-0.006, 0.006, 2), np.linspace(0, pi, c)
        zs = [pas * (j + 0.5) for j in range(4)]  # nappes, de bas en haut ; une seule bande : dessous, dessus, puis les deux du milieu
        plat = lambda j, u0, u1, m=m0: [(u, zs[j]) for u in np.linspace(u0, u1, m)]
        demi = lambda u, a_, b_, s_: [(u + s_ * (zs[max(a_, b_)] - zs[min(a_, b_)]) / 2 * 1.15 * math.sin(q), (zs[a_] + zs[b_]) / 2 - (zs[b_] - zs[a_]) / 2 * math.cos(q)) for q in k[1:-1]]
        T = plat(0, P / 2, -P / 2 + 0.024) + demi(-P / 2 + 0.024, 0, 3, -1) + plat(3, -P / 2 + 0.024, P / 2 - 0.010) + demi(P / 2 - 0.010, 3, 2, 1) + plat(2, P / 2 - 0.010, -P / 2 + 0.026) + demi(-P / 2 + 0.026, 2, 1, -1) + plat(1, -P / 2 + 0.026, P / 2 - 0.004)
        T = np.array(T)
        u = np.linspace(-0.5, 0.5, nx + 1)
        a_, b_ = rnd.uniform(0, 6.28, 4), rnd.uniform(0.7, 1.3, 4)
        G = np.empty((len(T), nx + 1, 3))
        for j, (q, h) in enumerate(T):
            t = j / len(T)
            mou = 1 - 0.10 * np.clip(np.abs(u) * 2 - 0.75, 0, 1) / 0.25  # les bords s'affaissent un peu
            G[j, :, 0] = x + D[0] + u * L * (1 + 0.012 * math.sin(9 * t + a_[0])) + 0.0025 * math.sin(7 * t * 3 + a_[1])
            G[j, :, 1] = y + D[1] + q + 0.0022 * np.sin(b_[0] * 9 * u + a_[2] + 3 * t)
            G[j, :, 2] = z + h * mou + 0.0012 * (h / zs[3]) * np.sin(b_[1] * 11 * u + a_[3]) * math.cos(14 * q + a_[1])
        feuille(zone, "linblanc" if graine % 2 == 0 else "linvert", G, L, 4 * P, 0.0112)
        z += 4 * pas - 0.0015


def _anneaux(S: list, n: int) -> list:
    """sections intermédiaires d'un profil (Catmull-Rom), pour une silhouette sans cassure"""
    A = np.array([S[0], *S, S[-1]], float)
    out = []
    for i in range(1, len(S)):
        p, q, r, s = A[i - 1 : i + 3]
        for t in np.arange(n) / n:
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t**3)))
    return [*out, tuple(map(float, S[-1]))]


def manteau(zone: str, x: float, y: float, z: float, m: str, l: float = 0.70, graine: int = 1) -> None:
    """veste pendue par l'attache de son col à la patère (x, y, z), mur à 62 mm derrière ; taillée à plat puis tombée par simulation (textile.py)"""
    import textile

    D, Q = textile.veste(l, graine)
    if FIN:
        E, R = D, Q
    else:  # même veste, taillée plus gros
        E, Q = textile.patron_veste(l, 0.023), textile.adoucie(D, Q)
        R = np.r_[textile.sur_veste(D, Q, E["P"]), textile.sur_veste(D, Q, E["P"][E["libre"]], True)]
        S = np.setdiff1d(np.arange(len(E["P"])), E["libre"])
        R[S] = (R[S] + textile.sur_veste(D, Q, E["P"][S], True)) / 2
    F = np.r_[E["devant"], E["dos"]]
    n = np.zeros_like(R)
    k = np.cross(R[F[:, 1]] - R[F[:, 0]], R[F[:, 2]] - R[F[:, 0]])
    for i in range(3):
        np.add.at(n, F[:, i], k)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    N, a = len(R), (x, y, z)
    W = np.r_[R, R - n * 0.0032] + a  # doublure : le bas, le col et les poignets montrent une épaisseur
    G = [*map(tuple, F.tolist()), *(tuple(N + i for i in f[::-1]) for f in F.tolist()), *((p, q, N + q, N + p) for p, q in E["bord"])]
    plat, s = np.r_[E["P"], E["P"][E["libre"]] + (1.3, 0)] / MAT[m]["scale"], MAT[m]["scale"]
    add(zone, m, W, G, [tuple(plat[i % N]) for f in G for i in f], ang=70)
    def ligne(P: list, n_: int, r: float, c: str) -> None:
        P = np.array(P, float)
        t = np.linspace(0, 1, n_)
        p = P[0] + (P[1] - P[0]) * t[:, None]
        A, d = textile.sur_veste(D, Q, p), 0.004
        u, v = textile.sur_veste(D, Q, p + (d, 0)) - textile.sur_veste(D, Q, p - (d, 0)), textile.sur_veste(D, Q, p + (0, d)) - textile.sur_veste(D, Q, p - (0, d))
        w = np.cross(u, v)
        A = A + w / np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-12) * r * 0.55
        sweep(zone, c, [tuple(q + a) for q in A], r, fin(5, 8))
    ligne([(0, 0.050), (0, -l)], fin(24, 90), 0.0026, "noir")  # fermeture
    for c in (-1, 1):
        ligne([(c * 0.112, -l * 0.60), (c * 0.150, -l * 0.60 - 0.15)], fin(8, 24), 0.0020, "noir")  # poches


def valise(zone: str, x: float, y: float, z: float, m: str, l: float = 0.44, p: float = 0.27, h: float = 0.64) -> None:
    rbox(zone, m, (x - l / 2, y - p / 2, z + 0.03), (x + l / 2, y + p / 2, z + h), 0.03)
    for i in range(4):
        a = x - l / 2 + l * (i + 0.9) / 4.8
        box(zone, "joint", (a, y - p / 2 - 0.002, z + 0.08), (a + 0.006, y + p / 2 + 0.002, z + h - 0.05), lm=0.2)
    sweep(zone, "noir", [(x - 0.09, y, z + h), (x - 0.09, y, z + h + 0.05), (x + 0.09, y, z + h + 0.05), (x + 0.09, y, z + h)], 0.009, 6)


# ---------------------------------------------------------------- skis, chaussures, banc
DECORS = ("noir", "bleu", "rouge", "blanc", "laquev", "jaune", "bois", "gris")  # colonnes de projet_skis (assets/textures/genere_objets.py)


def _planche_glisse(zone: str, m: str, S: list, L: float, x: float, y: float, z: float, sens: int, ep: float) -> None:
    """ski ou snowboard vertical : sections (hauteur, demi-largeur, relevé), dessus décoré et bombé, chants droits ; sens = côté vers lequel il se relève (+1 vers -y)"""
    S = souple(S, len(S) * 3 if FIN else len(S) + 3)
    c = DECORS.index(m) if m in DECORS else sum(map(ord, m)) % 8
    T = [(-1, 0), (-0.90, 1), (-0.45, 1.12), (0, 1.16), (0.45, 1.12), (0.90, 1), (1, 0)] if FIN else [(-1, 0), (-0.90, 1), (0.90, 1), (1, 0)]
    k = len(T)
    vs = [(x + u * max(w, 0.002), y + sens * d + (ep * (1 - t) if sens > 0 else ep * t), z + h) for h, w, d in S for u, t in T]
    q = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(len(S) - 1) for j in range(k - 1)]
    dos = [(i * k + k - 1, i * k, (i + 1) * k, (i + 1) * k + k - 1) for i in range(len(S) - 1)]
    bouts = [tuple(range(k))[::-1], tuple((len(S) - 1) * k + j for j in range(k))]
    F = plein(vs, q + dos + bouts)
    uv = [((c + 0.5 + 0.49 * T[v % k][0]) / 8, 0.004 + 0.992 * min(1, max(0, S[v // k][0] / L))) if len(set(w % k for w in f) & {0, k - 1}) < 2 else ((c + 0.01) / 8, 0.5) for f in F for v in f]
    add(zone, "skis", vs, F, uv, ang=48)


def _ski(zone: str, x: float, y: float, z: float, m: str, L: float = 1.70, sens: int = 1) -> None:
    """un ski vertical, taille creusée, spatule relevée"""
    _planche_glisse(zone, m, [(0.0, 0.028, 0.004), (0.012, 0.044, 0.002), (0.10, 0.0545, 0), (0.30 * L, 0.0415, 0), (0.45 * L, 0.0375, 0), (0.62 * L, 0.0435, 0), (0.84 * L, 0.0605, -0.001), (0.90 * L, 0.0585, -0.010), (0.95 * L, 0.0465, -0.030), (0.982 * L, 0.0270, -0.052), (L, 0.004, -0.066)], L, x, y, z, sens, 0.011)


def _bloc(zone: str, m: str, a: tuple, b: tuple, biseau: float) -> None:
    """petit bloc posé sur le plan y=a[1], face avant y=b[1] rétrécie du biseau ; arêtes adoucies dans les images"""
    (x0, y0, z0), (x1, y1, z1), c = a, b, biseau
    if FIN:
        n = 6
        P, F = cubegrid(n)
        q = np.sign(P) * np.abs(P) ** 0.8
        h = np.array([(x1 - x0) / 2, abs(y1 - y0) / 2, (z1 - z0) / 2])
        r = min(h.min() * 0.55, 0.006)
        q = q * h
        d = q - np.clip(q, -(h - r), h - r)
        l = np.linalg.norm(d, axis=1, keepdims=True)
        q = np.where(l > 1e-9, q - d + d / np.maximum(l, 1e-9) * np.minimum(r, np.abs(d).max(1, keepdims=True)), q)
        t = (q[:, 1] * (1 if y1 > y0 else -1) / h[1] + 1) / 2
        q[:, 0] *= 1 - t * c / h[0]
        q[:, 2] *= 1 - t * c / h[2]
        vs = q + ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        add(zone, m, vs, plein(vs, F), ang=50)
        return
    vs = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0 + c, y1, z0 + c), (x1 - c, y1, z0 + c), (x1 - c, y1, z1 - c), (x0 + c, y1, z1 - c)]
    add(zone, m, vs, plein(vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), ang=30)


def paire_skis(zone: str, x: float, y: float, z: float, m: str, L: float = 1.70, batons: bool = True) -> None:
    """paire tenue verticalement, spatules en haut ; y = plan du râtelier"""
    _ski(zone, x, y - 0.045, z, m, L)
    _ski(zone, x + 0.003, y - 0.031, z, m, L, -1)
    f, h = y - 0.047, z + 0.355 * L  # nu du ski visible ; talon de la fixation
    _bloc(zone, "noirmat", (x - 0.030, f, h), (x + 0.030, f - 0.008, h + 0.115), 0.003)  # embase et talonnière
    _bloc(zone, "noirmat", (x - 0.026, f - 0.008, h + 0.030), (x + 0.026, f - 0.040, h + 0.100), 0.007)
    _bloc(zone, "noir", (x - 0.021, f - 0.040, h + 0.022), (x + 0.021, f - 0.066, h + 0.060), 0.008)
    _bloc(zone, "inox", (x - 0.012, f - 0.028, h + 0.092), (x + 0.012, f - 0.052, h + 0.112), 0.004)
    b = h + 0.345
    _bloc(zone, "noirmat", (x - 0.031, f, b), (x + 0.031, f - 0.010, b + 0.130), 0.003)  # butée avant
    _bloc(zone, "noirmat", (x - 0.028, f - 0.010, b + 0.045), (x + 0.028, f - 0.038, b + 0.118), 0.008)
    for s in (-1, 1):
        sweep(zone, "noir", [(x + s * 0.012, f - 0.028, b + 0.060), (x + s * 0.032, f - 0.032, b + 0.030), (x + s * 0.035, f - 0.030, b + 0.006)], [0.009, 0.008, 0.005], 8)
        sweep(zone, "inox", [(x + s * 0.030, f - 0.010, h + 0.112), (x + s * 0.046, f - 0.006, h + 0.150), (x + s * 0.047, f + 0.004, h + 0.215)], 0.0027, 6)  # stop-ski
        sweep(zone, "noir", [(x + s * 0.047, f + 0.003, h + 0.205), (x + s * 0.047, f + 0.006, h + 0.240)], 0.0052, 6)
    if batons:
        for d in (-0.054, 0.058):
            sweep(zone, "noir", [(x + d, y - 0.075, z + 0.02), (x + d, y - 0.06, z + 1.10)], [0.0052, 0.0078], 8)
            lathe(zone, "joint", [(0.004, 0.055), (0.030, 0.062), (0.031, 0.068), (0.006, 0.072)], (x + d, y - 0.0745, z), 14)  # rondelle
            lathe(zone, "caoutchouc", [(0.0085, 1.075), (0.0165, 1.085), (0.0135, 1.105), (0.0150, 1.135), (0.0135, 1.165), (0.0155, 1.195), (0.0185, 1.208), (0.0140, 1.218), (0.0001, 1.221)], (x + d, y - 0.06, z), 12)
            sweep(zone, "noir", [(x + d, y - 0.070, z + 1.205), (x + d - 0.012, y - 0.088, z + 1.13), (x + d - 0.004, y - 0.092, z + 1.03), (x + d + 0.006, y - 0.086, z + 1.12), (x + d, y - 0.070, z + 1.203)], 0.0030, 5)  # dragonne


def snowboard(zone: str, x: float, y: float, z: float, m: str, L: float = 1.55) -> None:
    r = lambda n: [(h, w, d) for h, w, d in n]
    bas = [(0.0, 0.020, -0.056), (0.012, 0.062, -0.050), (0.045, 0.106, -0.032), (0.10, 0.134, -0.010), (0.18, 0.146, 0)]
    _planche_glisse(zone, m, r(bas) + [(0.32 * L, 0.131, 0), (0.5 * L, 0.1255, 0), (0.68 * L, 0.131, 0)] + [(L - h, w, d) for h, w, d in bas[::-1]], L, x, y, z, 1, 0.011)
    for h in (0.30, 0.62):  # fixations : embase, coque arrière, sangles
        zf = z + h * L
        _bloc(zone, "noirmat", (x - 0.110, y, zf), (x + 0.110, y - 0.018, zf + 0.115), 0.008)
        soft(zone, "noirmat", (x + 0.088, y - 0.085, zf + 0.058), (0.030, 0.150, 0.150), 0.012, 0.0, 6, ry=0.10)
        for d, l in ((-0.052, 0.050), (0.040, 0.040)):
            sweep(zone, "noirmat", [tuple(p) for p in souple([(x + d, y - 0.012, zf - 0.002), (x + d + 0.006, y - 0.078, zf + 0.018), (x + d + 0.006, y - 0.092, zf + 0.058), (x + d + 0.006, y - 0.078, zf + 0.098), (x + d, y - 0.012, zf + 0.117)], 11)], [0.007, *[0.0125] * 9, 0.007], 8)


@gen
def ratelier(zone, z, w, paires, snowboards, couleurs=("noir", "bleu", "bois", "blanc", "laquev", "gris", "rouge", "jaune"), rail=True):
    """râtelier mural sur rails continus, dos à y=0 : skis (pas de 14,5 cm) puis snowboards (pas de 30 cm)"""
    part("support", "rails et râtelier", "mobilier")
    for h in (0.10, 1.12):
        box(zone, "chene", (0, -0.05, z + h), (w, 0, z + h + 0.10), skip="N")
    box(zone, "noir", (0, -0.30, z + 0.055), (w, 0, z + 0.075), skip="N", lm=0.4)
    if rail:
        for h in (1.55, 1.95):
            box(zone, "inox", (0, -0.022, z + h), (w, 0, z + h + 0.045), skip="N", lm=0.4)
    p = (w - 0.30 * snowboards) / max(1, paires)
    part("skis", "skis et bâtons", "decoration")
    for i in range(paires):
        paire_skis(zone, (i + 0.5) * p, -0.10, z + 0.078, couleurs[(i * 5 + i // 6) % len(couleurs)], 1.55 + 0.05 * ((i * 7) % 6))
    part("snowboards", "snowboards", "decoration")
    for i in range(snowboards):
        snowboard(zone, paires * p + 0.15 + i * 0.30, -0.09, z + 0.078, couleurs[(i * 2 + 1) % len(couleurs)], 1.48 + 0.04 * i)
    part("support")
    for i in range(paires + 1):
        barre(zone, (i * p, -0.05, z + 1.17), (i * p, -0.24, z + 1.20), "noir", 0.007, 5)
    part(None)
    solid(zone, 0, -0.34, w, 0, z, z + 1.9)


_BOOT: list = []


def _botte() -> list:
    """chaussure de ski, semelle à z=0, pointe vers -y : [(matière ou "" pour la coque, sommets, faces)]"""
    if _BOOT:
        return _BOOT
    S = [(0.018, -0.030, 0.045, 0.150), (0.050, -0.026, 0.050, 0.148), (0.088, -0.008, 0.050, 0.122), (0.130, 0.020, 0.051, 0.087), (0.185, 0.030, 0.055, 0.078), (0.250, 0.018, 0.058, 0.080), (0.315, 0.002, 0.060, 0.082)]
    p_ = 2 if FIN else 1
    seg = 14 * p_
    S = _anneaux(S, 4) if FIN else S

    def anneau(z: float, cy: float, rx: float, ry: float, d: float = 0.0, u=range(seg), n: float = 2.3) -> list:
        q = [2 * pi * k / seg for k in u]
        return [((rx + d) * math.copysign(abs(math.cos(a)) ** (2 / n), math.cos(a)), cy + (ry + d) * math.copysign(abs(math.sin(a)) ** (2 / n), math.sin(a)), z) for a in q]

    def paroi_(R: list, ferme: bool = True) -> list:
        k = len(R[0])
        return [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(len(R) - 1) for j in range(k if ferme else k - 1)]

    a_z = lambda z: [float(np.interp(z, [s[0] for s in S], [s[i] for s in S])) for i in (1, 2, 3)]
    coque = [anneau(*s) for s in S]
    _BOOT.append(("", [p for r in coque for p in r], paroi_(coque)))
    semelle = [anneau(0.0, -0.030, 0.043, 0.155), anneau(0.019, -0.030, 0.0465, 0.158)]
    _BOOT.append(("caoutchouc", [p for r in semelle for p in r], paroi_(semelle) + [tuple(range(seg))[::-1], tuple(range(seg, 2 * seg))]))
    _BOOT.append(("joint", anneau(0.314, *a_z(0.315)), [tuple(range(seg))]))  # chausson, vu de dessus
    sangle = [anneau(z, *a_z(z), 0.002) for z in (0.284, 0.306)]
    _BOOT.append(("noir", [p for r in sangle for p in r], paroi_(sangle)))
    vs, fs = [], []
    for z in (0.078, 0.112, 0.190, 0.240):  # crochets, sur le devant
        r = [anneau(z + dz, *a_z(z + dz), 0.004, range(9 * p_, 12 * p_ + 1)) for dz in (-0.006, 0.006)]
        fs += [tuple(len(vs) + i for i in f) for f in paroi_(r, False)]
        vs += [p for q in r for p in q]
    _BOOT.append(("inox", vs, fs))
    return _BOOT


def bottes(zone: str, x: float, y: float, z: float, m: str, rz: float = 0.0, envers: bool = False, ec: float = 0.13) -> None:
    """paire de chaussures de ski ; envers=True : retournées sur un séchoir"""
    for s in (-1, 1):
        o = tuple(xf([(s * ec / 2, 0, 0)], (x, y, z), rz)[0])
        for q, vs, fs in _botte():
            add(zone, q or m, xf(vs, o, rz, rx=pi if envers else 0), fs)


def casque(zone: str, x: float, y: float, z: float, m: str, rz: float = 0.0) -> None:
    """casque et masque de ski posés, visière vers -y"""
    P = _anneaux([(0.118, 0.040), (0.125, 0.075), (0.120, 0.120), (0.100, 0.158), (0.062, 0.182), (0.0001, 0.190)], 2)
    seg = 24
    tour = lambda R: [(r * math.cos(2 * pi * k / seg), 1.17 * r * math.sin(2 * pi * k / seg), h) for r, h in R for k in range(seg)]
    fs = lambda n: [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]
    pose = lambda vs: xf(vs, (x, y, z), rz)
    add(zone, m, pose(tour(P)), fs(len(P)))
    add(zone, "noir", pose(tour([(0.108, 0.034), (0.119, 0.034), (0.1195, 0.046)])), fs(3))  # jonc
    for s in (-1, 1):
        o = pose([(s * 0.104, 0.030, 0.045)])[0]
        soft(zone, "noir", tuple(o), (0.030, 0.095, 0.090), 0.014, 0, 4, rz)  # oreillettes
    bande = lambda d, h0, h1, a0, a1, n: [((0.1235 + d - 0.05 * max(0, h - 0.10)) * math.cos(q), 1.17 * (0.1235 + d - 0.05 * max(0, h - 0.10)) * math.sin(q), h) for h in (h0, h1) for q in np.linspace(a0, a1, n)]
    ruban = lambda n: [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]
    add(zone, "noir", pose(bande(0.004, 0.086, 0.112, -0.30, pi + 0.30, 15)), ruban(15))  # sangle du masque
    a0, a1, n = -pi / 2 - 0.98, -pi / 2 + 0.98, 12
    vs = [*bande(0.004, 0.056, 0.140, a0, a1, n), *bande(0.021, 0.062, 0.134, a0 + 0.05, a1 - 0.05, n)]
    k_ = [(k, k + 1, 2 * n + k + 1, 2 * n + k) for k in range(n - 1)] + [(n + k + 1, n + k, 3 * n + k, 3 * n + k + 1) for k in range(n - 1)] + [(n, 0, 2 * n, 3 * n), (n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1)]
    add(zone, "noir", pose(vs), k_)
    add(zone, "ecran", pose(bande(0.021, 0.062, 0.134, a0 + 0.05, a1 - 0.05, n)), ruban(n))


@gen
def seche_chaussures(zone, z, w, rangs=4, n=6, couleurs=("noir", "bleu", "rouge", "blanc", "joint")):
    """séchoir mural à air tiède : chaussures retournées sur des tubes, rangs x n paires"""
    part("support", "séchoir à chaussures ventilé", "equipement")
    rbox(zone, "inox", (0, -0.09, z + 0.10), (w, 0, z + 1.88), 0.01)
    p = w / n
    for r in range(rangs):
        h = 0.20 + r * 0.42
        box(zone, "noir", (0.02, -0.11, z + h), (w - 0.02, -0.09, z + h + 0.03), skip="N", lm=0.3)
        for i in range(n):
            for s in (-1, 1):
                barre(zone, ((i + 0.5) * p + s * 0.075, -0.09, z + h + 0.015), ((i + 0.5) * p + s * 0.075, -0.20, z + h + 0.10), "inox", 0.014, 6)
    part("chaussures", "chaussures de ski", "decoration")
    for r in range(rangs):
        h = 0.20 + r * 0.42
        for i in range(n):
            if (r * n + i) % 3 == 1:  # des tubes restent libres
                continue
            bottes(zone, (i + 0.5) * p, -0.21, z + h + 0.36, couleurs[(r * 2 + i) % len(couleurs)], pi, True, 0.15)
    part(None)
    solid(zone, 0, -0.40, w, 0, z, z + 1.9)


@gen
def banc_lattes(zone, x0, y0, x1, y1, z, h=0.45):
    """banc à lattes, égouttoir à chaussures dessous"""
    part("banc", "banc à lattes", "mobilier")
    n = max(3, round((y1 - y0) / 0.105))
    pas = (y1 - y0 + 0.015) / n
    for k in range(n):
        rbox(zone, "chene", (x0, y0 + k * pas, z + h - 0.03), (x1, y0 + (k + 1) * pas - 0.015, z + h), 0.006)
    for i in range(3):
        x = x0 + 0.10 + (x1 - x0 - 0.23) * i / 2
        for y in (y0 + 0.02, y1 - 0.05):
            rbox(zone, "noir", (x, y, z), (x + 0.03, y + 0.03, z + h - 0.03), 0.004, 1)
        rbox(zone, "noir", (x, y0 + 0.05, z + h - 0.06), (x + 0.03, y1 - 0.05, z + h - 0.03), 0.004, 1)
    box(zone, "inox", (x0 + 0.10, y0 + 0.03, z + 0.10), (x1 - 0.10, y1 - 0.03, z + 0.112), lm=0.3)
    part("chaussures", "chaussures du retour de ski", "decoration")
    for i, m in enumerate(("noir", "bleu")):
        bottes(zone, x0 + 0.42 + i * 0.72, (y0 + y1) / 2 + 0.01, z + 0.112, m, 0)
    part(None)
    solid(zone, x0, y0, x1, y1, z, z + h)


# ---------------------------------------------------------------- technique
def tourne(zone: str, m: str, prof: list, c: tuple, axe: tuple = (0, -1, 0), seg: int = 24) -> None:
    """solide de révolution d'axe quelconque, de centre c ; prof = [(rayon, distance le long de l'axe)], fermé en anneau si le dernier point rejoint le premier"""
    a, o, seg, n = V(axe).normalized(), V(c), fin(seg), len(prof)
    u = V((1, 0, 0)) if abs(a.x) < 0.9 else V((0, 1, 0))
    u = (u - a * u.dot(a)).normalized()
    v = a.cross(u)
    vs = [tuple(o + a * d + (u * math.cos(q) + v * math.sin(q)) * r) for r, d in prof for q in np.linspace(0, 2 * pi, seg, endpoint=False)]
    fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]
    if prof[0] != prof[-1]:
        for i, haut in ((0, False), (n - 1, True)):
            if prof[i][0] > 1e-4:
                couvercle(vs, fs, range(i * seg, (i + 1) * seg), haut)
    add(zone, m, vs, plein(vs, fs))


def bague(zone: str, m: str, c: tuple, axe: tuple, r: float, l: float, ep: float = 0.0015) -> None:
    """anneau mince autour d'un tube : repère de couleur, manchon, joint"""
    tourne(zone, m, [(r - 0.001, -l / 2), (r + ep, -l / 2), (r + ep, l / 2), (r - 0.001, l / 2), (r - 0.001, -l / 2)], c, axe, 14)


def collier(zone: str, p: tuple, axe: tuple, r: float, mur: tuple) -> None:
    """collier de fixation autour d'un tube, et sa tige jusqu'au point `mur`"""
    bague(zone, "acier", p, axe, r, 0.020, 0.003)
    d = (V(mur) - V(p)).normalized()
    barre(zone, tuple(V(p) + d * r), mur, "acier", 0.004, 6)


def vanne(zone: str, c: tuple, axe: tuple, m: str, r: float = 0.014, face: tuple = (0, -1, 0)) -> None:
    """vanne à boisseau en laiton sur un tube de rayon r ; papillon de couleur tourné vers `face`"""
    tourne(zone, "laiton", [(r * 1.1, -0.036), (r * 1.65, -0.036), (r * 1.65, -0.020), (r * 1.3, -0.016), (r * 1.85, -0.007), (r * 1.85, 0.007), (r * 1.3, 0.016), (r * 1.65, 0.020), (r * 1.65, 0.036), (r * 1.1, 0.036)], c, axe, 12)
    f, a, o = V(face).normalized(), V(axe).normalized(), V(c)
    barre(zone, tuple(o + f * r * 1.5), tuple(o + f * (r * 1.5 + 0.022)), "laiton", 0.005, 8)
    h = o + f * (r * 1.5 + 0.022)
    sweep(zone, m, [tuple(h - a * 0.026 + f * 0.004), tuple(h - a * 0.012), tuple(h), tuple(h + a * 0.012), tuple(h + a * 0.026 + f * 0.004)], [0.0055, 0.007, 0.0075, 0.007, 0.0055], 8)


def cadran(zone: str, c: tuple, r: float = 0.028, q: float = 0.6, tour: str = "noir", face: tuple = (0, -1, 0)) -> None:
    """thermomètre ou manomètre rond : boîtier, fond blanc, aiguille à l'angle q"""
    f, o = V(face).normalized(), V(c)
    tourne(zone, tour, [(r * 0.86, 0), (r, 0.003), (r, 0.016), (r * 0.95, 0.019), (r * 0.88, 0.019), (r * 0.86, 0.015), (0.0001, 0.015)], c, face, 20)
    tourne(zone, "ceram", [(r * 0.85, 0.0145), (r * 0.85, 0.0160), (0.0001, 0.0160)], c, face, 20)
    u = f.cross(V((0, 0, 1))).normalized()
    d, s = u * math.sin(q) + V((0, 0, 1)) * math.cos(q), o + f * 0.0172
    barre(zone, tuple(s - d * r * 0.18), tuple(s + d * r * 0.66), "noir", 0.0010, 5)
    for i in range(7):  # graduations
        t = -2.1 + i * 0.7
        e = u * math.sin(t) + V((0, 0, 1)) * math.cos(t)
        barre(zone, tuple(s - f * 0.0008 + e * r * 0.68), tuple(s - f * 0.0008 + e * r * 0.80), "joint", 0.0007, 4)


def etiquette(zone: str, m: str, c: tuple, r: float, z0: float, z1: float, q: float, l: float, n: int = 8) -> None:
    """étiquette de largeur l collée sur un cylindre vertical de rayon r, dans la direction q (radians depuis l'est)"""
    a = l / r / 2
    vs = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t), c[2] + z) for z in (z0, z1) for t in np.linspace(q - a, q + a, n + 1)]
    add(zone, m, vs, [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)])


def isole(zone: str, pts: list, r: float = 0.024, repere: str = "", rayon: float = 0.07, d: float = 0.12) -> None:
    """tube sous manchon isolant ; repère de couleur (aller rouge, retour bleu) à la distance d du premier point"""
    tuyau(zone, "isolant", pts, r, 10, rayon)
    a, b = V(pts[0]), V(pts[1])
    u = (b - a).normalized()
    if repere:
        bague(zone, repere, tuple(a + u * d), tuple(u), r, 0.034)
    bague(zone, "acier", tuple(a + u * 0.008), tuple(u), r, 0.014, 0.0008)


def gaine_air(zone: str, pts: list, r: float = 0.064, rayon: float = 0.13) -> None:
    """gaine de ventilation en mousse rigide, avec ses manchons de raccord"""
    tuyau(zone, "isolant", pts, r, 14, rayon)
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = V(a), V(b)
        l, u = (b - a).length, (b - a).normalized()
        n = int(l / 0.75)
        for k in range(n):
            bague(zone, "coque", tuple(a + u * (l * (k + 0.5) / n)), tuple(u), r, 0.055, 0.005)
        if i == 0:
            tourne(zone, "coque", [(r + 0.016, 0), (r + 0.016, 0.010), (r + 0.007, 0.014), (r + 0.007, 0.055), (r - 0.001, 0.055)], tuple(a), tuple(u), 24)


@gen
def ballon(zone, x, y, z, r=0.31, h=1.85, m="blanc", tubes=("rouge", "bleu"), ztube=2.45, vannes=True):
    """ballon à jaquette, façade vers -y : pieds, trappe de visite, thermostat et thermomètre, couvercle rapporté, départs isolés jusqu'au plafond ; tubes = couleur des repères"""
    for i in range(3):
        q = pi / 2 + i * 2 * pi / 3
        cylindre(zone, "noir", (x + 0.7 * r * math.cos(q), y + 0.7 * r * math.sin(q), z), (x + 0.7 * r * math.cos(q), y + 0.7 * r * math.sin(q), z + 0.05), 0.022, 10)
    lathe(zone, "noir", [(r * 0.94, 0.040), (r - 0.004, 0.044), (r - 0.004, 0.090)], (x, y, z), 36)
    n = max(3, int((h - 0.20) / 0.16))
    lathe(zone, m, [(r - 0.012, 0.086), (r - 0.003, 0.090), (r, 0.100), *((r, 0.100 + (h - 0.190) * i / n) for i in range(1, n + 1)), (r - 0.003, h - 0.080), (r - 0.012, h - 0.076)], (x, y, z), 36)
    lathe(zone, "joint", [(r - 0.012, h - 0.080), (r - 0.012, h - 0.064)], (x, y, z), 36)
    lathe(zone, m, [(r - 0.012, h - 0.068), (r - 0.002, h - 0.066), (r + 0.001, h - 0.060), (r + 0.001, h - 0.022), (r - 0.004, h - 0.010), (r - 0.016, h - 0.003), (r - 0.034, h)], (x, y, z), 36)
    # thermostat et thermomètre
    a, f = z + 0.66 * h, y - r
    rbox(zone, "coque", (x - 0.060, f - 0.020, a - 0.075), (x + 0.060, f + 0.030, a + 0.085), 0.010)
    cadran(zone, (x, f - 0.019, a + 0.035), 0.030, -0.7)
    box(zone, "verrenoir", (x - 0.042, f - 0.0215, a - 0.055), (x + 0.042, f - 0.020, a - 0.020), skip="N", lm=0.2)
    box(zone, "ledvert", (x - 0.030, f - 0.0220, a - 0.043), (x - 0.006, f - 0.0215, a - 0.033), skip="N", lm=0.2)
    # trappe de visite et thermoplongeur, câble jusqu'au mur
    if vannes:
        c = (x, f + 0.018, z + 0.40)
        tourne(zone, m, [(0.098, 0), (0.098, 0.028), (0.093, 0.033), (0.0001, 0.034)], c, seg=28)
        for i in range(6):
            q = i * pi / 3
            cylindre(zone, "acier", (c[0] + 0.080 * math.cos(q), c[1] - 0.033, c[2] + 0.080 * math.sin(q)), (c[0] + 0.080 * math.cos(q), c[1] - 0.038, c[2] + 0.080 * math.sin(q)), 0.006, 6)
        tourne(zone, "noir", [(0.036, 0.030), (0.036, 0.078), (0.031, 0.086), (0.0001, 0.087)], c, seg=20)
        tuyau(zone, "noir", [(x, c[1] - 0.060, c[2] - 0.034), (x, c[1] - 0.060, z + 0.10), (x + r * 0.75, c[1] - 0.060, z + 0.012), (x + r + 0.05, y, z + 0.012)], 0.0038, 6, 0.10)
    else:
        cylindre(zone, "laiton", (x, f + 0.010, z + 0.22), (x, f - 0.035, z + 0.22), 0.011, 10)  # vidange
        cylindre(zone, "noir", (x, f - 0.035, z + 0.22), (x, f - 0.055, z + 0.22), 0.014, 10)
    etiquette(zone, "laque", (x, y, z), r + 0.0012, 0.52 * h, 0.52 * h + 0.075, -pi / 2 + 0.55, 0.11)
    etiquette(zone, "joint", (x, y, z), r + 0.0018, 0.52 * h + 0.060, 0.52 * h + 0.068, -pi / 2 + 0.55, 0.09)
    for i in range(3):
        etiquette(zone, "bac", (x, y, z), r + 0.0018, 0.52 * h + 0.012 + i * 0.014, 0.52 * h + 0.016 + i * 0.014, -pi / 2 + 0.55, 0.09)
    # raccords du dessus
    for i, c in enumerate(tubes):
        q = x + (i - (len(tubes) - 1) / 2) * 0.17
        b = z + h
        tourne(zone, "laiton", [(0.020, -0.004), (0.020, 0.012), (0.024, 0.013), (0.024, 0.030), (0.016, 0.034)], (q, y, b), (0, 0, 1), 12)
        k = b + 0.030
        if vannes:
            cylindre(zone, "cuivre", (q, y, b + 0.02), (q, y, b + 0.150), 0.011, 10)
            vanne(zone, (q, y, b + 0.085), (0, 0, 1), c, 0.012)
            k = b + 0.130
        isole(zone, [(q, y, k), (q, y, z + ztube), (q, y + r - 0.02, z + ztube)], 0.023, c, d=0.10)
    solid(zone, x - r, y - r, x + r, y + r, 0, h)


@gen
def module_hydraulique(zone, z, w=0.55, p=0.48, h=1.75):
    """module intérieur de la pompe à chaleur"""
    box(zone, "noir", (0.02, -p + 0.03, z), (w - 0.02, -0.01, z + 0.05), skip="B", lm=0.3)
    rbox(zone, "blanc", (0, -p + 0.022, z + 0.05), (w, 0, z + h), 0.008)
    rbox(zone, "blanc", (0.002, -p, z + 0.052), (w - 0.002, -p + 0.020, z + 0.918), 0.008)
    rbox(zone, "blanc", (0.002, -p, z + 0.922), (w - 0.002, -p + 0.020, z + h - 0.002), 0.008)
    rbox(zone, "verrenoir", (w / 2 - 0.115, -p - 0.006, z + 1.32), (w / 2 + 0.115, -p + 0.004, z + 1.47), 0.005)
    box(zone, "ledvert", (w / 2 - 0.07, -p - 0.0068, z + 1.40), (w / 2 + 0.01, -p - 0.0060, z + 1.43), skip="N", lm=0.2)
    for i, c in enumerate(("rouge", "bleu")):
        isole(zone, [(0.12 + i * 0.13, -p / 2, z + h), (0.12 + i * 0.13, -p / 2, z + 2.42)], 0.024, c)
    tuyau(zone, "cuivre", [(0.38, -p / 2, z + h), (0.38, -p / 2, z + 2.42)], 0.012)
    vanne(zone, (0.38, -p / 2, z + h + 0.16), (0, 0, 1), "rouge", 0.013)
    solid(zone, 0, -p, w, 0, 0, h)


@gen
def vase(zone, x, y, z, r=0.17, m="rouge", trace=()):
    """vase d'expansion mural, dos vers x décroissant : deux coques serties, collier au mur, étiquette ; trace = suite du tube de raccordement"""
    dome = [(max(1e-4, r * math.cos(t) ** 0.72), 0.055 + 0.145 * math.sin(t)) for t in np.linspace(0, pi / 2, 9)]
    lathe(zone, m, [(q, -d) for q, d in dome[::-1]] + dome, (x, y, z), 32)
    tourne(zone, m, [(r - 0.003, -0.007), (r + 0.007, -0.006), (r + 0.007, 0.006), (r - 0.003, 0.007), (r - 0.003, -0.007)], (x, y, z), (0, 0, 1), 32)
    lathe(zone, "noir", [(0.016, 0.195), (0.016, 0.212), (0.012, 0.216)], (x, y, z), 12)
    lathe(zone, "laiton", [(0.013, -0.232), (0.019, -0.230), (0.019, -0.206), (0.013, -0.196)], (x, y, z), 8)
    bague(zone, "noir", (x, y, z - 0.036), (0, 0, 1), r, 0.022, 0.0025)
    box(zone, "noir", (x - r - 0.04, y - 0.02, z - 0.10), (x - r + 0.004, y + 0.02, z + 0.03), lm=0.3)
    etiquette(zone, "laque", (x, y, z), r + 0.0014, 0.014, 0.054, -0.25, 0.15)
    etiquette(zone, "joint", (x, y, z), r + 0.0020, 0.040, 0.047, -0.25, 0.12)
    etiquette(zone, "bac", (x, y, z), r + 0.0020, 0.024, 0.028, -0.25, 0.12)
    tuyau(zone, "cuivre", [(x, y, z - 0.225), (x, y, z - 0.34), *trace], 0.009, 7, 0.04)
    if len(trace) > 1:
        a, b = V(trace[0]), V(trace[1])
        vanne(zone, tuple((a + b) / 2), tuple(b - a), m if m != "blanc" else "bleu", 0.010, (1, 0, 0))


@gen
def centrale_vmc(zone, x, y, z, L=1.0, p=0.58, h=0.36, portes=False, condensats=()):
    """centrale de ventilation double flux murale, dos à x, longueur le long de y ; portes = façade détaillée ; condensats = suite du tube d'évacuation"""
    rbox(zone, "blanc", (x, y, z), (x + p, y + L, z + h), 0.012)
    s = 0.0
    if portes:
        s = 0.014
        for a, b in ((0.006, L / 2 - 0.0015), (L / 2 + 0.0015, L - 0.006)):
            rbox(zone, "blanc", (x + p - 0.004, y + a, z + 0.006), (x + p + s, y + b, z + h - 0.006), 0.005)
        for u in (0.16, 0.84):  # trappes des filtres
            rbox(zone, "coque", (x + p + s - 0.004, y + u * L - 0.075, z + h - 0.075), (x + p + s + 0.007, y + u * L + 0.075, z + h - 0.040), 0.004)
    for u in (0.07, L - 0.07):
        cylindre(zone, "inox", (x + p + s, y + u, z + (0.05 if portes else h - 0.05)), (x + p + s + 0.012, y + u, z + (0.05 if portes else h - 0.05)), 0.014, 10)
    if not portes:
        box(zone, "joint", (x + p, y + L / 2 - 0.0015, z + 0.02), (x + p + 0.0008, y + L / 2 + 0.0015, z + h - 0.02), skip="WNSTB", lm=0.2)
    box(zone, "verrenoir", (x + p + s, y + 0.16, z + 0.06), (x + p + s + 0.004, y + 0.34, z + 0.13), skip="W", lm=0.2)
    box(zone, "ledvert", (x + p + s + 0.004, y + 0.18, z + 0.085), (x + p + s + 0.005, y + 0.23, z + 0.105), skip="WNSTB", lm=0.2)
    if condensats:
        tuyau(zone, "laque", condensats, 0.016, 10, 0.045)
        bague(zone, "laque", tuple(V(condensats[0]) - V((0, 0, 0.03))), (0, 0, 1), 0.016, 0.03, 0.004)


@gen
def tabouret(zone, x, y, z, m="chene", h=0.45):
    """tabouret rond, rangé sous la table quand il ne sert pas"""
    lathe(zone, m, [(0.150, -0.030), (0.165, -0.024), (0.168, -0.008), (0.160, 0.0), (0.0001, -0.004)], (x, y, z + h), 28)
    for i in range(4):
        q = pi / 4 + i * pi / 2
        sweep(zone, "noir", [(x + 0.105 * math.cos(q), y + 0.105 * math.sin(q), z + h - 0.028), (x + 0.160 * math.cos(q), y + 0.160 * math.sin(q), z)], 0.010, 8)
    solid(zone, x - 0.17, y - 0.17, x + 0.17, y + 0.17, 0, h)


def rail(zone: str, x0: float, x1: float, z: float) -> None:
    """rail de fixation galvanisé et percé, au mur"""
    box(zone, "bac", (x0, -0.022, z - 0.020), (x1, 0, z + 0.020), skip="N", lm=0.3)
    n = int((x1 - x0) / 0.055)
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        box(zone, "joint", (x - 0.014, -0.0224, z - 0.0055), (x + 0.014, -0.022, z + 0.0055), skip="NTBEW", lm=0.1)


def groupe_depart(zone: str, x: float, z: float) -> None:
    """groupe de départ de chauffage du commerce : coque isolante, une vanne à thermomètre par tube, circulateur sur l'aller"""
    f = -0.215
    rbox(zone, "coque", (x - 0.125, f, z), (x + 0.125, -0.050, z + 0.385), 0.016)
    box(zone, "joint", (x - 0.0015, f - 0.0006, z + 0.014), (x + 0.0015, f, z + 0.371), skip="N", lm=0.2)
    for s, m, q in ((-1, "rouge", 0.5), (1, "bleu", -0.6)):
        c = (x + s * 0.0625, f, z + 0.300)
        tourne(zone, m, [(0.030, 0), (0.037, 0.001), (0.037, 0.008), (0.030, 0.009)], c)
        cadran(zone, (c[0], f - 0.008, c[2]), 0.034, q)
    c = (x - 0.0625, f + 0.004, z + 0.120)
    tourne(zone, "noirmat", [(0.053, 0), (0.053, 0.034), (0.049, 0.041), (0.046, 0.042)], c, seg=28)
    tourne(zone, "bac", [(0.046, 0.040), (0.046, 0.0445), (0.043, 0.0465), (0.0001, 0.0465)], c, seg=28)
    tourne(zone, "noir", [(0.016, 0.045), (0.016, 0.055), (0.013, 0.058), (0.0001, 0.058)], c, seg=16)
    box(zone, "ledvert", (x - 0.0725, f - 0.0432, z + 0.148), (x - 0.0525, f - 0.0425, z + 0.152), skip="N", lm=0.2)
    rbox(zone, "bac", (x + 0.030, f - 0.004, z + 0.050), (x + 0.095, f + 0.010, z + 0.190), 0.004)  # plaque du groupe
    tuyau(zone, "noir", [(x - 0.0625, f - 0.018, z + 0.070), (x - 0.0625, f - 0.018, z - 0.012), (x - 0.150, -0.110, z - 0.012), (x - 0.150, -0.030, z + 0.050), (x - 0.150, -0.030, z + 0.470)], 0.0036, 6, 0.04)


@gen
def pompes(zone, z, w, n=3):
    """panoplie : un départ de chauffage par logement et un pour les combles, sur collecteur isolé, avec compteurs d'énergie"""
    part("panoplie", "circulateurs, vannes et compteurs", "equipement")
    p, bout = w / n, w - 0.14
    for q in (z + 1.98, z + 0.62):
        rail(zone, 0.02, w - 0.02, q)
    rbox(zone, "coque", (0.05, -0.205, z + 0.800), (bout, -0.055, z + 0.915), 0.016)  # collecteur
    for q in (0.30, bout - 0.25):
        rbox(zone, "acier", (q - 0.015, -0.19, z + 0.784), (q + 0.015, -0.02, z + 0.800), 0.002, 1)
        box(zone, "acier", (q - 0.015, -0.026, z + 0.60), (q + 0.015, -0.020, z + 0.800), lm=0.3)
    for i in range(n):
        x = (i + 0.5) * p
        groupe_depart(zone, x, z + 0.950)
        for d, m in ((-0.0625, "rouge"), (0.0625, "bleu")):
            cylindre(zone, "laiton", (x + d, -0.130, z + 0.910), (x + d, -0.130, z + 0.955), 0.018, 10)
            cylindre(zone, "cuivre", (x + d, -0.130, z + 1.330), (x + d, -0.130, z + 1.66 if d > 0 else z + 1.50), 0.012, 10)
            vanne(zone, (x + d, -0.130, z + 1.405), (0, 0, 1), m, 0.013)
            isole(zone, [(x + d, -0.130, z + (1.64 if d > 0 else 1.475)), (x + d, -0.130, z + 2.40)], 0.024, m, d=0.14)
            collier(zone, (x + d, -0.130, z + 1.98), (0, 0, 1), 0.024, (x + d, -0.022, z + 1.98))
        # compteur d'énergie, sur le retour
        c = (x + 0.0625, -0.130, z + 1.545)
        tourne(zone, "laiton", [(0.013, -0.060), (0.020, -0.060), (0.020, -0.042), (0.015, -0.036), (0.015, 0.036), (0.020, 0.042), (0.020, 0.060), (0.013, 0.060)], c, (0, 0, 1), 12)
        rbox(zone, "laque", (c[0] - 0.045, -0.205, c[2] - 0.040), (c[0] + 0.045, -0.150, c[2] + 0.040), 0.006)
        box(zone, "verrenoir", (c[0] - 0.032, -0.2056, c[2] + 0.004), (c[0] + 0.032, -0.205, c[2] + 0.026), skip="N", lm=0.2)
        cylindre(zone, "bac", (c[0], -0.2065, c[2] - 0.016), (c[0], -0.204, c[2] - 0.016), 0.006, 8)
        # alimentation : tube et boîte au mur
        cylindre(zone, "bac", (x - 0.150, -0.014, z + 1.52), (x - 0.150, -0.014, z + 2.62), 0.010, 8)
        rbox(zone, "laque", (x - 0.190, -0.045, z + 1.42), (x - 0.110, 0, z + 1.52), 0.005)
    # aller et retour vers le ballon tampon ; le retour passe par le pot à boues
    a, b = w - 0.015, w - 0.085
    isole(zone, [(bout - 0.01, -0.165, z + 0.857), (a, -0.165, z + 0.857), (a, -0.165, z + 2.40)], 0.026, "", 0.07)
    bague(zone, "rouge", (a, -0.165, z + 1.62), (0, 0, 1), 0.026, 0.034)
    isole(zone, [(b, -0.085, z + 0.72), (b, -0.085, z + 2.40)], 0.026, "bleu", d=0.90)
    for q, y in ((a, -0.165), (b, -0.085)):
        collier(zone, (q, y, z + 1.98), (0, 0, 1), 0.026, (q, -0.022, z + 1.98))
    tuyau(zone, "cuivre", [(b - 0.03, -0.085, z + 0.50), (bout - 0.10, -0.085, z + 0.50), (bout - 0.10, -0.110, z + 0.81)], 0.014, 10, 0.05)
    vanne(zone, (bout - 0.10, -0.100, z + 0.68), (0, 0, 1), "bleu", 0.015)
    part("pot-a-boues", "pot à boues et filtre", "equipement")
    lathe(zone, "coque", [(0.040, 0.075), (0.050, 0.080), (0.053, 0.092), (0.053, 0.210), (0.050, 0.222), (0.040, 0.228)], (b, -0.085, z + 0.42), 22)
    lathe(zone, "laiton", [(0.020, 0.222), (0.030, 0.226), (0.030, 0.262), (0.022, 0.270), (0.022, 0.305), (0.016, 0.310)], (b, -0.085, z + 0.42), 16)
    lathe(zone, "laiton", [(0.010, 0.0), (0.016, 0.004), (0.016, 0.030), (0.030, 0.040), (0.036, 0.078)], (b, -0.085, z + 0.42), 16)
    cylindre(zone, "rouge", (b, -0.100, z + 0.44), (b, -0.135, z + 0.44), 0.009, 8)
    part(None)
    solid(zone, 0, -0.30, w, 0, 0, 1.8)


@gen
def arrivee_eau(zone, z, w=0.9):
    """arrivée d'eau : vanne générale, compteur, réducteur de pression, filtre et anti-tartre, colonne isolée vers la nourrice"""
    for q in (z + 0.80, z + 1.98):
        rail(zone, 0.0, w, q)
    y, h = -0.120, z + 1.10
    tuyau(zone, "noir", [(0.06, y, z + 0.02), (0.06, y, z + 0.86)], 0.017, 10)
    for q in (0.10, 0.55):
        bague(zone, "bleu", (0.06, y, z + q), (0, 0, 1), 0.017, 0.10, 0.0006)
    collier(zone, (0.06, y, z + 0.80), (0, 0, 1), 0.017, (0.06, -0.022, z + 0.80))
    tourne(zone, "laiton", [(0.019, 0), (0.026, 0.002), (0.026, 0.030), (0.018, 0.036)], (0.06, y, z + 0.85), (0, 0, 1), 8)
    tuyau(zone, "cuivre", [(0.06, y, z + 0.88), (0.06, y, h), (w - 0.06, y, h), (w - 0.06, y, h + 0.20)], 0.013, 10, 0.04)
    vanne(zone, (0.06, y, z + 0.97), (0, 0, 1), "rouge", 0.016)
    # compteur
    c = (0.185, y + 0.010, h)
    tourne(zone, "laiton", [(0.014, -0.060), (0.021, -0.060), (0.021, -0.044), (0.016, -0.038), (0.016, 0.038), (0.021, 0.044), (0.021, 0.060), (0.014, 0.060)], (c[0], y, h), (1, 0, 0), 12)
    tourne(zone, "laiton", [(0.036, 0), (0.038, 0.004), (0.038, 0.030), (0.034, 0.034)], c, seg=22)
    tourne(zone, "bleu", [(0.036, 0.032), (0.039, 0.036), (0.039, 0.052), (0.036, 0.055), (0.031, 0.055), (0.031, 0.050), (0.0001, 0.050)], c, seg=22)
    cadran(zone, (c[0], c[1] - 0.036, h), 0.030, 1.1, "bleu")
    # réducteur de pression et son manomètre
    lathe(zone, "laiton", [(0.018, -0.030), (0.024, -0.024), (0.024, 0.020), (0.030, 0.026), (0.030, 0.052), (0.020, 0.062), (0.012, 0.066)], (0.335, y, h), 18)
    cadran(zone, (0.335, y - 0.024, h - 0.004), 0.024, 0.2)
    # filtre et anti-tartre
    for x, m in ((0.470, "bleu"), (0.640, "ceram")):
        lathe(zone, "noir", [(0.050, -0.052), (0.066, -0.048), (0.066, -0.004), (0.058, 0.010), (0.040, 0.026), (0.020, 0.030)], (x, y, h), 26)
        lathe(zone, m, [(0.030, -0.320), (0.046, -0.316), (0.055, -0.300), (0.058, -0.180), (0.060, -0.066), (0.060, -0.050)], (x, y, h), 26)
        lathe(zone, "noir", [(0.062, -0.074), (0.068, -0.072), (0.068, -0.052), (0.062, -0.0505)], (x, y, h), 26)
        cylindre(zone, "rouge", (x, y, h + 0.026), (x, y, h + 0.038), 0.008, 10)
        etiquette(zone, "laque", (x, y, h), 0.0595, -0.230, -0.140, -pi / 2, 0.06)
    vanne(zone, (0.405, y, h), (1, 0, 0), "bleu", 0.015)
    vanne(zone, (0.755, y, h), (1, 0, 0), "bleu", 0.015)
    isole(zone, [(w - 0.06, y, h + 0.18), (w - 0.06, y, z + 2.42)], 0.024, "bleu", d=0.30)
    collier(zone, (w - 0.06, y, z + 1.98), (0, 0, 1), 0.024, (w - 0.06, -0.022, z + 1.98))
    solid(zone, 0, -0.22, w, 0, 0, 1.7)


@gen
def tableau_elec(zone, z, w=0.60, h=1.15, rangs=5, prof=0.14, modules=False):
    """tableau électrique ; modules = disjoncteurs dessinés un à un, avec leurs étiquettes et la goulotte jusqu'au plafond"""
    rbox(zone, "blanc", (0, -prof, z + 0.80), (w, 0, z + 0.80 + h), 0.012)
    for r in range(rangs):
        a = z + 0.90 + r * (h - 0.14) / rangs
        if modules:
            box(zone, "laque", (0.05, -prof - 0.010, a), (w - 0.05, -prof, a + 0.085), skip="N", lm=0.3)
            box(zone, "pages", (0.05, -prof - 0.0035, a + 0.098), (w - 0.05, -prof, a + 0.118), skip="N", lm=0.2)
            n, k = int((w - 0.10) / 0.0178), 0
            while k < n:
                e = 4 if k == 0 else 2 if (k + r) % 7 == 3 else 1  # différentiel en tête de rangée, puis disjoncteurs
                q = 0.05 + k * 0.0178
                box(zone, "joint", (q - 0.0004, -prof - 0.0103, a + 0.004), (q + 0.0004, -prof - 0.010, a + 0.081), skip="N", lm=0.1)
                c = q + min(e, n - k) * 0.0089
                rbox(zone, "noir" if e < 4 else "bleu", (c - 0.0045 * min(e, 2), -prof - 0.020, a + 0.036), (c + 0.0045 * min(e, 2), -prof - 0.008, a + 0.054), 0.002, 1)
                k += e
        else:
            box(zone, "noir", (0.05, -prof - 0.003, a), (w - 0.05, -prof, a + 0.09), skip="N", lm=0.3)
            for i in range(9):
                q = 0.07 + i * (w - 0.14) / 9
                box(zone, "laque", (q, -prof - 0.008, a + 0.02), (q + min(0.028, 0.08 * (w - 0.14)), -prof - 0.003, a + 0.07), skip="N", lm=0.2)
    box(zone, "ledvert", (0.06, -prof - 0.004, z + 0.80 + h - 0.05), (0.075, -prof, z + 0.80 + h - 0.035), skip="N", lm=0.2)
    if modules:
        rbox(zone, "blanc", (w / 2 - 0.075, -0.075, z + 0.79 + h), (w / 2 + 0.075, 0, z + 2.645), 0.004)
    solid(zone, 0, -prof, w, 0, 0.5, 2)


@gen
def pac(zone, z, w=1.10, p=0.45, h=1.02, pieds=0.85, mur=0.35):
    """unité extérieure de pompe à chaleur air/eau, teinte sombre, sur châssis surélevé au-dessus de la neige : soufflage vers -y, mur à la distance mur derrière elle"""
    part("chassis", "châssis surélevé, contreventé, et plots antivibratiles", "equipement")
    b = z + pieds
    ya, yb = -p + 0.03, -0.03
    for x in (0.10, w - 0.14):
        for y in (ya, yb - 0.04):
            box(zone, "inox", (x, y, z), (x + 0.04, y + 0.04, b - 0.07), skip="TB", lm=0.4)
            box(zone, "inox", (x - 0.035, y - 0.035, z), (x + 0.075, y + 0.075, z + 0.008), skip="B", lm=0.3)
        box(zone, "inox", (x, ya, b - 0.07), (x + 0.04, yb, b - 0.03), lm=0.4)
        box(zone, "caoutchouc", (x - 0.01, ya, b - 0.03), (x + 0.05, yb, b), lm=0.2)
        for v0, v1 in ((ya + 0.02, yb - 0.02), (yb - 0.02, ya + 0.02)):
            barre(zone, (x + 0.02, v0, z + 0.09), (x + 0.02, v1, b - 0.09), "inox", 0.009, 6)
    for x0, x1 in ((0.12, w - 0.12), (w - 0.12, 0.12)):
        barre(zone, (x0, yb - 0.02, z + 0.09), (x1, yb - 0.02, b - 0.09), "inox", 0.009, 6)
    part("unite", "unité extérieure de la pompe à chaleur", "equipement")
    rbox(zone, "noirmat", (0, -p, b), (w, 0, b + h), 0.02)
    cx, cz, R_ = w * 0.40, b + h / 2, 0.40
    poly(zone, "joint", (cx, -p - 0.002, cz), (1, 0, 0), (0, 0, 1), [(R_ * math.cos(a), R_ * math.sin(a)) for a in np.linspace(0, 2 * pi, 28, endpoint=False)])
    for q in (0.41, 0.31, 0.21, 0.11):
        sweep(zone, "noir", [(cx + q * math.cos(a), -p - 0.012, cz + q * math.sin(a)) for a in np.linspace(0, 2 * pi, 25)], 0.006, 5)
    for k in range(3):
        a = k * pi / 3
        barre(zone, (cx - 0.41 * math.cos(a), -p - 0.014, cz - 0.41 * math.sin(a)), (cx + 0.41 * math.cos(a), -p - 0.014, cz + 0.41 * math.sin(a)), "noir", 0.005, 5)
    box(zone, "fonte", (w - 0.24, -p - 0.003, b + 0.05), (w - 0.03, -p, b + h - 0.05), skip="N", lm=0.4)
    part("condensats", "bac à condensats chauffé, évacuation hors gel vers le local technique", "equipement")
    box(zone, "inox", (0.05, -p + 0.02, b - 0.02), (w - 0.05, -0.02, b), skip="T", lm=0.3)
    tuyau(zone, "isolant", [(w * 0.6, -p / 2, b - 0.02), (w * 0.6, -p / 2, b - 0.07), (w * 0.6, mur - 0.08, b - 0.09), (w * 0.6, mur - 0.08, b - 0.16)], 0.022, 7, 0.04)
    part(None)
    solid(zone, 0, -p, w, 0, z - ZH[zone], z - ZH[zone] + pieds + h)


@gen
def borne(zone, z):
    """borne de recharge murale 7,4 kW et son câble, axe x=0"""
    rbox(zone, "blanc", (-0.10, -0.11, z + 1.05), (0.10, 0, z + 1.42), 0.025)
    box(zone, "ledvert", (-0.05, -0.113, z + 1.345), (0.05, -0.11, z + 1.355), skip="N", lm=0.2)
    pts = [(0.0 + 0.13 * math.sin(a), -0.05 - 0.004 * a, z + 0.95 - 0.16 * math.cos(a)) for a in np.linspace(0, 6 * pi, 40)]
    sweep(zone, "noir", [(0, -0.06, z + 1.06), *pts], 0.011, 5)
    sweep(zone, "noir", [(0.08, -0.13, z + 1.24), (0.08, -0.06, z + 1.20)], [0.030, 0.022], 10)


# ---------------------------------------------------------------- vélos et véhicules
@gen
def velo(zone, x, y, z, incl=68.0, m="bleu", sens=1, adulte=True):
    """VTT semi-vertical : roue arrière au sol à y (côté allée), roue avant levée vers +y*sens ; axe du cadre dans le plan x"""
    k = 1.0 if adulte else 0.78
    a = math.radians(incl)
    R_, E = 0.345, 1.12  # rayon de roue, empattement
    n_ = 2 if FIN else 1

    def P(u: float, v: float, w: float = 0.0) -> tuple:  # u vers l'avant, v vers le haut, w latéral ; la roue arrière reste au sol
        du, dv = u, v - R_
        U, Q = du * math.cos(a) - dv * math.sin(a), du * math.sin(a) + dv * math.cos(a) + R_
        return x + w * k, y + sens * U * k, z + Q * k

    def tube(mm: str, L: list, r, seg: int = 10, n: int = 0) -> None:
        L = [tuple(p) + (0.0,) * (3 - len(p)) for p in L]
        if n:
            r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r) if hasattr(r, "__len__") else r
            L = souple(L, n)
        sweep(zone, mm, [P(*p) for p in L], [q * k for q in r] if hasattr(r, "__len__") else r * k, seg)

    def disque(mm: str, c: tuple, r0: float, r1: float, w0: float, w1: float, seg: int = 24) -> None:
        """couronne plate, axe latéral"""
        seg *= n_
        q = np.arange(seg) / seg * 2 * pi
        vs = [P(c[0] + r * math.cos(t), c[1] + r * math.sin(t), w) for r, w in ((r0, w0), (r1, w0), (r1, w1), (r0, w1)) for t in q]
        add(zone, mm, vs, [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % 4) * seg + (j + 1) % seg, ((i + 1) % 4) * seg + j) for i in range(4) for j in range(seg)], ang=35)

    def roue(cu: float, moyeu: float) -> None:
        seg = 30 * n_
        q = np.arange(seg) / seg * 2 * pi
        def tore(mm: str, S: list, ang: float = 50) -> None:
            vs = [P(cu + r * math.cos(t), R_ + r * math.sin(t), w) for r, w in S for t in q]
            add(zone, mm, vs, [(i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % len(S)) * seg + (j + 1) % seg, ((i + 1) % len(S)) * seg + j) for i in range(len(S)) for j in range(seg)], ang=ang)
        g = 12 if FIN else 7
        tore("caoutchouc", [(R_ - 0.029 + 0.0265 * math.cos(t), 0.0265 * math.sin(t)) for t in np.linspace(-2.45, 2.45, g)])
        tore("noirmat", [(0.309, -0.0145), (0.313, -0.0150), (0.313, 0.0150), (0.309, 0.0145), (0.289, 0.0075), (0.287, 0.0), (0.289, -0.0075)])
        if FIN:  # crampons
            vs, fs = [], []
            for i in range(62):
                for w, l_, h in ((0.0, 0.0065, 0.0), (0.0125, 0.0050, 0.5), (-0.0125, 0.0050, 0.5), (0.0215, 0.0042, 0.0), (-0.0215, 0.0042, 0.0)):
                    t = (i + h) / 62 * 2 * pi
                    r0 = R_ - 0.029 + math.sqrt(max(0.0265**2 - w * w, 0)) - 0.001
                    e = 0.0085 / R_
                    n0 = len(vs)
                    vs += [P(cu + r * math.cos(t + s * e), R_ + r * math.sin(t + s * e), w + d) for r in (r0, r0 + 0.0036) for s in (-1, 1) for d in (-l_, l_)]
                    fs += [tuple(n0 + j for j in g_) for g_ in ((4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))]
            add(zone, "caoutchouc", vs, fs, ang=30)
        nr = 28 if FIN else 14
        for i in range(nr):  # rayons croisés
            t, s = i / nr * 2 * pi, 1 if i % 2 else -1
            b_ = t + (0.42 if (i // 2) % 2 else -0.42)
            tube("inox", [(cu + 0.024 * math.cos(b_), R_ + 0.024 * math.sin(b_), s * 0.026), (cu + 0.290 * math.cos(t), R_ + 0.290 * math.sin(t), s * 0.002)], 0.0010 if FIN else 0.0013, 3)
        tube("noirmat", [(cu, R_, -0.032), (cu, R_, -0.024), (cu, R_, 0.024), (cu, R_, 0.032)], [0.027, 0.018, 0.018, 0.027], 12)
        tube("inox", [(cu, R_, -moyeu), (cu, R_, moyeu)], 0.0085, 8)
        disque("inox", (cu, R_), 0.058, 0.080, -0.0375, -0.0357)
        for i in range(5):
            t = i / 5 * 2 * pi
            tube("inox", [(cu + 0.02 * math.cos(t), R_ + 0.02 * math.sin(t), -0.0366), (cu + 0.060 * math.cos(t + 0.35), R_ + 0.060 * math.sin(t + 0.35), -0.0366)], 0.0030, 4)

    roue(0.0, 0.070)
    roue(E, 0.055)
    bb, sb, hb, ht = (0.435, 0.318), (0.302, 0.742), (0.890, 0.775), (0.848, 0.874)
    # cadre : tubes à section variable
    tube(m, [(*bb,), (0.66, 0.560), (*hb,)], [0.0275, 0.0270, 0.0250], 12, 5)
    tube(m, [(*sb,), (0.58, 0.815), (0.856, 0.856)], [0.0165, 0.0175, 0.0205], 12, 5)
    tube(m, [(*bb,), (0.288, 0.786)], 0.0172, 12)
    tube(m, [(hb[0] + 0.006, hb[1] - 0.014), (ht[0] - 0.006, ht[1] + 0.014)], [0.0275, 0.0245], 14)
    tube("noirmat", [(hb[0] + 0.010, hb[1] - 0.024), (hb[0] + 0.005, hb[1] - 0.012)], 0.0285, 14)
    tube("noirmat", [(ht[0] - 0.005, ht[1] + 0.012), (ht[0] - 0.014, ht[1] + 0.034)], [0.0255, 0.0190], 14)
    tube(m, [(*bb, -0.038), (*bb, 0.038)], 0.0235, 14)
    for s in (-1, 1):
        tube(m, [(-0.004, R_ + 0.004, s * 0.068), (0.16, 0.334, s * 0.060), (0.33, 0.322, s * 0.034), (*bb, s * 0.022)], [0.0095, 0.0098, 0.0112, 0.0120], 8, 6)
        tube(m, [(-0.002, R_ + 0.010, s * 0.068), (0.14, 0.530, s * 0.056), (0.262, 0.690, s * 0.022), (0.300, 0.722, s * 0.006)], [0.0080, 0.0078, 0.0082, 0.0085], 8, 6)
        # fourche télescopique : fourreaux, plongeurs, té
        tube("noirmat", [(E, R_ - 0.004, s * 0.054), (E - 0.012, R_ + 0.016, s * 0.062), (0.985, 0.548, s * 0.062)], [0.0150, 0.0185, 0.0190], 12)
        tube("inox", [(0.985, 0.548, s * 0.062), (0.905, 0.735, s * 0.062)], 0.0152, 12)
        tube("noirmat", [(0.912, 0.716, s * 0.062), (0.896, 0.756, s * 0.062)], 0.0198, 12)
    tube("noirmat", [(0.904, 0.738, -0.062), (0.900, 0.752, -0.028), (0.898, 0.756, 0.0), (0.900, 0.752, 0.028), (0.904, 0.738, 0.062)], [0.017, 0.019, 0.021, 0.019, 0.017], 10)
    tube("noirmat", [(0.990, 0.560, -0.060), (1.008, 0.640, -0.036), (1.012, 0.655, 0.0), (1.008, 0.640, 0.036), (0.990, 0.560, 0.060)], 0.0095, 8, 9)
    # poste de pilotage
    tube("noirmat", [(ht[0] - 0.012, ht[1] + 0.036), (ht[0] + 0.038, ht[1] + 0.052)], [0.0190, 0.0180], 12)
    G = [(0.858, 0.952, -0.365), (0.872, 0.950, -0.22), (0.888, 0.936, -0.09), (0.886, 0.926, 0.0), (0.888, 0.936, 0.09), (0.872, 0.950, 0.22), (0.858, 0.952, 0.365)]
    tube("noirmat", G, [0.0110, 0.0110, 0.0135, 0.0159, 0.0135, 0.0110, 0.0110], 10, 15)
    for s in (-1, 1):
        tube("caoutchouc", [(0.8575, 0.952, s * 0.370), (0.8700, 0.950, s * 0.238)], 0.0160, 12)
        tube("noir", [(0.893, 0.940, s * 0.215), (0.918, 0.930, s * 0.250), (0.915, 0.930, s * 0.330)], [0.0070, 0.0050, 0.0040], 6, 6)
        if FIN:
            tube("noir", [(0.900, 0.938, s * 0.205), (0.985, 0.925, s * 0.12), (0.950, 0.830, s * 0.045), (0.880, 0.740, s * 0.028)], 0.0024, 6, 14)
    # selle et tige
    tube("noir", [(0.292, 0.774), (0.246, 0.915)], 0.0150, 12)
    tube("noirmat", [(0.291, 0.778), (0.286, 0.794)], 0.0205, 12)
    S = [(-0.130, 0.012, 0.012, 0.004), (-0.120, 0.056, 0.022, 0.004), (-0.085, 0.072, 0.025, 0.003), (-0.035, 0.056, 0.024, -0.001), (0.020, 0.030, 0.022, -0.002), (0.085, 0.020, 0.021, -0.001), (0.130, 0.017, 0.018, -0.004), (0.146, 0.006, 0.008, -0.009)]
    S = souple(S, len(S) * 2 if FIN else len(S))
    ns = 20 if FIN else 12
    vs = [P(0.238 + u, 0.952 + dz + (h * math.sin(q) if math.sin(q) > 0 else 1.1 * h * math.sin(q)) * abs(math.sin(q)) ** 0.1 * 0.8, max(w, 0.002) * math.copysign(abs(math.cos(q)) ** 0.75, math.cos(q))) for u, w, h, dz in S for q in np.arange(ns) / ns * 2 * pi]
    add(zone, "noirmat", vs, plein(vs, [(i * ns + j, i * ns + (j + 1) % ns, (i + 1) * ns + (j + 1) % ns, (i + 1) * ns + j) for i in range(len(S) - 1) for j in range(ns)] + [tuple(range(ns))[::-1], tuple((len(S) - 1) * ns + j for j in range(ns))]), ang=60)
    for s in (-1, 1):
        tube("inox", [(0.150, 0.938, s * 0.022), (0.215, 0.926, s * 0.022), (0.265, 0.926, s * 0.022), (0.335, 0.940, s * 0.018)], 0.0035, 6)
    # transmission
    disque("noirmat", bb, 0.040, 0.068, 0.0445, 0.0475)
    for i, r in enumerate((0.021, 0.027, 0.034, 0.042, 0.050)):
        disque("inox", (0.0, R_), 0.014, r, 0.058 - 0.0065 * i, 0.0605 - 0.0065 * i, 18)
    c0, c1, r0, r1 = np.array(bb), np.array((0.0, R_)), 0.066, 0.034
    ax_ = math.atan2(c0[1] - c1[1], c0[0] - c1[0])
    da_ = math.acos((r0 - r1) / float(np.linalg.norm(c0 - c1)))
    ch = [(*(c1 + r1 * np.array((math.cos(t), math.sin(t)))), 0.046) for t in np.linspace(ax_ + da_, ax_ + 2 * pi - da_ - 0.9, 9)] + [(-0.012, R_ - 0.075, 0.046), (0.006, R_ - 0.128, 0.046)] + [(*(c0 + r0 * np.array((math.cos(t), math.sin(t)))), 0.046) for t in np.linspace(ax_ - da_ + 0.05, ax_ + da_, 11)]
    tube("noir", [*ch, ch[0]], 0.0038, 5)
    tube("noirmat", [(0.006, R_ - 0.022, 0.074), (-0.010, R_ - 0.066, 0.070), (0.004, R_ - 0.130, 0.052)], [0.013, 0.015, 0.010], 8)
    for c, r in (((-0.006, R_ - 0.078), 0.019), ((0.006, R_ - 0.128), 0.019)):
        disque("noirmat", c, 0.006, r, 0.043, 0.049, 12)
    for s in (-1, 1):
        w = s * 0.058
        q = (bb[0] + s * 0.118, bb[1] - s * 0.122)
        tube("noirmat", [(*bb, w), ((bb[0] + q[0]) / 2, (bb[1] + q[1]) / 2, w + s * 0.006), (*q, w + s * 0.010)], [0.0165, 0.0115, 0.0125], 10)
        vs = [P(q[0] + u, q[1] + v, w + s * (0.030 + d)) for d in (0.0, 0.092) for u, v in ((-0.046, -0.008), (0.046, -0.008), (0.050, 0.0), (0.046, 0.008), (-0.046, 0.008), (-0.050, 0.0))]
        add(zone, "noirmat", vs, plein(vs, [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [tuple(range(6))[::-1], tuple(range(6, 12))]), ang=30)
        tube("inox", [(*q, w + s * 0.008), (*q, w + s * 0.034)], 0.0065, 8)


@gen
def support_velos(zone, x0, x1, y, z, h=1.35, n=6):
    """traverse et butées des vélos semi-verticaux, le long de x"""
    box(zone, "inox", (x0, y - 0.03, z + h), (x1, y + 0.03, z + h + 0.05), lm=0.4)
    for i in range(n):
        x = x0 + 0.03 + (x1 - x0 - 0.09) * i / max(1, n - 1)
        box(zone, "inox", (x, y - 0.02, z), (x + 0.03, y + 0.02, z + h), skip="B", lm=0.4)


@gen
def rehausse_velo(zone, x, y, z, h=0.25, sens=1):
    """gouttière surélevée pour une roue arrière : un vélo sur deux est plus haut, les guidons ne se touchent pas"""
    a, b = sorted((y - 0.20 * sens, y + 0.30 * sens))
    box(zone, "inox", (x - 0.045, a, z + h - 0.020), (x + 0.045, b, z + h - 0.014), lm=0.4)
    for u in (x - 0.045, x + 0.041):
        box(zone, "inox", (u, a, z + h - 0.014), (u + 0.004, b, z + h + 0.030), skip="B", lm=0.3)
    for v in (a + 0.04, b - 0.07):
        box(zone, "inox", (x - 0.015, v, z), (x + 0.015, v + 0.03, z + h - 0.020), skip="TB", lm=0.3)


# ---------------------------------------------------------------- matériel de neige
def tole(zone: str, m: str, G, e: float = 0.003, ang: float = 40) -> None:
    """feuille mince d'épaisseur e : grille de points G[i][j], doublée des deux côtés et fermée sur les bords"""
    G = np.asarray(G, float)
    a, b = G.shape[:2]
    n = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    vs, k = np.concatenate([(G + n * e / 2).reshape(-1, 3), (G - n * e / 2).reshape(-1, 3)]), a * b
    i = lambda p, q: p * b + q
    fs = [(i(p, q), i(p + 1, q), i(p + 1, q + 1), i(p, q + 1)) for p in range(a - 1) for q in range(b - 1)]
    fs += [tuple(k + v for v in f[::-1]) for f in fs]
    bord = [i(0, q) for q in range(b)] + [i(p, b - 1) for p in range(1, a)] + [i(a - 1, q) for q in range(b - 2, -1, -1)] + [i(p, 0) for p in range(a - 2, 0, -1)]
    fs += [(u, v, k + v, k + u) for u, v in zip(bord, bord[1:] + bord[:1])]
    add(zone, m, vs, plein(vs, fs), ang=ang)


def tourne_x(zone: str, m: str, prof: list, c: tuple, seg: int = 28) -> None:
    """solide de révolution d'axe x, de centre c ; prof = [(rayon, abscisse)], fermé en anneau si le dernier point rejoint le premier"""
    seg, n = fin(seg), len(prof)
    vs = [(c[0] + x, c[1] + r * math.cos(q), c[2] + r * math.sin(q)) for r, x in prof for q in np.linspace(0, 2 * pi, seg, endpoint=False)]
    fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]
    if prof[0] != prof[-1]:
        for i, haut in ((0, False), (n - 1, True)):
            if prof[i][0] > 1e-4:
                couvercle(vs, fs, range(i * seg, (i + 1) * seg), haut)
    add(zone, m, vs, plein(vs, fs))


def roue_crampons(zone: str, x0: float, x1: float, y: float, z: float, R: float) -> None:
    """petite roue agricole d'axe x : pneu à chevrons, jante emboutie ; côté visible vers x0 et x1"""
    w = x1 - x0
    p = [(0.745 * R + 0.205 * R * math.copysign(abs(math.cos(q)) ** 0.62, math.cos(q)), w / 2 + w / 2 * math.copysign(abs(math.sin(q)) ** 0.62, math.sin(q))) for q in np.linspace(0, 2 * pi, 21)]
    tourne_x(zone, "caoutchouc", [*p[:-1], p[0]], (x0, y, z), 32)
    n = 13
    for k in range(2 * n):
        s, q = (-1, 1)[k % 2], k * pi / n
        L = [(w / 2 - s * 0.006, 0.0, 0.93, 1.0), (w / 2 + s * w * 0.30, 0.15, 0.93, 1.0), (w / 2 + s * w * 0.50, 0.26, 0.80, 0.90)]
        vs = [(x0 + x, y + r * R * math.cos(q + t + d), z + r * R * math.sin(q + t + d)) for x, t, a, b in L for r, d in ((a, -0.05), (a, 0.05), (b, 0.035), (b, -0.035))]
        fs = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in (0, 1) for j in range(4)] + [(3, 2, 1, 0), (8, 9, 10, 11)]
        add(zone, "caoutchouc", vs, plein(vs, fs), ang=30)
    for a, s in ((x0, 1), (x1, -1)):
        tourne_x(zone, "laque", [(0.56 * R, s * 0.008), (0.53 * R, s * 0.010), (0.485 * R, s * 0.046), (0.30 * R, s * 0.040), (0.24 * R, s * 0.020), (0.0001, s * 0.020)], (a, y, z), 24)
        cylindre(zone, "noir", (a + s * 0.022, y, z), (a + s * 0.002, y, z), 0.10 * R, 14)
        for k in range(4):
            q = k * pi / 2 + 0.4
            cylindre(zone, "inox", (a + s * 0.022, y + 0.175 * R * math.cos(q), z + 0.175 * R * math.sin(q)), (a + s * 0.012, y + 0.175 * R * math.cos(q), z + 0.175 * R * math.sin(q)), 0.032 * R, 6)


@gen
def fraise_a_neige(zone, z):
    """fraise à neige rangée, 0,70 x 1,06 m, dos à y=0 : vis dans son carter, goulotte orientable, moteur, roues à crampons, guidon à leviers"""
    a, b, yc, zc, R, m = 0.03, 0.67, -0.845, z + 0.235, 0.213, "rouge"
    # carter : tôle roulée derrière la vis, joues, racloir et patins
    P = [(-1.045, z + 0.036), (-0.93, z + 0.024)] + [(yc + R * math.cos(q), zc + R * math.sin(q)) for q in np.linspace(-pi / 2, pi / 2, 13)] + [(-0.93, z + 0.452), (-0.985, z + 0.468)]
    tole(zone, m, [[(x, p, q) for x in np.linspace(a, b, 9)] for p, q in P], 0.004)
    J_ = [(-1.050, z + 0.030), (-0.93, z + 0.018)] + [(yc + (R + 0.012) * math.cos(q), zc + (R + 0.012) * math.sin(q)) for q in np.linspace(-pi / 2, pi / 2, 13)] + [(-0.985, z + 0.475), (-1.035, z + 0.36), (-1.060, z + 0.20)]
    for x, s in ((a, -1), (b, 1)):
        vs = [(x + s * d, p, q) for d in (0, 0.005) for p, q in J_]
        n = len(J_)
        add(zone, m, vs, plein(vs, [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]), ang=25)
        rbox(zone, "noir", (min(x + s * 0.005, x + s * 0.013), -0.99, z), (max(x + s * 0.005, x + s * 0.013), -0.80, z + 0.085), 0.003, 1)
        for p, q in ((-0.96, z + 0.060), (-0.84, z + 0.060), (yc, zc), (-0.99, z + 0.40)):
            cylindre(zone, "inox", (x, p, q), (x + s * 0.018, p, q), 0.009, 6)
    rbox(zone, "inox", (a, -1.056, z + 0.018), (b, -1.000, z + 0.026), 0.002, 1)
    # vis : deux rubans dentés de pas opposés, moyeu et carter d'engrenage au centre
    cylindre(zone, "noir", (a, yc, zc), (b, yc, zc), 0.014, 12)
    c = (a + b) / 2
    for s in (-1, 1):
        T = np.linspace(0, 1, 49)
        tole(zone, "noir", [[(c + s * (0.055 + 0.250 * t), yc + r * math.cos(s * t * 3.4 * pi + 0.6), zc + r * math.sin(s * t * 3.4 * pi + 0.6)) for r in (0.105, 0.150, 0.193 - 0.013 * (k % 2))] for k, t in enumerate(T)], 0.004)
        for t in (0.12, 0.50, 0.88):
            q = s * t * 3.4 * pi + 0.6
            x = c + s * (0.055 + 0.250 * t)
            barre(zone, (x, yc, zc), (x, yc + 0.115 * math.cos(q), zc + 0.115 * math.sin(q)), "noir", 0.009)
    sweep(zone, "bac", [(c, yc - 0.062, zc), (c, yc - 0.045, zc), (c, yc + 0.03, zc), (c, yc + 0.08, zc), (c, yc + 0.215, zc)], [0.018, 0.048, 0.056, 0.030, 0.026], 16)
    # turbine et transmission
    sweep(zone, m, [(c, -0.665, zc), (c, -0.655, zc), (c, -0.505, zc), (c, -0.495, zc)], [0.150, 0.160, 0.160, 0.150], 32)
    rbox(zone, m, (c - 0.135, -0.52, z + 0.135), (c + 0.135, -0.17, z + 0.345), 0.018)
    # goulotte orientable et déflecteur
    lathe(zone, m, [(0.080, 0.355), (0.080, 0.452), (0.094, 0.456), (0.094, 0.466)], (c, -0.585, z), 28)
    lathe(zone, "noir", [(0.099, 0.466), (0.099, 0.482), (0.078, 0.484)], (c, -0.585, z), 28)
    C_ = [(-0.585, 0.480), (-0.585, 0.60), (-0.587, 0.70), (-0.600, 0.775), (-0.628, 0.835), (-0.668, 0.880), (-0.715, 0.912), (-0.770, 0.935)]
    G = []
    for i, (p, q) in enumerate(C_):
        u = np.subtract(C_[min(i + 1, len(C_) - 1)], C_[max(i - 1, 0)])
        u = u / np.hypot(*u)
        G.append([(c + 0.066 * math.copysign(abs(math.cos(k)) ** 0.55, math.cos(k)), p + u[1] * h, z + q - u[0] * h) for k in np.linspace(-0.55, pi + 0.55, 21) for h in [0.060 * math.copysign(abs(math.sin(k)) ** 0.55, math.sin(k))]])
    tole(zone, m, G[:4], 0.0035)
    tole(zone, "noir", G[3:], 0.0045)
    tuyau(zone, "noir", [(c + 0.095, -0.60, z + 0.475), (c + 0.125, -0.50, z + 0.60), (c + 0.155, -0.16, z + 0.86)], 0.006)
    # moteur : bloc, capot, réservoir, échappement, lanceur
    rbox(zone, "noirmat", (c - 0.165, -0.49, z + 0.33), (c + 0.165, -0.15, z + 0.47), 0.014)
    rbox(zone, "noirmat", (c - 0.180, -0.505, z + 0.455), (c + 0.060, -0.135, z + 0.640), 0.045, 3)
    rbox(zone, "laque", (c + 0.030, -0.485, z + 0.520), (c + 0.190, -0.150, z + 0.665), 0.040, 3)
    lathe(zone, "noir", [(0.034, 0), (0.036, 0.006), (0.036, 0.022), (0.030, 0.028), (0.0001, 0.028)], (c + 0.110, -0.32, z + 0.660), 20)
    rbox(zone, "inox", (c - 0.205, -0.43, z + 0.480), (c - 0.172, -0.23, z + 0.600), 0.012)
    for i in range(6):
        rbox(zone, "joint", (c - 0.2065, -0.405 + i * 0.027, z + 0.505), (c - 0.204, -0.393 + i * 0.027, z + 0.575), 0.0008, 1)
    for i in range(7):
        rbox(zone, "joint", (c - 0.150 + i * 0.028, -0.5065, z + 0.500), (c - 0.137 + i * 0.028, -0.503, z + 0.590), 0.0008, 1)
    # roues
    for x in (0.050, 0.515):
        roue_crampons(zone, x, x + 0.135, -0.335, z + 0.200, 0.200)
    cylindre(zone, "noir", (0.12, -0.335, z + 0.20), (0.58, -0.335, z + 0.20), 0.012, 10)
    # guidon, tableau et leviers
    for x, s in ((0.165, 1), (0.535, -1)):
        tuyau(zone, "noir", [(x + s * 0.02, -0.36, z + 0.30), (x, -0.20, z + 0.72), (x, -0.135, z + 0.90), (x, -0.012, z + 0.945)], 0.0135, 10, 0.06)
        sweep(zone, "caoutchouc", [(x, -0.105, z + 0.911), (x, -0.012, z + 0.945)], 0.0175, 12)
        tuyau(zone, m if s > 0 else "bac", [(x, -0.150, z + 0.925), (x, -0.125, z + 0.968), (x, -0.030, z + 0.988)], 0.0055, 8, 0.02)
    with penche((c, -0.175, z + 0.815), rx=0.40):
        rbox(zone, "noirmat", (-0.185, -0.012, -0.055), (0.185, 0.012, 0.055), 0.010)
        for x, h in ((-0.10, 0.075), (0.02, 0.060)):
            rbox(zone, "joint", (x - 0.006, -0.0135, -0.040), (x + 0.006, -0.0110, 0.040), 0.001, 1)
            barre(zone, (x, -0.010, -0.010), (x, -0.055, 0.020), "inox", 0.004)
            lathe(zone, "noir", [(0.0001, -0.014), (0.010, -0.010), (0.014, 0), (0.010, 0.010), (0.0001, 0.014)], (x, -0.060, 0.024), 12)
    for x in (c - 0.10, c + 0.02):
        tuyau(zone, "caoutchouc", [(x, -0.17, z + 0.78), (x + 0.02, -0.19, z + 0.62), (x + 0.03, -0.20, z + 0.46)], 0.0035, 6)
    solid(zone, 0, -1.06, 0.7, 0, 0, 1.0)


def pelle_neige(zone: str, m: str, x: float, y: float, z: float, l: float = 0.44, h: float = 0.37, H: float = 1.33) -> None:
    """pelle à neige pendue par sa poignée, creux vers -y : tôle nervurée, bord d'attaque en métal, manche en bois, poignée en D"""
    U, W_ = np.linspace(-1, 1, 41), np.linspace(0, 1, 15)
    f = lambda u, v: (x + u * l / 2 * (1 - 0.05 * v**3), y - 0.030 - 0.085 * (2 * v - 1) ** 2 * (0.75 if v > 0.5 else 1) - 0.035 * abs(u) ** 7 + 0.0035 * math.cos(u * 7 * pi) * math.sin(pi * v), z + h * v - 0.012 * abs(u) ** 6 * (v > 0.5))
    tole(zone, m, [[f(u, v) for u in U] for v in W_], 0.0035, 60)
    tole(zone, "inox", [[(p[0], p[1] - 0.001, p[2] - 0.004) for u in U[::4] for p in [f(u, v)]] for v in (0, 0.035, 0.07)], 0.006)
    sweep(zone, m, [(x, y - 0.028, z + h * 0.30), (x, y - 0.026, z + h * 0.45), (x, y - 0.026, z + h * 1.10), (x, y - 0.026, z + h * 1.12)], [0.012, 0.021, 0.021, 0.018], 14)
    sweep(zone, "chene", [(x, y - 0.026, z + h), (x, y - 0.026, z + H - 0.10)], 0.0155, 14)
    q = z + H - 0.115
    sweep(zone, "noir", [(x, y - 0.026, q), (x, y - 0.026, q + 0.045)], 0.020, 14)
    tuyau(zone, "noir", [(x, y - 0.026, q + 0.035), (x - 0.058, y - 0.026, q + 0.065), (x - 0.058, y - 0.026, q + 0.120), (x + 0.058, y - 0.026, q + 0.120), (x + 0.058, y - 0.026, q + 0.065), (x, y - 0.026, q + 0.035)], 0.0105, 10, 0.022)


@gen
def outils_muraux(zone, z, w):
    """tasseau et chevilles : deux pelles à neige l'une sur l'autre, un balai tête en haut"""
    rbox(zone, "chene", (0, -0.022, z + 1.50), (w, 0, z + 1.58), 0.003, 1)
    pelle_neige(zone, "bleu", 0.225, -0.012, z + 0.215)
    pelle_neige(zone, "joint", 0.235, -0.085, z + 0.250, 0.42, 0.33, 1.29)
    sweep(zone, "noir", [(0.225, -0.02, z + 1.522), (0.225, -0.165, z + 1.530), (0.225, -0.172, z + 1.545)], 0.006, 8)
    x = w - 0.085  # balai : manche en bas, soies en l'air
    for s in (-0.024, 0.024):
        cylindre(zone, "noir", (x + s, -0.02, z + 1.545), (x + s, -0.085, z + 1.548), 0.006, 8)
    sweep(zone, "chene", [(x, -0.055, z + 0.27), (x, -0.055, z + 0.275), (x, -0.055, z + 1.575)], [0.009, 0.012, 0.012], 12)
    rbox(zone, "chene", (x - 0.135, -0.078, z + 1.556), (x + 0.085, -0.032, z + 1.590), 0.008)
    rnd = random.Random(8)
    for i in range(15):
        for y in (-0.066, -0.055, -0.044):
            u = x - 0.126 + i * 0.0145
            d, e = (i - 7) * 0.0022 + rnd.uniform(-0.003, 0.003), (y + 0.055) * 0.9 + rnd.uniform(-0.003, 0.003)
            sweep(zone, "linocre", [(u, y, z + 1.588), (u + d * 0.4, y + e * 0.4, z + 1.63), (u + d, y + e, z + 1.667 + rnd.uniform(-0.003, 0.003))], [0.0045, 0.0062, 0.0066], 6)
    solid(zone, 0, -0.20, w, 0, 0, 1.7)


def _latte(zone: str, m: str, x: float, P: list, larg: float, ep: float) -> None:
    """latte de bois cintrée, d'axe x constant, suivant P = [(y, z)] ; larg selon x, ep selon la normale"""
    P, vs = np.array(P, float), []
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    for (p, q), (c, s) in zip(P, T):
        vs += [(x + a * larg / 2, p - s * b * ep / 2, q + c * b * ep / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    n = len(P)
    fs = [(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(n - 1) for j in range(4)] + [(3, 2, 1, 0), tuple(4 * n - 4 + j for j in range(4))]
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    e = MAT[m]["scale"]
    uv = [((j + k) * larg / e + x * 3.1, l[i + d] / e + x * 1.7) for i in range(n - 1) for j in range(4) for k, d in ((0, 0), (1, 0), (1, 1), (0, 1))] + [(0, 0), (larg / e, 0), (larg / e, ep / e), (0, ep / e)] * 2
    vs, g = np.array(vs), plein(vs, fs)
    if g[0] != fs[0]:
        uv = [t for i in range(0, len(uv), 4) for t in uv[i : i + 4][::-1]]
    add(zone, m, vs, g, uv, ang=30)


@gen
def luge_bois(zone, L=0.98):
    """luge de Davos à plat, patins cintrés vers +y, assise à lattes : 0,34 x 0,98 m, 0,23 m de haut"""
    H, m = 0.215, "chene"
    c = [(0.80 + 0.165 * math.sin(q), 0.014 + 0.165 * (1 - math.cos(q))) for q in np.linspace(0, 1.42, 9)]
    for x in (-0.152, 0.152):
        _latte(zone, m, x, [(0.0, 0.014), (0.30, 0.014), (0.60, 0.014), *c, (0.985, H + 0.012)], 0.024, 0.026)
        _latte(zone, "inox", x, [(0.0, -0.001), (0.40, -0.001), *[(p + 0.0145 * math.sin(q), h - 0.0145 * math.cos(q)) for (p, h), q in zip(c, np.linspace(0, 1.42, 9))]], 0.022, 0.003)
        _latte(zone, m, x, [(-0.02, H), (0.30, H), (0.70, H), (0.985, H + 0.004)], 0.024, 0.022)
    for y in (0.11, 0.42, 0.72):
        for x in (-0.152, 0.152):
            rbox(zone, m, (x - 0.011, y - 0.014, 0.024), (x + 0.011, y + 0.014, H - 0.010), 0.004, 1)
            sweep(zone, "inox", [(x * 0.92, y, 0.150), (x * 0.62, y, H - 0.032)], 0.004, 6)
        rbox(zone, m, (-0.150, y - 0.013, H - 0.036), (0.150, y + 0.013, H - 0.010), 0.004, 1)
    for i in range(6):
        x = -0.125 + i * 0.050
        _latte(zone, m, x, [(-0.012, H + 0.017), (0.30, H + 0.017), (0.60, H + 0.017), (0.86, H + 0.017)], 0.036, 0.012)
        for y in (0.11, 0.42, 0.72):
            cylindre(zone, "laiton", (x, y, H + 0.022), (x, y, H + 0.0242), 0.0035, 8)
    barre(zone, (-0.165, 0.985, H + 0.004), (0.165, 0.985, H + 0.004), m, 0.012, 12)
    sweep(zone, "linblanc", [(-0.13, 0.985, H + 0.018), (-0.11, 0.93, H + 0.032), (-0.03, 0.80, H + 0.030), (0.05, 0.74, H + 0.030), (0.11, 0.84, H + 0.030), (0.13, 0.985, H + 0.018)], 0.0045, 8)


@gen
def luge_plastique(zone, m, a=0.205, b=0.42, h=0.095):
    """luge moulée à plat, bords relevés, 0,41 x 0,84 m"""
    T = np.sin(np.linspace(-pi / 2, pi / 2, 29))
    G = []
    for v in T:
        L = []
        for u in T:
            k = max(abs(u), abs(v))
            x, y = u * (0.55 + 0.45 * math.sqrt(1 - v * v / 2)), v * (0.55 + 0.45 * math.sqrt(1 - u * u / 2))
            s = np.clip((k - 0.62) / 0.36, 0, 1)
            q = h * s * s * (3 - 2 * s) * (1.25 if v > 0 else 1) - 0.010 * np.clip((k - 0.97) / 0.03, 0, 1)
            q += 0.012 * math.exp(-((u / 0.10) ** 2)) * (1 - s) + 0.006 * math.exp(-(((abs(u) - 0.42) / 0.06) ** 2)) * (1 - s)
            L.append((x * a * (0.90 + 0.10 * s), y * b * (0.93 + 0.07 * s), 0.004 + q))
        G.append(L)
    tole(zone, m, G, 0.004, 60)
    for s in (-1, 1):
        tuyau(zone, "noir", [(s * 0.175, -0.10, h * 0.90), (s * 0.150, -0.07, h * 1.10), (s * 0.150, 0.03, h * 1.10), (s * 0.175, 0.06, h * 0.90)], 0.006, 8, 0.02)


@gen
def raquette(zone, m):
    """raquette à neige à plat, pointe vers +y, 0,21 x 0,60 m : cadre, tamis, fixation"""
    bord = [(0.100 * math.sin(q) * (1 + 0.18 * math.cos(q) - 0.22 * (math.cos(q) < -0.55) * (-math.cos(q) - 0.55)), 0.30 * math.cos(q), 0.022 * max(0, math.cos(q) - 0.55) / 0.45) for q in np.linspace(0, 2 * pi, 49)]
    sweep(zone, m, [*bord[:-1], bord[0]], 0.0075, 10)
    tole(zone, "joint", [[(x * k, 0.02 + (y - 0.02) * k, 0.004 + z_ * k) for x, y, z_ in bord] for k in (0.02, 0.35, 0.68, 0.97)], 0.004)
    rbox(zone, "noirmat", (-0.040, -0.150, 0.008), (0.040, 0.115, 0.020), 0.006)
    for y, r in ((0.075, 0.052), (0.020, 0.056), (-0.130, 0.045)):
        sweep(zone, m if y > 0.05 else "noirmat", [(r * math.cos(q) * 1.02, y + 0.012 * math.sin(q), 0.014 + 0.075 * math.sin(q)) for q in np.linspace(0, pi, 11)], 0.0075, 8)
    for x in (-0.050, 0.050):
        rbox(zone, "noirmat", (x - 0.006, -0.02, 0.010), (x + 0.006, 0.09, 0.042), 0.004, 1)
        for y in (-0.10, 0.05):
            rbox(zone, "inox", (x - 0.002, y, -0.022), (x + 0.002, y + 0.035, 0.006), 0.001, 1)


# ---------------------------------------------------------------- menuiseries et textiles complémentaires
@gen
def porte_entree(zone, id, w, h, z, ch=1, ang=86, depoli=False):
    """porte d'entrée : dormant centré sur y=0, vantail bois et oculus vitré, ouverture vers -y ; ch = 0 ou 1, charnière à x=0 ou x=w ; depoli : verre qui cache l'intérieur"""
    for p, q in ((0, 0.05), (w - 0.05, w)):
        box(zone, "chene", (p, -0.045, z), (q, 0.045, z + h))
    box(zone, "chene", (0.05, -0.045, z + h - 0.05), (w - 0.05, 0.045, z + h))
    part("vantail", "vantail", "porte")
    with dyn(id, zone, (w - 0.05 if ch else 0.05, -0.03, z), ang if ch else -ang, False):
        a, b, z0, z1, f = 0.053, w - 0.053, z + 0.016, z + h - 0.054, 0.095
        y = (-0.058, -0.002)
        rbox(zone, "chene", (a, y[0], z0), (a + f, y[1], z1), 0.005)
        rbox(zone, "chene", (b - f, y[0], z0), (b, y[1], z1), 0.005)
        rbox(zone, "chene", (a + f, y[0], z0), (b - f, y[1], z0 + 0.85), 0.005)
        rbox(zone, "chene", (a + f, y[0], z1 - f), (b - f, y[1], z1), 0.005)
        for i in range(1, 5):
            u = a + f + (b - a - 2 * f) * i / 5
            box(zone, "joint", (u - 0.002, y[0] - 0.0008, z0 + 0.03), (u + 0.002, y[1] + 0.0008, z0 + 0.83), skip="TBEW", lm=0.3)
        hx, s = (a + 0.047, 1) if ch else (b - 0.047, -1)
        for e, d in ((y[0], -0.05), (y[1], 0.05)):
            sweep(zone, "noir", [(hx, e, z + 1.03), (hx, e + d, z + 1.03), (hx + s * 0.12, e + d, z + 1.03)], 0.009, 8)
        ym = (y[0] + y[1]) / 2
        specials.append(dict(kind="glass", zone=zone, dyn=id, frost=depoli, P=[(a + f, ym, z0 + 0.85), (b - f, ym, z0 + 0.85), (b - f, ym, z1 - f), (a + f, ym, z1 - f)]))
    part(None)
    solids.append(dict(door=id, r=[0, -0.08, w, 0.08, z, z + h]))


@gen
def porte_coulissante(zone, id, w, h, z, glisse, ouverte=True):
    """vantail suspendu à cadre bois et verre dépoli, de x=0 à w devant le plan y=0 ; glisse : déplacement (dx, dy) à l'ouverture"""
    x0, x1 = min(0, glisse[0]), max(w, w + glisse[0])
    box(zone, "noir", (x0, -0.075, z + h + 0.01), (x1, 0, z + h + 0.07), lm=0.4)
    part("vantail", "vantail coulissant", "porte")
    with dyn(id, zone, (0, -0.04, z), 0, ouverte, None, glisse):
        y, f = (-0.058, -0.022), 0.085
        for p, q in (((0, z + 0.012), (f, z + h)), ((w - f, z + 0.012), (w, z + h)), ((f, z + 0.012), (w - f, z + 0.16)), ((f, z + h - f), (w - f, z + h)), ((f, z + 1.02), (w - f, z + 1.07))):
            rbox(zone, "chene", (p[0], y[0], p[1]), (q[0], y[1], q[1]), 0.004)
        for c, d in ((z + 0.16, z + 1.02), (z + 1.07, z + h - f)):
            specials.append(dict(kind="glass", zone=zone, dyn=id, frost=True, P=[(f, -0.04, c), (w - f, -0.04, c), (w - f, -0.04, d), (f, -0.04, d)]))
        for e in (y[0] - 0.006, y[1]):
            box(zone, "noir", (0.03, e, z + 0.92), (0.055, e + 0.006, z + 1.14), lm=0.3)
    part(None)
    solids.append(dict(door=id, r=[0, -0.07, w, 0.02, z, z + h]))


@gen
def rideaux(zone, tringle, panneaux, z0, z1, y, m="voile"):
    """tringle (x0, x1) et panneaux plissés [(x0, x1)], le long de x au plan y"""
    sweep(zone, "noir", [(tringle[0], y, z1), (tringle[1], y, z1)], 0.011, 10)
    for x in tringle:
        lathe(zone, "noir", [(0.0001, -0.018), (0.013, -0.013), (0.018, 0.0), (0.013, 0.013), (0.0001, 0.018)], (x, y, z1), 14)
    nz = 26
    for x0, x1 in panneaux:
        # lin lourd : plis inégaux, serrés en tête, qui se fondent deux à deux vers le bas, un peu de jeu au sol
        rnd = random.Random(round(x0 * 1000))
        L = x1 - x0
        np_ = max(1, round(L / 0.082))
        nx = max(10, np_ * 12)
        k1 = np.cumsum([0] + [rnd.uniform(0.75, 1.3) for _ in range(np_)])
        k2 = np.cumsum([0] + [rnd.uniform(0.55, 1.6) for _ in range(np_)])
        k1, k2 = k1 / k1[-1], k2 / k2[-1]
        A1, A2 = [rnd.uniform(0.75, 1.1) for _ in range(np_ + 1)], [rnd.uniform(0.35, 1.35) for _ in range(np_ + 1)]
        w1, w2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
        vs, fs = [], []
        for j in range(nz + 1):
            v = j / nz  # 0 en bas
            m_ = min(1.0, (1 - v) * 1.5) ** 1.3
            for i in range(nx + 1):
                u = i / nx
                ph1, ph2 = np.interp(u, k1, np.arange(np_ + 1)), np.interp(u, k2, np.arange(np_ + 1))
                s1, s2 = math.sin(2 * pi * ph1), math.sin(2 * pi * ph2)
                p = (1 - m_) * s1 * np.interp(ph1, np.arange(np_ + 1), A1) * 0.026 + m_ * (0.8 * s2 + 0.2 * s1) * np.interp(ph2, np.arange(np_ + 1), A2) * 0.036
                dx = 0.010 * m_ * math.sin(2.3 * v + w1 + 2 * u) + 0.006 * math.cos(2 * pi * ph1) * (1 - 0.5 * m_)
                dy = 0.007 * m_ * math.sin(3.1 * v + w2) + 0.0025 * math.sin(11 * v + 5 * u + w1) * m_
                vs.append((x0 + L * u + dx, y + p + dy, z0 + 0.008 + (z1 - z0 - 0.018) * v))
        N_ = nx + 1
        for j in range(nz):
            for i in range(nx):
                fs.append((j * N_ + i, j * N_ + i + 1, j * N_ + N_ + i + 1, j * N_ + N_ + i))
        add(zone, m, vs, fs)


@gen
def store(zone, w, z1, h=0.42, m="lin"):
    """store bateau occultant, à demi relevé, au-dessus d'une fenêtre : une seule toile à plis en cascade ; dos à y=0"""
    box(zone, "chene", (0, -0.05, z1 - 0.03), (w, 0, z1), skip="N", lm=0.4)
    n = max(2, round(h / 0.10))
    pas, nx = h / n, 10
    P = [(-0.012, z1 - 0.03)]
    for i in range(n):
        e, zp = 0.032 + 0.005 * i, z1 - 0.03 - i * pas
        P += [(-0.012 - (e - 0.012) * u, zp - pas * v) for u, v in ((0.42, 0.18), (0.78, 0.42), (0.98, 0.66), (0.96, 0.84), (0.66, 0.96), (0.10, 1.0))]
    P += [(-0.004, P[-1][1]), (-0.004, z1 - 0.03)]
    k = len(P)
    vs = [(0.01 + (w - 0.02) * i / nx, y, z - 0.010 * (1 - (2 * i / nx - 1) ** 2) * (z1 - 0.03 - z) / h) for i in range(nx + 1) for y, z in P]
    fs = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(nx) for j in range(k)]
    fs += [tuple(range(k))[::-1], tuple(nx * k + j for j in range(k))]
    add(zone, m, vs, plein(vs, fs))


@gen
def applique(zone, z, p=7):
    """applique murale à abat-jour, axe x=0, dos à y=0"""
    cylindre(zone, "laiton", (0, 0, z), (0, -0.018, z), 0.045, 18)
    sweep(zone, "laiton", [(0, -0.018, z), (0, -0.09, z), (0, -0.09, z + 0.05)], 0.008, 6)
    lathe(zone, "lampe", [(0.075, 0.04), (0.052, 0.19)], (0, -0.09, z), 24)
    light("point", (0, -0.13, z + 0.12), 0.05, p)


@gen
def lampe_poser(zone, x, y, z, p=6):
    lathe(zone, "ceram", [(0.050, 0), (0.068, 0.045), (0.055, 0.11), (0.018, 0.15), (0.012, 0.19)], (x, y, z), 20)
    lathe(zone, "lampe", [(0.105, 0.17), (0.078, 0.33)], (x, y, z), 24)
    light("point", (x, y, z + 0.25), 0.06, p)


@gen
def pont_de_lit(zone, z, w0, lit, w1, H, prof=0.60, h=2.40, m="chene"):
    """deux penderies encadrant le lit, placards hauts, tablette et liseuses au-dessus de la tête"""
    part("penderie-1", "penderie, côté 1", "mobilier")
    placard(zone, z, w0, prof, h, 1, m, jusqu_a=H)
    part("penderie-2", "penderie, côté 2", "mobilier")
    with place(0, w0 + lit, 0):
        placard(zone, z, w1, prof, h, 1, m, jusqu_a=H)
    part("placards-hauts", "placards hauts", "mobilier")
    zb, a, b = 2.02, w0, w0 + lit
    rect(zone, m, (a, 0, z + zb), (1, 0, 0), (0, -1, 0), lit, 0.349)
    fond(zone, a, b, z + zb, z + h, -0.3295)
    for i in range(3):
        facade(zone, m, a + lit * i / 3, a + lit * (i + 1) / 3, z + zb, z + h, -0.35)
    rect(zone, "mur", (a, -0.33, z + h), (1, 0, 0), (0, 0, 1), lit, H - h)
    part("tete", "panneau de tête, tablette et liseuses", "mobilier")
    rect(zone, "chenefonce", (a, -0.004, z), (1, 0, 0), (0, 0, 1), lit, zb)
    box(zone, m, (a, -0.16, z + 1.06), (b, 0, z + 1.085), skip="NEW")
    for x in (a + 0.24, b - 0.24):
        liseuse(zone, x, -0.03, z + 1.42)
        light("point", (x, -0.20, z + 1.38), 0.03, 4)
    box(zone, "lampe", (a + 0.10, -0.31, z + zb - 0.006), (b - 0.10, -0.29, z + zb - 0.001), skip="T", lm=0.2)
    light("area", ((a + b) / 2, -0.30, z + zb - 0.03), (lit - 0.2, 0.03), 6)
    part(None)


@gen
def refrigerateur(zone, z, w=0.60, p=0.62, h=1.86, m="inox"):
    """réfrigérateur-congélateur en pose libre"""
    rbox(zone, "joint", (0.005, -p + 0.05, z + 0.01), (w - 0.005, -0.02, z + h), 0.006)
    for a, b in ((0.05, 0.62), (0.635, h)):
        rbox(zone, m, (0.003, -p, z + a), (w - 0.003, -p + 0.05, z + b), 0.008)
    poignee_v(zone, w - 0.05, -p, z + 0.35, z + 0.57)
    poignee_v(zone, w - 0.05, -p, z + 0.70, z + 1.10)
    solid(zone, 0, -p, w, 0, 0, h)


def trappe(zone: str, x0: float, x1: float, z0: float, z1: float) -> None:
    """trappe de visite blanche affleurante, dos à y=0"""
    rbox(zone, "blanc", (x0, -0.012, z0), (x1, 0, z1), 0.003)
    cylindre(zone, "joint", (x1 - 0.04, -0.012, (z0 + z1) / 2), (x1 - 0.04, -0.015, (z0 + z1) / 2), 0.008, 8)


def poignee_fenetre(zone: str, x: float, z: float) -> None:
    """poignée d'ouvrant, axe x, dos à y=0"""
    rbox(zone, "noir", (x - 0.012, -0.008, z - 0.03), (x + 0.012, 0, z + 0.03), 0.003)
    sweep(zone, "noir", [(x, -0.008, z), (x, -0.045, z), (x, -0.045, z - 0.11)], 0.007, 6)


@gen
def aspirateur(zone, x, y, z, flexible=True):
    lathe(zone, "noir", [(0.13, 0.03), (0.15, 0.06), (0.15, 0.24), (0.11, 0.30), (0.0001, 0.31)], (x, y, z), 18)
    if not flexible:
        return
    sweep(zone, "joint", [(x, y, z + 0.30), (x - 0.03, y + 0.05, z + 0.62), (x + 0.10, y + 0.10, z + 0.95), (x + 0.14, y + 0.10, z + 0.30), (x + 0.14, y + 0.06, z + 0.04)], 0.018, 7)


# ---------------------------------------------------------------- petits appareils
def detecteur(zone: str, x: float, y: float, z: float) -> None:
    """détecteur de fumée au plafond (z = plafond)"""
    lathe(zone + "T", "blanc", [(0.055, 0), (0.055, -0.02), (0.035, -0.034), (0.0001, -0.034)], (x, y, z), 18)
    lathe(zone + "T", "ledvert", [(0.004, -0.0345), (0.0001, -0.036)], (x + 0.022, y, z), 6)


def detecteur_fuite(zone: str, x: float, y: float, z: float) -> None:
    """capteur d'eau posé au sol, relié à la coupure générale"""
    lathe(zone, "blanc", [(0.042, 0), (0.042, 0.012), (0.032, 0.020), (0.0001, 0.020)], (x, y, z), 16)
    lathe(zone, "ledvert", [(0.004, 0.0205), (0.0001, 0.0215)], (x, y, z), 6)


def balise(zone: str, z: float) -> None:
    """balisage de nuit encastré, 25 cm au-dessus du sol, axe x=0"""
    box(zone, "noir", (-0.055, -0.004, z + 0.225), (0.055, 0, z + 0.275), skip="N", lm=0.4)
    box(zone, "signal", (-0.045, -0.0055, z + 0.238), (0.045, -0.004, z + 0.262), skip="N", lm=0.2)


@gen
def extincteur(zone, z, h=0.52):
    """extincteur 6 kg sur support mural, axe x=0"""
    lathe(zone, "rouge", [(0.060, 0), (0.078, 0.012), (0.078, h * 0.70), (0.062, h * 0.81), (0.024, h * 0.87), (0.020, h * 0.93), (0.0001, h * 0.93)], (0, -0.10, z), 22)
    rbox(zone, "noir", (-0.018, -0.155, z + h * 0.91), (0.018, -0.045, z + h * 0.97), 0.006)
    rbox(zone, "noir", (-0.012, -0.17, z + h * 0.99), (0.012, -0.06, z + h * 1.02), 0.004)
    sweep(zone, "noir", [(0.01, -0.12, z + h * 0.92), (0.085, -0.125, z + h * 0.86), (0.090, -0.12, z + h * 0.30)], 0.010, 7)
    box(zone, "noir", (-0.03, -0.025, z + h * 0.45), (0.03, 0, z + h * 0.52), skip="N", lm=0.4)


@gen
def bac_tri(zone, x, y, z, m, l=0.215, p=0.27, h=0.56):
    """bac de tri étroit à couvercle de couleur"""
    rbox(zone, "laque", (x, y, z), (x + l, y + p, z + h - 0.05), 0.018)
    rbox(zone, m, (x - 0.004, y - 0.004, z + h - 0.055), (x + l + 0.004, y + p + 0.004, z + h), 0.012)


def thermostat(zone: str, z: float) -> None:
    """thermostat d'ambiance mural, axe x=0"""
    rbox(zone, "blanc", (-0.04, -0.022, z + 1.40), (0.04, 0, z + 1.50), 0.008)
    box(zone, "verrenoir", (-0.026, -0.0235, z + 1.435), (0.026, -0.022, z + 1.475), skip="N", lm=0.2)


def _dalle(zone: str, m: str, a: tuple, b: tuple) -> None:
    """petite plaque sans fond, éclairée par sommet : a = angle bas gauche avant, b = angle haut droit arrière"""
    (x0, y0, z0), (x1, y1, z1) = a, b
    vs = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]
    add(zone, m, vs, [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7), (3, 2, 6, 7), (4, 5, 1, 0)], ang=30)


def interrupteur(zone: str, x: float, z: float, n: int = 1, dy: float = 0.0) -> None:
    """commande d'éclairage à n touches, axe x, hauteur d'axe z ; dy = épaisseur du revêtement devant le plan y=0"""
    l = 0.040 + 0.0355 * (n - 1)
    rbox(zone, "blanc", (x - l, -0.009 - dy, z - 0.040), (x + l, -dy, z + 0.040), 0.003, 1)
    for i in range(n):
        c = x + (i - (n - 1) / 2) * 0.071
        _dalle(zone, "laque", (c - 0.0225, -0.0125 - dy, z - 0.0225), (c + 0.0225, -0.009 - dy, z + 0.0225))


def prise(zone: str, x: float, z: float, n: int = 1, dy: float = 0.0, usb: bool = False) -> None:
    """n prises de courant sous une même plaque ; usb = deux ports de charge ajoutés sous la dernière"""
    l = 0.040 + 0.0355 * (n - 1)
    rbox(zone, "blanc", (x - l, -0.009 - dy, z - 0.040), (x + l, -dy, z + 0.040), 0.003, 1)
    for i in range(n):
        c, y = x + (i - (n - 1) / 2) * 0.071, -0.009 - dy
        cylindre(zone, "laque", (c, y, z), (c, y - 0.0012, z), 0.0205, 16)
        for s in (-1, 1):
            cylindre(zone, "joint", (c + s * 0.0095, y - 0.0012, z), (c + s * 0.0095, y - 0.0018, z), 0.0028, 6)
        cylindre(zone, "inox", (c, y - 0.0012, z + 0.011), (c, y - 0.007, z + 0.011), 0.0024, 6)
    if usb:
        for s in (-1, 1):
            _dalle(zone, "joint", (c + s * 0.011 - 0.0065, y - 0.0005, z - 0.034), (c + s * 0.011 + 0.0065, y, z - 0.029))


def point_wifi(zone: str, p: tuple, mural: bool = False) -> None:
    """point d'accès sans fil, disque de 20 cm : sous plafond, ou au mur dos à y=0"""
    d = V((0, -1, 0)) if mural else V((0, 0, -1))
    z_, q = zone if mural else zone + "T", V(p)
    for m, r, a, b in (("blanc", 0.100, 0.0, 0.020), ("blanc", 0.086, 0.020, 0.027), ("laque", 0.030, 0.027, 0.0282), ("ledvert", 0.0045, 0.0282, 0.0288)):
        cylindre(z_, m, tuple(q + d * a), tuple(q + d * b), r, 28 if r > 0.05 else 16 if r > 0.01 else 6)


def grille_air(zone: str, x: float, z: float, l: float = 0.36, h: float = 0.12, m: str = "blanc") -> None:
    """bouche murale à lames, soufflage ou extraction : axe x, dos à y=0 ; z = hauteur d'axe"""
    box(zone, m, (x - l / 2, -0.010, z - h / 2), (x + l / 2, 0, z + h / 2), skip="N", lm=0.5)
    n = max(3, round((h - 0.024) / 0.022))
    pas = (h - 0.024) / n
    for i in range(n):
        c = z - h / 2 + 0.012 + i * pas
        box(zone, "joint", (x - l / 2 + 0.014, -0.0108, c + pas * 0.22), (x + l / 2 - 0.014, -0.010, c + pas * 0.78), skip="NTBEW", lm=0.2)


def bouche_vmc(zone: str, x: float, y: float, z: float) -> None:
    """bouche d'extraction ou de soufflage au plafond (z = plafond)"""
    lathe(zone + "T", "blanc", [(0.075, 0), (0.07, -0.012), (0.045, -0.014), (0.045, -0.004)], (x, y, z), 20)
    lathe(zone + "T", "blanc", [(0.034, -0.004), (0.034, -0.018), (0.0001, -0.02)], (x, y, z), 16)
