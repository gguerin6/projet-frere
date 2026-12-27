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
def lineaire(zone, z, H, modules, front="laque", hauts=(), hotte=None, fenetre=None, plan=None, cred="zellige", joues=(False, False), sens=1, retour=0.0):
    """Linéaire de cuisine, dos à y=0. modules : [(type, largeur)] de gauche à droite, vu de face.

    Types : froid, four_mo, mo, rangement (colonnes) ; tiroirs, porte, evier, lv, four_plaque, plaque, angle (bas).
    hauts : [(x0, x1, 'meuble' | 'mo' | 'etagere')] ; fenetre : (x0, x1, hauteur d'allège) ; plan : (x0, x1) du plan de travail ; retour : crédence prolongée dans l'angle.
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
                facade(zone, "inox", a, b, z + 0.105, z + 0.775, -P)
                facade(zone, "verrenoir", a, b, z + 0.775, z + 0.862, -P)
                barre(zone, (a + 0.05, -P - 0.036, z + 0.735), (b - 0.05, -P - 0.036, z + 0.735), "inox", 0.009, 8)
                for q in (a + 0.08, b - 0.08):
                    barre(zone, (q, -P, z + 0.735), (q, -P - 0.036, z + 0.735), "inox", 0.006)
                box(zone, "ledvert", (b - 0.16, -P - 0.002, z + 0.812), (b - 0.10, -P, z + 0.832), skip="N", lm=0.2)
                for i in range(4):
                    cylindre(zone, "inox", (a + 0.09 + i * 0.045, -P, z + 0.822), (a + 0.09 + i * 0.045, -P - 0.004, z + 0.822), 0.008, 8)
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
                rect(zone, cred, (a, -0.008, zt), (1, 0, 0), (0, 0, 1), b - a, h)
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
        jete(zone, chemin, deb, lambda c: f(*c), rz, (0.36, L + 0.30), (0, 0, pi / 2), 0.775, 40)
    part(None)
    solid(zone, a[0], a[1], b[0], b[1], 0, 0.8)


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
        gonfle(zone, m, "assise", ((a + b) / 2, -prof / 2 - 0.005, z + h - 0.028), (b - a - 0.006, prof - 0.02, 0.10), mou=0.35, ganse=m)
        if dossier:
            gonfle(zone, m, "dossier", ((a + b) / 2, -0.066, z + h + 0.215), (b - a - 0.012, 0.37, 0.125), rx=pi / 2 - 0.10, mou=0.45, ganse=m)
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
def vasque(zone, z, w, n=1, prof=0.48, m="chene", miroir=(1.20, 2.05), metal="laiton", puissance=9, joues=(True, True)):
    """meuble vasque suspendu, miroir éclairé (bas, haut) ; n vasques"""
    part("meuble-vasque", "meuble vasque", "sanitaire")
    box(zone, m, (0, -prof + 0.02, z + 0.36), (w, 0, z + 0.82), skip="NS" + ("" if joues[0] else "W") + ("" if joues[1] else "E"))
    fond(zone, 0, w, z + 0.36, z + 0.82, -prof + 0.0205)
    k = max(1, round(w / 0.55))
    for i in range(k):
        for c, d in ((0.36, 0.59), (0.59, 0.82)):
            facade(zone, m, w * i / k, w * (i + 1) / k, z + c, z + d, -prof)
            poignee_h(zone, w * i / k, w * (i + 1) / k, -prof, z + d - 0.03, metal)
    box(zone, "plan", (0, -prof - 0.01, z + 0.82), (w, 0, z + 0.85), skip="N")
    rect(zone, "zellige", (0, -0.008, z + 0.85), (1, 0, 0), (0, 0, 1), w, 0.30)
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
    box(zone, "granit", (0, -d, z), (w, 0, z + 0.014), skip="B", lm=1)
    cx = w / 2 if cx is None else cx
    box(zone, "noir", (cx - 0.32, -0.11, z + 0.014), (cx + 0.32, -0.05, z + 0.017), skip="B", lm=0.4)
    poteaux = set()
    for x0, y0, x1, y1 in vitres:
        lx = abs(x1 - x0) > abs(y1 - y0)
        specials.append(dict(kind="glass", zone=zone, P=[(x0, y0, z + 0.03), (x1, y1, z + 0.03), (x1, y1, z + hv), (x0, y0, z + hv)]))
        e = 0.012
        a, b = (min(x0, x1), min(y0, y1)), (max(x0, x1), max(y0, y1))
        for q in ((z + 0.014, z + 0.034), (z + hv, z + hv + 0.02)):
            box(zone, metal, (a[0] - (0 if lx else e), a[1] - (e if lx else 0), q[0]), (b[0] + (0 if lx else e), b[1] + (e if lx else 0), q[1]))
        for px, py in {(x0, y0), (x1, y1)} - poteaux:
            box(zone, metal, (px - e, py - e, z + 0.034), (px + e, py + e, z + hv), skip="TB")
        poteaux |= {(x0, y0), (x1, y1)}
        solids.append([a[0] - 0.03, a[1] - 0.03, b[0] + 0.03, b[1] + 0.03, z, z + 2])
    sweep(zone, metal, [(cx, -0.004, z + 1.05), (cx, -0.06, z + 1.05), (cx, -0.06, z + hh - 0.05), *arc((cx, -0.06, z + hh - 0.05), (cx, -0.12, z + hh), (cx, -0.06, z + hh), 5), (cx, -0.38, z + hh)], 0.011, 8)
    lathe(zone, metal, [(0.12, -0.03), (0.12, -0.018), (0.02, -0.01), (0.012, 0.0)], (cx, -0.38, z + hh), 28)
    box(zone, metal, (cx - 0.14, -0.05, z + 1.02), (cx + 0.14, 0, z + 1.06), skip="N")
    sweep(zone, metal, [(cx + 0.10, -0.05, z + 1.04), (cx + 0.16, -0.10, z + 0.70), (cx + 0.17, -0.08, z + 1.35), (cx + 0.12, -0.06, z + 1.62)], 0.007, 6)
    if niche is not None:
        box(zone, "chene", (niche, -0.10, z + 1.12), (niche + 0.32, 0, z + 1.14), skip="N")
        for i, m in enumerate(("laquev", "blanc", "laiton")):
            lathe(zone, m, [(0.026, 0), (0.028, 0.13), (0.01, 0.145), (0.01, 0.17), (0.0001, 0.17)], (niche + 0.07 + i * 0.08, -0.05, z + 1.14), 12)
    part(None)


@gen
def wc_mural(zone, z, larg=0.64, fond_="zellige"):
    """WC suspendu, axe x=0 ; bâti-support et tablette"""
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
    sweep(zone, "inox" if not seche else "noir", [(cx + R_ * math.cos(a), y - 0.008, cz + R_ * math.sin(a)) for a in np.linspace(0, 2 * pi, 25)], 0.02, 6)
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
    s = 1 if tete == "O" else -1
    xt = x0 if tete == "O" else x1
    c0, c1 = xt + s * 0.55, xt + s * (L - 0.03)
    q = -s * pi / 2  # pied de la couette vers le pied du lit
    gonfle(zone, couette, "couette", ((c0 + c1) / 2, (y0 + y1) / 2, z + ep + 0.034), (l + 0.02, abs(c1 - c0), 0.10), q)
    gonfle(zone, "linblanc", "repli", (xt + s * 0.60, (y0 + y1) / 2, z + ep + 0.066), (l + 0.015, 0.27, 0.075), q)
    gonfle(zone, "linblanc", "oreiller", (xt + s * 0.29, (y0 + y1) / 2, z + ep + 0.075), (min(0.62, l - 0.08), 0.44, 0.17), q + 0.03 * s, rx=0.16, mou=0.9)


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
        box(zone, m, (b0, -l + 0.004, z + zz), (b1, -l + 0.026, z + zz + 0.07))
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
def etageres(zone, z, w, prof, hauteurs, m="chene", montants=True, ep=0.022):
    e = 0.02 if montants else 0
    for h in hauteurs:
        box(zone, m, (e, -prof + 0.004, z + h), (w - e, 0, z + h + ep), skip="NEW" if montants else "N")
    if montants:
        for x in (0, w - 0.02):
            box(zone, m, (x, -prof, z), (x + 0.02, 0, z + max(hauteurs) + ep), skip="NB")
    solid(zone, 0, -prof, w, 0, 0, max(hauteurs))


def linge_plie(zone: str, x: float, y: float, z: float, graine: int = 1, n: int = 3, w: float = 0.30) -> None:
    rnd = random.Random(graine)
    for i in range(n):
        soft(zone, rnd.choice(["linblanc", "linvert", "teddy", "linocre", "lin"]), (x, y, z + 0.045 + i * 0.085), (w, 0.26, 0.085), 0.03, 0.004, 6)


def _anneaux(S: list, n: int) -> list:
    """sections intermédiaires d'un profil (Catmull-Rom), pour une silhouette sans cassure"""
    A = np.array([S[0], *S, S[-1]], float)
    out = []
    for i in range(1, len(S)):
        p, q, r, s = A[i - 1 : i + 3]
        for t in np.arange(n) / n:
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t**3)))
    return [*out, tuple(map(float, S[-1]))]


def manteau(zone: str, x: float, y: float, z: float, m: str, rz: float = 0.0, h: float = 0.80, sc: float = 1.0) -> None:
    """vêtement suspendu : z = hauteur de la patère ; col, capuche, épaules tombantes, manches, fermeture ; le devant regarde -y"""
    pose = lambda P: xf([(a * sc, b * sc, -d * sc) for a, b, d in P], (x, y, z), rz)
    S = _anneaux([(-0.015, 0.046, 0.042), (0.03, 0.058, 0.052), (0.07, 0.132, 0.068), (0.11, 0.174, 0.080), (0.17, 0.186, 0.088), (0.30, 0.188, 0.092), (0.48, 0.196, 0.094), (h - 0.04, 0.212, 0.100), (h, 0.206, 0.094)], 2)
    seg = 28
    pli = lambda q, d: 1 + 0.055 * min(1.0, max(0.0, d) / 0.45) * math.sin(6 * q + d * 2.2)
    vs = [(a * pli(q, d) * math.cos(q), b * pli(q, d) * math.sin(q), d) for d, a, b in S for q in (2 * pi * k / seg for k in range(seg))]
    fs = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(len(S) - 1) for k in range(seg)]
    fs += [tuple(range(seg)), tuple((len(S) - 1) * seg + k for k in range(seg))[::-1]]
    vs = pose(vs)
    add(zone, m, vs, plein(vs, fs))
    c = pose([(0, 0.052, 0.085)])[0]
    soft(zone, m, tuple(c), (0.215 * sc, 0.075 * sc, 0.175 * sc), 0.035 * sc, 0.006, 6, rz, rx=-0.10)  # capuche rabattue
    sweep(zone, "noir", [tuple(p) for p in pose([(0.003, -b * pli(-pi / 2, d) - 0.0015, d) for d, a, b in S if 0.02 < d < h - 0.01])], 0.0035 * sc, 5)  # fermeture
    for s in (-1, 1):
        T = _anneaux([(s * 0.150, 0.004, 0.105), (s * 0.196, 0.000, 0.190), (s * 0.224, -0.008, 0.330), (s * 0.234, -0.024, 0.480), (s * 0.230, -0.046, 0.630)], 3)
        R_ = np.interp(np.linspace(0, 1, len(T)), [0, 0.2, 0.6, 0.95, 1], [0.050, 0.058, 0.052, 0.047, 0.041])
        sweep(zone, m, [tuple(p) for p in pose(T)], [r * sc for r in R_], 14)
        sweep(zone, "noir", [tuple(p) for p in pose([(s * 0.2300, -0.0445, 0.622), (s * 0.2293, -0.0490, 0.655)])], 0.037 * sc, 14)  # poignet


def valise(zone: str, x: float, y: float, z: float, m: str, l: float = 0.44, p: float = 0.27, h: float = 0.64) -> None:
    rbox(zone, m, (x - l / 2, y - p / 2, z + 0.03), (x + l / 2, y + p / 2, z + h), 0.03)
    for i in range(4):
        a = x - l / 2 + l * (i + 0.9) / 4.8
        box(zone, "joint", (a, y - p / 2 - 0.002, z + 0.08), (a + 0.006, y + p / 2 + 0.002, z + h - 0.05), lm=0.2)
    sweep(zone, "noir", [(x - 0.09, y, z + h), (x - 0.09, y, z + h + 0.05), (x + 0.09, y, z + h + 0.05), (x + 0.09, y, z + h)], 0.009, 6)


# ---------------------------------------------------------------- local évolutif : usage skis
def _ski(zone: str, x: float, y: float, z: float, m: str, L: float = 1.70, sens: int = 1) -> None:
    """un ski vertical ; sens = côté vers lequel la spatule se relève (+1 vers -y)"""
    pts = [(0.0, 0.040, 0), (0.06, 0.046, 0), (0.45 * L, 0.036, 0), (0.80 * L, 0.049, 0), (0.88 * L, 0.047, -0.006), (0.94 * L, 0.040, -0.024), (0.98 * L, 0.024, -0.050), (L, 0.006, -0.070)]
    vs, fs = [], []
    for h, w, d in pts:
        d *= sens
        vs += [(x - w, y + d, z + h), (x + w, y + d, z + h), (x + w, y + d + 0.012, z + h), (x - w, y + d + 0.012, z + h)]
    n = len(pts)
    for j in range(n - 1):
        for e in range(4):
            fs.append((j * 4 + e, j * 4 + (e + 1) % 4, j * 4 + 4 + (e + 1) % 4, j * 4 + 4 + e))
    fs += [(3, 2, 1, 0), (n * 4 - 4, n * 4 - 3, n * 4 - 2, n * 4 - 1)]
    add(zone, m, vs, plein(vs, fs))


def _bloc(zone: str, m: str, a: tuple, b: tuple, biseau: float) -> None:
    """petit bloc posé sur le plan y=a[1], face avant y=b[1] rétrécie du biseau"""
    (x0, y0, z0), (x1, y1, z1), c = a, b, biseau
    vs = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0 + c, y1, z0 + c), (x1 - c, y1, z0 + c), (x1 - c, y1, z1 - c), (x0 + c, y1, z1 - c)]
    add(zone, m, vs, plein(vs, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), ang=30)


def paire_skis(zone: str, x: float, y: float, z: float, m: str, L: float = 1.70, batons: bool = True) -> None:
    """paire tenue verticalement, spatules en haut ; y = plan du râtelier"""
    _ski(zone, x, y - 0.045, z, m, L)
    _ski(zone, x + 0.003, y - 0.031, z, m, L, -1)
    f = y - 0.045  # nu du ski visible : décor, puis fixation (talonnière en bas, butée en haut)
    a = 0.66 * L
    add(zone, "blanc" if m != "blanc" else "bleu", [(x - 0.036, f - 0.0008, z + a), (x + 0.036, f - 0.0008, z + a + 0.03), (x + 0.036, f - 0.0008, z + a + 0.17), (x - 0.036, f - 0.0008, z + a + 0.14)], [(0, 1, 2, 3)])
    _bloc(zone, "noir", (x - 0.024, f, z + 0.37 * L), (x + 0.024, f - 0.010, z + 0.37 * L + 0.33), 0.004)
    _bloc(zone, "noir", (x - 0.027, f - 0.010, z + 0.37 * L), (x + 0.027, f - 0.044, z + 0.37 * L + 0.085), 0.014)
    _bloc(zone, "inox", (x - 0.025, f - 0.010, z + 0.37 * L + 0.255), (x + 0.025, f - 0.034, z + 0.37 * L + 0.325), 0.012)
    if batons:
        for d in (-0.054, 0.058):
            sweep(zone, "noir", [(x + d, y - 0.075, z + 0.02), (x + d, y - 0.06, z + 1.10)], 0.0045, 5)
            lathe(zone, "joint", [(0.010, 1.08), (0.014, 1.11), (0.012, 1.19), (0.015, 1.21), (0.0001, 1.22)], (x + d, y - 0.06, z), 7)


def snowboard(zone: str, x: float, y: float, z: float, m: str, L: float = 1.55) -> None:
    pts = [(0, 0.03, -0.05), (0.05, 0.10, -0.02), (0.18, 0.135, 0), (L * 0.5, 0.122, 0), (L - 0.18, 0.135, 0), (L - 0.05, 0.10, -0.02), (L, 0.03, -0.05)]
    vs, fs = [], []
    for h, w, d in pts:
        vs += [(x - w, y + d, z + h), (x + w, y + d, z + h), (x + w, y + d + 0.012, z + h), (x - w, y + d + 0.012, z + h)]
    n = len(pts)
    for j in range(n - 1):
        for e in range(4):
            fs.append((j * 4 + e, j * 4 + (e + 1) % 4, j * 4 + 4 + (e + 1) % 4, j * 4 + 4 + e))
    fs += [(3, 2, 1, 0), (n * 4 - 4, n * 4 - 3, n * 4 - 2, n * 4 - 1)]
    add(zone, m, vs, plein(vs, fs))
    for h in (0.31, 0.61):  # fixations : embase, coque arrière et sangle
        _bloc(zone, "noir", (x - 0.065, y, z + h * L), (x + 0.065, y - 0.022, z + h * L + 0.13), 0.010)
        _bloc(zone, "joint", (x - 0.058, y - 0.022, z + h * L + 0.012), (x + 0.058, y - 0.085, z + h * L + 0.045), 0.012)
        _bloc(zone, "laque", (x - 0.055, y - 0.022, z + h * L + 0.085), (x + 0.055, y - 0.048, z + h * L + 0.112), 0.008)


@gen
def ratelier(zone, z, w, paires, snowboards, couleurs=("rouge", "bleu", "blanc", "laquev", "jaune", "noir"), rail=True):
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
    solid(zone, 0, -0.34, w, 0, 0, 1.9)


_BOOT: list = []


def _botte() -> list:
    """chaussure de ski, semelle à z=0, pointe vers -y : [(matière ou "" pour la coque, sommets, faces)]"""
    if _BOOT:
        return _BOOT
    S = [(0.018, -0.030, 0.045, 0.150), (0.050, -0.026, 0.050, 0.148), (0.088, -0.008, 0.050, 0.122), (0.130, 0.020, 0.051, 0.087), (0.185, 0.030, 0.055, 0.078), (0.250, 0.018, 0.058, 0.080), (0.315, 0.002, 0.060, 0.082)]
    seg = 14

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
        r = [anneau(z + dz, *a_z(z + dz), 0.004, range(9, 13)) for dz in (-0.006, 0.006)]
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
            if (r * n + i) % 11 == 7:
                continue
            bottes(zone, (i + 0.5) * p, -0.21, z + h + 0.36, couleurs[(r * 2 + i) % len(couleurs)], pi, True, 0.15)
    part(None)
    solid(zone, 0, -0.40, w, 0, 0, 1.9)


@gen
def casiers(zone, z, w, prof, h, nx=10, nz=2, m="laquev", socle=0.12):
    """casiers individuels ventilés et verrouillables"""
    part("casiers", "casiers individuels", "mobilier")
    box(zone, "joint", (0.01, -prof + 0.04, z), (w - 0.01, 0, z + socle), skip="NBT", lm=0.3)
    box(zone, m, (0, -prof + 0.021, z + socle), (w, 0, z + h), skip="NBS")
    fond(zone, 0, w, z + socle, z + h, -prof + 0.0205)
    lx, lz = w / nx, (h - socle) / nz
    for i in range(nx):
        for k in range(nz):
            a, c = i * lx, z + socle + k * lz
            facade(zone, m, a, a + lx, c, c + lz, -prof)
            for q in range(3):
                box(zone, "joint", (a + 0.07, -prof - 0.001, c + lz - 0.09 - q * 0.022), (a + lx - 0.07, -prof, c + lz - 0.082 - q * 0.022), skip="NTBEW", lm=0.2)
            box(zone, "chene", (a + lx / 2 - 0.035, -prof - 0.004, c + lz - 0.185), (a + lx / 2 + 0.035, -prof, c + lz - 0.145), skip="N", lm=0.3)
            cylindre(zone, "noir", (a + lx - 0.045, -prof, c + lz * 0.48), (a + lx - 0.045, -prof - 0.022, c + lz * 0.48), 0.013, 8)
    box(zone, "chene", (0, -prof, z + h), (w, 0, z + h + 0.025), skip="N")
    part("casques", "casques et masques", "decoration")
    for i in range(nx // 2):
        x = (i * 2 + 0.7 + 0.35 * (i % 3)) * lx
        casque(zone, x, -prof / 2, z + h + 0.025, ("rouge", "blanc", "bleu", "laquev", "jaune")[i % 5], 0.35 * math.sin(i * 2.3))
    part(None)
    solid(zone, 0, -prof, w, 0, 0, h)


@gen
def banc_franchissement(zone, x0, y0, x1, y1, z, h=0.45):
    """banc central à deux assises dos à dos : on arrive côté mouillé, on repart côté sec"""
    part("banc", "banc de franchissement", "mobilier")
    for a, b in ((y0, y0 + 0.31), (y1 - 0.31, y1)):
        for k in range(3):
            rbox(zone, "chene", (x0, a + k * 0.105, z + h - 0.03), (x1, a + k * 0.105 + 0.09, z + h), 0.006)
    n = 4
    for i in range(n + 1):
        x = x0 + 0.05 + (x1 - x0 - 0.13) * i / n
        rbox(zone, "noir", (x, y0 + 0.03, z), (x + 0.03, y1 - 0.03, z + h - 0.03), 0.004)
    box(zone, "chene", (x0 + 0.056, y0 + 0.36, z + 0.02), (x1 - 0.056, y1 - 0.36, z + 0.62), lm=0.6)
    box(zone, "inox", (x0 + 0.056, y0 + 0.02, z + 0.05), (x1 - 0.056, y0 + 0.34, z + 0.06), lm=0.3)  # égouttoir, assez bas pour des chaussures de ski
    box(zone, "chene", (x0 + 0.056, y1 - 0.34, z + 0.14), (x1 - 0.056, y1 - 0.02, z + 0.155), lm=0.3)
    part("chaussures", "chaussures du retour de ski", "decoration")
    for i, m in enumerate(("noir", "bleu", "blanc", "rouge")):
        bottes(zone, x0 + 0.45 + i * 0.78, y0 + 0.17, z + 0.06, m, 0)
    part(None)
    solid(zone, x0, y0, x1, y1, 0, h)


def gant(zone: str, x: float, y: float, z: float, m: str, s: int = 1) -> None:
    """gant de ski enfilé sur un tube, doigts vers le haut ; s = côté du pouce"""
    soft(zone, "noir", (x, y, z + 0.035), (0.088, 0.055, 0.085), 0.022, 0, 4)
    soft(zone, m, (x, y, z + 0.135), (0.098, 0.050, 0.150), 0.024, 0, 4)
    soft(zone, m, (x + s * 0.056, y, z + 0.115), (0.034, 0.036, 0.085), 0.016, 0, 3, ry=s * 0.55)


@gen
def sechoir_vetements(zone, z, w, n=6, couleurs=("rouge", "bleu", "jaune", "noir", "laquev", "blanc"), gants=8, rail=0.29, sc=1.0):
    """penderie ouverte à air tiède : tringle à la distance rail du mur, égouttoir, deux rangs de gants sur tubes ; sc = taille des vestes"""
    part("support", "penderie de séchage", "equipement")
    box(zone, "inox", (0, -rail - 0.20, z + 0.02), (w, 0, z + 0.05), skip="NB", lm=0.4)
    for x in (0.0, w - 0.03):
        box(zone, "inox", (x, -0.03, z), (x + 0.03, 0, z + 2.0), skip="N", lm=0.4)
        barre(zone, (x + 0.015, -0.02, z + 1.86), (x + 0.015, -rail - 0.01, z + 1.86), "inox", 0.012)
    barre(zone, (0, -rail, z + 1.86), (w, -rail, z + 1.86), "inox", 0.014, 8)
    part("vetements", "vestes et gants", "decoration")
    for i in range(n):
        manteau(zone, w * (i + 0.5) / n, -rail, z + 1.82, couleurs[i % len(couleurs)], pi / 2, 0.85, sc)
    part("support")
    for k in range(2):
        rbox(zone, "inox", (0.03, -0.09 - k * 0.15, z + 0.30), (w - 0.03, -0.04 - k * 0.15, z + 0.35), 0.006)
        for i in range(gants):
            u = 0.10 + (w - 0.20) * i / (gants - 1)
            barre(zone, (u, -0.065 - k * 0.15, z + 0.35), (u, -0.075 - k * 0.15, z + 0.47), "inox", 0.011, 6)
            gant(zone, u, -0.075 - k * 0.15, z + 0.42, couleurs[(i // 2 + 2 + k * 3) % len(couleurs)], 1 if i % 2 else -1)
    part(None)
    solid(zone, 0, -rail - 0.20, w, 0, 0, 2.0)


# ---------------------------------------------------------------- technique
@gen
def ballon(zone, x, y, z, r=0.31, h=1.85, m="blanc", tubes=("cuivre", "cuivre"), ztube=2.45):
    lathe(zone, "noir", [(r * 0.8, 0), (r * 0.8, 0.08)], (x, y, z), 20)
    lathe(zone, m, [(r * 0.9, 0.08), (r, 0.11), (r, h - 0.12), (r * 0.82, h - 0.03), (0.06, h), (0.0001, h)], (x, y, z), 28)
    box(zone, "noir", (x - 0.05, y - r - 0.012, z + 0.55), (x + 0.05, y - r + 0.03, z + 0.72), lm=0.3)
    box(zone, "ledvert", (x - 0.02, y - r - 0.014, z + 0.64), (x + 0.02, y - r - 0.012, z + 0.66), skip="N", lm=0.2)
    for i, c in enumerate(tubes):
        d = (i - (len(tubes) - 1) / 2) * 0.16
        tuyau(zone, c, [(x + d, y, z + h - 0.02), (x + d, y, z + ztube), (x + d, y + r - 0.02, z + ztube)], 0.014)
    solid(zone, x - r, y - r, x + r, y + r, 0, h)


@gen
def module_hydraulique(zone, z, w=0.55, p=0.48, h=1.75):
    """module intérieur de la pompe à chaleur"""
    rbox(zone, "blanc", (0, -p, z + 0.03), (w, 0, z + h), 0.015)
    box(zone, "joint", (0.004, -p - 0.001, z + 0.92), (w - 0.004, -p, z + 0.925), skip="N", lm=0.2)
    box(zone, "verrenoir", (w / 2 - 0.11, -p - 0.006, z + 1.32), (w / 2 + 0.11, -p, z + 1.47), skip="N", lm=0.3)
    box(zone, "ledvert", (w / 2 - 0.07, -p - 0.008, z + 1.40), (w / 2 + 0.01, -p - 0.006, z + 1.43), skip="N", lm=0.2)
    for i, m in enumerate(("isolant", "isolant", "cuivre")):
        tuyau(zone, m, [(0.12 + i * 0.13, -p / 2, z + h), (0.12 + i * 0.13, -p / 2, z + 2.42)], 0.024 if m == "isolant" else 0.012)
    solid(zone, 0, -p, w, 0, 0, h)


@gen
def vase(zone, x, y, z, r=0.17, m="rouge", trace=()):
    """vase d'expansion mural, dos vers x décroissant ; trace = suite du tube de raccordement"""
    lathe(zone, m, [(0.0001, -0.20), (r * 0.45, -0.19), (r * 0.82, -0.155), (r, -0.10), (r, 0.10), (r * 0.82, 0.155), (r * 0.45, 0.19), (0.0001, 0.20)], (x, y, z), 24)
    tuyau(zone, "cuivre", [(x, y, z - 0.19), (x, y, z - 0.34), *trace], 0.009, 7, 0.04)
    box(zone, "noir", (x - r - 0.02, y - 0.02, z - 0.012), (x - r * 0.9, y + 0.02, z + 0.012), lm=0.3)


@gen
def centrale_vmc(zone, x, y, z, L=1.0, p=0.58, h=0.36):
    """centrale de ventilation double flux murale, dos à x, longueur le long de y"""
    rbox(zone, "blanc", (x, y, z), (x + p, y + L, z + h), 0.012)
    for u in (0.07, L - 0.07):
        cylindre(zone, "inox", (x + p, y + u, z + h - 0.05), (x + p + 0.012, y + u, z + h - 0.05), 0.014, 10)
    box(zone, "joint", (x + p, y + L / 2 - 0.0015, z + 0.02), (x + p + 0.0008, y + L / 2 + 0.0015, z + h - 0.02), skip="WNSTB", lm=0.2)
    box(zone, "verrenoir", (x + p, y + 0.16, z + 0.06), (x + p + 0.004, y + 0.34, z + 0.13), skip="W", lm=0.2)
    box(zone, "ledvert", (x + p + 0.004, y + 0.18, z + 0.085), (x + p + 0.005, y + 0.23, z + 0.105), skip="WNSTB", lm=0.2)


@gen
def tabouret(zone, x, y, z, m="chene", h=0.45):
    """tabouret rond, rangé sous la table quand il ne sert pas"""
    lathe(zone, m, [(0.150, -0.030), (0.165, -0.024), (0.168, -0.008), (0.160, 0.0), (0.0001, -0.004)], (x, y, z + h), 28)
    for i in range(4):
        q = pi / 4 + i * pi / 2
        sweep(zone, "noir", [(x + 0.105 * math.cos(q), y + 0.105 * math.sin(q), z + h - 0.028), (x + 0.160 * math.cos(q), y + 0.160 * math.sin(q), z)], 0.010, 8)
    solid(zone, x - 0.17, y - 0.17, x + 0.17, y + 0.17, 0, h)


@gen
def pompes(zone, z, w, n=3):
    """panoplie : circulateurs, vannes et compteurs d'énergie, un départ par logement"""
    part("panoplie", "circulateurs, vannes et compteurs", "equipement")
    box(zone, "blanc", (0, -0.02, z + 0.75), (w, 0, z + 1.75), skip="N", lm=0.5)
    p = w / n
    for i in range(n):
        x = (i + 0.5) * p
        for d, m in ((-0.10, "rouge"), (0.10, "bleu")):
            barre(zone, (x + d, -0.10, z + 0.62), (x + d, -0.10, z + 2.40), "isolant", 0.022, 8)
            cylindre(zone, m, (x + d, -0.13, z + 0.86), (x + d, -0.165, z + 0.86), 0.028, 10)
        rbox(zone, "noir", (x - 0.17, -0.19, z + 1.12), (x - 0.03, -0.05, z + 1.30), 0.02)
        cylindre(zone, "rouge", (x - 0.10, -0.19, z + 1.21), (x - 0.10, -0.225, z + 1.21), 0.045, 14)
        rbox(zone, "blanc", (x + 0.05, -0.17, z + 1.38), (x + 0.15, -0.05, z + 1.52), 0.01)
        box(zone, "ledvert", (x + 0.07, -0.172, z + 1.45), (x + 0.13, -0.17, z + 1.48), skip="N", lm=0.2)
    part("pot-a-boues", "pot à boues et filtre", "equipement")
    lathe(zone, "laiton", [(0.03, 0), (0.055, 0.03), (0.055, 0.20), (0.03, 0.23), (0.0001, 0.23)], (w - 0.08, -0.12, z + 0.42), 14)
    part(None)
    solid(zone, 0, -0.30, w, 0, 0, 1.8)


@gen
def arrivee_eau(zone, z, w=0.9):
    """compteur, disjoncteur, filtre, anti-tartre et vannes de coupure"""
    box(zone, "blanc", (0, -0.02, z + 0.6), (w, 0, z + 1.6), skip="N", lm=0.5)
    barre(zone, (0.06, -0.12, z + 0.05), (0.06, -0.12, z + 1.05), "bleu", 0.017, 8)
    tuyau(zone, "bleu", [(0.06, -0.12, z + 1.0), (0.06, -0.12, z + 1.10), (w - 0.06, -0.12, z + 1.10), (w - 0.06, -0.12, z + 2.42)], 0.014)
    for x, m in ((0.30, "bleu"), (0.52, "blanc")):
        lathe(zone, m, [(0.045, -0.30), (0.06, -0.27), (0.06, -0.04), (0.045, 0.0)], (x, -0.12, z + 1.07), 16)
        lathe(zone, "noir", [(0.05, 0), (0.05, 0.05), (0.0001, 0.05)], (x, -0.12, z + 1.07), 12)
    for x in (0.16, 0.68):
        barre(zone, (x, -0.12, z + 1.10), (x, -0.19, z + 1.10), "laiton", 0.012)
        barre(zone, (x - 0.05, -0.19, z + 1.10), (x + 0.05, -0.19, z + 1.10), "rouge", 0.008)
    solid(zone, 0, -0.22, w, 0, 0, 1.7)


@gen
def tableau_elec(zone, z, w=0.60, h=1.15, rangs=5, prof=0.14):
    rbox(zone, "blanc", (0, -prof, z + 0.80), (w, 0, z + 0.80 + h), 0.012)
    for r in range(rangs):
        a = z + 0.90 + r * (h - 0.14) / rangs
        box(zone, "noir", (0.05, -prof - 0.003, a), (w - 0.05, -prof, a + 0.09), skip="N", lm=0.3)
        for i in range(9):
            q = 0.07 + i * (w - 0.14) / 9
            box(zone, "laque", (q, -prof - 0.008, a + 0.02), (q + 0.028, -prof - 0.003, a + 0.07), skip="N", lm=0.2)
    box(zone, "ledvert", (0.06, -prof - 0.004, z + 0.80 + h - 0.05), (0.075, -prof, z + 0.80 + h - 0.035), skip="N", lm=0.2)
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
    """vélo semi-vertical : roue arrière au sol à y (côté allée), roue avant levée vers +y*sens ; axe du cadre dans le plan x"""
    k = 1.0 if adulte else 0.78
    a = math.radians(incl)
    # plan du vélo : u vers l'avant, v vers le haut, w latéral ; la roue arrière reste au sol
    R_ = 0.34

    def P(u: float, v: float, w: float = 0.0) -> tuple:
        du, dv = u, v - R_
        U = du * math.cos(a) - dv * math.sin(a)
        Q = du * math.sin(a) + dv * math.cos(a) + R_
        return x + w * k, y + sens * U * k, z + Q * k

    def roue(cu: float) -> None:
        sweep(zone, "caoutchouc", [P(cu + (R_ - 0.02) * math.cos(q), R_ + (R_ - 0.02) * math.sin(q)) for q in np.linspace(0, 2 * pi, 29)], 0.021 * k, 6, close=False)
        for q in (0, pi / 3, 2 * pi / 3):
            sweep(zone, "inox", [P(cu + 0.31 * math.cos(q), R_ + 0.31 * math.sin(q)), P(cu - 0.31 * math.cos(q), R_ - 0.31 * math.sin(q))], 0.0025, 3, close=False)

    roue(0.0)
    roue(1.08)
    bb, st, ht, hb = (0.43, 0.29), (0.27, 0.80), (0.86, 0.80), (0.91, 0.64)
    for p, q, r in ((bb, st, 0.016), (st, ht, 0.016), (bb, hb, 0.021), (hb, ht, 0.022)):
        barre(zone, P(*p), P(*q), m, r * k, 6)
    for s in (-1, 1):
        barre(zone, P(0, R_, s * 0.05), P(*bb, s * 0.02), m, 0.009 * k, 5)
        barre(zone, P(0, R_, s * 0.05), P(0.29, 0.72, s * 0.012), m, 0.008 * k, 5)
        barre(zone, P(1.08, R_, s * 0.045), P(hb[0], hb[1] - 0.02, s * 0.03), "noir", 0.011 * k, 5)
    sweep(zone, "noir", [P(0.80, 1.00, -0.30), P(0.87, 0.98, -0.08), P(0.87, 0.98, 0.08), P(0.80, 1.00, 0.30)], 0.013 * k, 6)
    barre(zone, P(*ht), P(0.87, 0.98), "noir", 0.014 * k, 6)
    barre(zone, P(*st), P(0.24, 0.92), "inox", 0.012 * k, 6)
    sweep(zone, "noir", [P(0.10, 0.94), P(0.22, 0.945), P(0.38, 0.93)], [0.055 * k, 0.045 * k, 0.014 * k], 8)
    sweep(zone, "inox", [P(*bb, -0.012), P(*bb, 0.012)], 0.085 * k, 12)
    for s in (-1, 1):
        q = (bb[0] + s * 0.12, bb[1] - s * 0.12)
        barre(zone, P(*bb, s * 0.05), P(*q, s * 0.05), "noir", 0.008 * k, 5)
        barre(zone, P(*q, s * 0.05), P(*q, s * 0.14), "noir", 0.014 * k, 6)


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


@gen
def fraise_a_neige(zone, z):
    """fraise à neige rangée, 0,70 x 1,00 m, dos à y=0"""
    box(zone, "rouge", (0.06, -1.00, z + 0.04), (0.64, -0.72, z + 0.46), lm=0.5)
    cylindre(zone, "noir", (0.10, -0.98, z + 0.24), (0.60, -0.98, z + 0.24), 0.17, 14)
    rbox(zone, "rouge", (0.18, -0.72, z + 0.22), (0.52, -0.30, z + 0.52), 0.03)
    sweep(zone, "rouge", [(0.35, -0.80, z + 0.46), (0.35, -0.80, z + 0.80), (0.35, -0.92, z + 0.95)], [0.07, 0.07, 0.08], 10)
    for x in (0.12, 0.50):
        cylindre(zone, "caoutchouc", (x, -0.45, z + 0.19), (x + 0.10, -0.45, z + 0.19), 0.19, 18)
        sweep(zone, "noir", [(x + 0.05, -0.35, z + 0.45), (x + 0.05, -0.10, z + 0.95), (x + 0.05, -0.02, z + 0.98)], 0.014, 6)
    barre(zone, (0.17, -0.06, z + 0.97), (0.55, -0.06, z + 0.97), "noir", 0.014)
    solid(zone, 0, -1.0, 0.7, 0, 0, 1.0)


@gen
def outils_muraux(zone, z, w):
    """rail et outils : pelles à neige, balai, râteau"""
    box(zone, "chene", (0, -0.03, z + 1.55), (w, 0, z + 1.65), skip="N")
    for i, (m, l, h) in enumerate((("bleu", 0.40, 0.34), ("rouge", 0.34, 0.30), ("noir", 0.30, 0.10))):
        x = w * (i + 0.5) / 3
        barre(zone, (x, -0.06, z + 0.40), (x, -0.05, z + 1.75), "chene", 0.014, 6)
        l = min(l, w / 3 - 0.02)
        rbox(zone, m, (x - l / 2, -0.09, z + 0.12), (x + l / 2, -0.04, z + 0.12 + h), 0.012)
    solid(zone, 0, -0.12, w, 0, 0, 1.7)


# ---------------------------------------------------------------- menuiseries et textiles complémentaires
@gen
def porte_entree(zone, id, w, h, z, ch=1, ang=86):
    """porte d'entrée : dormant centré sur y=0, vantail bois et oculus vitré, ouverture vers -y ; ch = 0 ou 1, charnière à x=0 ou x=w"""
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
        specials.append(dict(kind="glass", zone=zone, dyn=id, P=[(a + f, ym, z0 + 0.85), (b - f, ym, z0 + 0.85), (b - f, ym, z1 - f), (a + f, ym, z1 - f)]))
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
