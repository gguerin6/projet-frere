"""Combles, logement 2 : trois chambres (3 + 2 + 2 couchages permanents), salle d'eau, palier et rangement bas.

L'escalier arrive au milieu, dans la trémie existante, parallèle aux façades. Tout ce qui se fait debout est au centre, sous plus de 1,80 m
(x de 3,02 à 6,98) ; les lits, les penderies basses, la ventilation et les valises occupent les pentes.
"""
from equipements import *
from gros_oeuvre import *

Z = zC
_p = BAT["plan"]["combles"]
kx0, kx1 = _p["pied_droit_ouest_x"], _p["pied_droit_est_x"]
HP = _p["hauteur_portes"]
kh = rz_(kx0)
h_ = lambda x: rz_(x) - Z  # hauteur sous rampant
TX0, TY0, TX1, TY1 = BAT["plan"]["escalier"]["tremie"]
_pan = BAT["enveloppe_info"]["pannes"]
vol = lambda *d: dict(rangement=True, rangement_m3=round(float(np.prod(d)), 2))


# ---------------------------------------------------------------- murs sous pente
def crete(a: float, b: float) -> list[tuple]:
    """arête haute d'une paroi le long de x, de b vers a"""
    return [(b, rz_(b)), *([(XR, ridge)] if a < XR < b else []), (a, rz_(a))]


def pan(m: str, y: float, a: float, b: float, sens: int, portes: list = (), trous: list = (), z0: float = Z) -> None:
    """paroi verticale le long de x au plan y ; sens -1 regarde le sud, +1 le nord ; portes = (a, b, hauteur en a, hauteur en b) ; trous = (x0, x1, z0, z1)"""
    pts = [(a, z0)]
    for p, q, h, *k in sorted(portes):
        pts += [(p, z0), (p, z0 + h), (q, z0 + (k[0] if k else h)), (q, z0)]
    pts += [(b, z0), *crete(a, b)]
    ho = [[(p, r), (q, r), (q, s), (p, s)] for p, q, r, s in trous]
    if sens < 0:
        poly("C", m, (0, y, 0), (1, 0, 0), (0, 0, 1), pts, ho)
    else:
        poly("C", m, (0, y, 0), (-1, 0, 0), (0, 0, 1), [(-p, q) for p, q in pts][::-1], [[(-p, q) for p, q in h][::-1] for h in ho])


def cloison_c(cid: str) -> None:
    """cloison de building.json dont le dessus suit la pente du toit"""
    c = CLO[cid]
    r = x0, y0, x1, y1 = tuple(c["rect"])
    P = [(p, q, h, h + (rz_(q) - rz_(p) if c.get("dessus_rampant") else 0)) for p, q, h in c["passages"]]
    ob(cid, c["nom"], "cloison")
    if x1 - x0 > y1 - y0:
        op = [(a, b, Z, Z + h) for a, b, h, _ in P]
        for y, n, s in ((y0, "S", -1), (y1, "N", 1)):
            for a, b, m in bandes("C", "x", y, x0, x1, n, op):
                pan(m, y, a, b, s, [p for p in P if a - 1e-6 <= p[0] and p[1] <= b + 1e-6])
        for a, b, h, k in P:
            rect("C", "mur", (a, y0, Z), (0, 1, 0), (0, 0, 1), y1 - y0, h)
            rect("C", "mur", (b, y1, Z), (0, -1, 0), (0, 0, 1), y1 - y0, k)
            rect("C", "mur", (a, y1, Z + h), (b - a, 0, k - h), (0, -1, 0), math.hypot(b - a, k - h), y1 - y0)
        for x, f in ((x0, False), (x1, True)):
            if about("C", r, "x", f):
                rect("C", "mur", (x, y0 if f else y1, Z), (0, 1 if f else -1, 0), (0, 0, 1), y1 - y0, h_(x))
        for a, b in zip(*(lambda q: (q, q[1:]))([x0, *([XR] if x0 < XR < x1 else []), x1])):  # dessus, vu en coupe
            k = V((b - a, 0, rz_(b) - rz_(a)))
            rect("C", "cap", (a, y0 - 0.003, rz_(a) + 0.002), tuple(k), (0, 1, 0), k.length, y1 - y0 + 0.006, lm=0.05, grp="cap")
        bords = [x0] + [v for p in sorted(P) for v in p[:2]] + [x1]
        for a, b in zip(bords[::2], bords[1::2]):
            solids.append([a, y0, b, y1, Z, ridge])
    else:
        op = [(a, b, Z, Z + h) for a, b, h, _ in P]
        for x, n in ((x0, "O"), (x1, "E")):
            for a, b, m in bandes("C", "y", x, y0, y1, n, op):
                hs = [(p - a, 0, q - a, h) for p, q, h, _ in P if a - 1e-6 <= p and q <= b + 1e-6]
                if n == "E":
                    rect("C", m, (x, a, Z), (0, 1, 0), (0, 0, 1), b - a, h_(x), hs)
                else:
                    rect("C", m, (x, b, Z), (0, -1, 0), (0, 0, 1), b - a, h_(x), [(b - a - q, 0, b - a - p, h) for p, _, q, h in hs])
        for a, b, h, _ in P:
            rect("C", "mur", (x1, a, Z), (-1, 0, 0), (0, 0, 1), x1 - x0, h)
            rect("C", "mur", (x0, b, Z), (1, 0, 0), (0, 0, 1), x1 - x0, h)
            rect("C", "mur", (x0, a, Z + h), (0, 1, 0), (1, 0, 0), b - a, x1 - x0)
        for y, f in ((y0, False), (y1, True)):
            if about("C", r, "y", f):
                xs = (x0, x1)
                pts = [(x0, Z), (x1, Z), (x1, rz_(x1)), (x0, rz_(x0))]
                if f:
                    poly("C", "mur", (0, y, 0), (-1, 0, 0), (0, 0, 1), [(-p, q) for p, q in pts][::-1])
                else:
                    poly("C", "mur", (0, y, 0), (1, 0, 0), (0, 0, 1), pts)
        k = V((x1 - x0, 0, rz_(x1) - rz_(x0)))
        rect("C", "cap", (x0, y0 - 0.003, rz_(x0) + 0.002), tuple(k), (0, 1, 0), k.length, y1 - y0 + 0.006, lm=0.05, grp="cap")
        bords = [y0] + [v for p in sorted(P) for v in p[:2]] + [y1]
        for a, b in zip(bords[::2], bords[1::2]):
            solids.append([x0, a, x1, b, Z, ridge])


def prisme(m: str, P: list, y0: float, y1: float, lm: float = 0.7) -> None:
    """volume de profil P (x, z), décrit dans le sens direct vu du sud, entre les plans y0 et y1 ; le dessous posé au sol n'est pas créé"""
    poly("C", m, (0, y0, 0), (1, 0, 0), (0, 0, 1), P, lm=lm)
    poly("C", m, (0, y1, 0), (-1, 0, 0), (0, 0, 1), [(-x, z) for x, z in P][::-1], lm=lm)
    for p, q in zip(P, P[1:] + P[:1]):
        if max(p[1], q[1]) > Z + 0.001:
            u = (q[0] - p[0], 0, q[1] - p[1])
            rect("C", m, (p[0], y1, p[1]), u, (0, -1, 0), math.hypot(u[0], u[2]), y1 - y0, lm=lm)


def porte_rampant(id: str, a: float, b: float, at: float, h: float, ang: float, open0: bool = True) -> None:
    """porte battante à dessus incliné, parallèle au rampant ouest ; h : hauteur de la baie en x = a ; charnières côté haut, en x = b"""
    T, e, c = 0.045, 0.012, 0.05
    H = lambda x: Z + h + (x - a) * sl
    prisme("chene", [(a - c, Z), (a + 0.015, Z), (a + 0.015, H(a + 0.015) - 0.015), (b - 0.015, H(b - 0.015) - 0.015), (b - 0.015, Z), (b + c, Z), (b + c, H(b + c) + 0.05), (a - c, H(a - c) + 0.05)], at - T - e, at + T + e, 0.4)
    part("vantail", "vantail", "porte")
    with dyn(id, "C", (b - 0.017, at, Z), ang, open0):
        prisme("chene", [(a + 0.018, Z + 0.008), (b - 0.018, Z + 0.008), (b - 0.018, H(b - 0.018) - 0.018), (a + 0.018, H(a + 0.018) - 0.018)], at - 0.02, at + 0.02)
        for s in (-1, 1):
            sweep("C", "noir", [(a + 0.078 + u, at + v, Z + 1.0) for u, v in ((0, s * 0.02), (0, s * 0.065), (0.11, s * 0.065))], 0.009, 8)
    part(None)
    solids.append(dict(door=id, r=[a, at - 0.05, b, at + 0.05, Z, H(b)]))  # hauteur au point haut du dessus incliné


def baie(q: tuple, sud: bool, m: str = "chene") -> None:
    """tableau d'une baie de pignon, habillé de bois"""
    a, b, c, d = q
    y0, y1 = (0.0, iy0) if sud else (iy1, DP)
    rect("C", m, (a, y0, c), (0, 1, 0), (0, 0, 1), y1 - y0, d - c)
    rect("C", m, (b, y1, c), (0, -1, 0), (0, 0, 1), y1 - y0, d - c)
    rect("C", m, (a, y1, d), (1, 0, 0), (0, -1, 0), b - a, y1 - y0)
    rect("C", m, (a, y0, c), (1, 0, 0), (0, 1, 0), b - a, y1 - y0)


ob("combles-pignon-sud", "Pignon sud, face intérieure", "mur-exterieur")
for a, b, m in bandes("C", "x", iy0, kx0, kx1, "N"):
    pan(m, iy0, a, b, 1, (), [q for q in [LUC, *PS] if a <= q[0] and q[1] <= b])
solids.append([0, 0, W, iy0 + 0.02, Z, ridge])
ob("combles-pignon-nord", "Pignon nord, face intérieure", "mur-exterieur")
for a, b, m in bandes("C", "x", iy1, kx0, kx1, "S"):
    pan(m, iy1, a, b, -1, (), [q for q in PN if a <= q[0] and q[1] <= b])
solids.append([0, iy1 - 0.02, W, DP, Z, ridge])
for q, id, nom, sud in ((LUC, "combles-lucarne", "Petite fenêtre existante du pignon", True), (PS[0], "combles-fenetre-pignon-so", "Fenêtre proposée, chambre 1", True),
                        (PS[1], "combles-fenetre-pignon-se", "Fenêtre proposée, chambre 2", True), (PN[0], "combles-fenetre-pignon-ne", "Fenêtre proposée, chambre 3", False)):
    ob(id, nom, "fenetre")
    baie(q, sud)
    windowfix("C", "S" if sud else "N", *q, 0.25 if sud else DP - 0.25)
    if q is not LUC:
        with place(2 if sud else 0, (q[0] + q[1]) / 2 + (0.40 if sud else -0.40) * (1 if sud else 1), 0.28 if sud else DP - 0.28):
            poignee_fenetre("C", 0, (q[2] + q[3]) / 2)
for x, n, id, nom in ((kx0, "E", "combles-pied-droit-ouest", "Pied-droit ouest"), (kx1, "O", "combles-pied-droit-est", "Pied-droit est")):
    ob(id, nom, "cloison")
    for a, b, m in bandes("C", "y", x, iy0, iy1, n):
        rect("C", m, (x, a if n == "E" else b, Z), (0, 1 if n == "E" else -1, 0), (0, 0, 1), b - a, kh - Z)
    solids.append([0, 0, kx0 + 0.02, DP, Z, ridge] if n == "E" else [kx1 - 0.02, 0, W, DP, Z, ridge])
for c in CLO:
    if zone_de(c) == "C":
        cloison_c(c)
sols("C", rot=True)
for a in ((kx0, iy0, kx1, TY0), (kx0, TY0, TX0, iy1), (TX1, TY0, kx1, iy1), (TX0, TY1, TX1, iy1)):
    F("C", "combles-sol", *a)

# ---------------------------------------------------------------- rampants et charpente apparente
for s in (-1, 1):
    k, wd = math.hypot(1, sl), iy1 - iy0
    ex = kx0 if s < 0 else kx1
    U, Vv = V((0, -s, 0)), V((-s, 0, sl)).normalized()
    cote = "ouest" if s < 0 else "est"
    ob(f"combles-rampant-{cote}", f"Rampant {cote} en lambris clair", "plafond")
    rect("C", "lambris", (ex, iy0 if s < 0 else iy1, kh), tuple(U), tuple(Vv), wd, (XR - kx0) * k, grp="toitint", rot=False)
    ob(f"combles-panne-{cote}", f"Panne {cote}, à la place vue dehors", "structure")
    x = XR + s * _pan["axes_depuis_le_faitage_m"][0]
    box("C", "chenefonce", (x - 0.10, iy0, _pan["dessous_z"][0]), (x + 0.10, iy1, rz_(x) + 0.05), skip="TNS", grp="toitint")
ob("combles-panne-faitiere", "Panne faîtière", "structure")
box("C", "chenefonce", (XR - 0.08, iy0, ridge - 0.16), (XR + 0.08, iy1, ridge), skip="TNS", grp="toitint")

# coffrages des deux conduits de ventilation : au-dessus du WC et de la douche, puis en fausse poutre sous la panne faîtière, au-dessus du palier
VX, VB, ZD = 0.27, 0.27, Z + 2.12
(BX0, BY0, BX1, BY1), DX0, DY0 = PAR_ID["combles-salle-eau"]["rects"][0], 3.95, 5.60  # salle d'eau, puis angle de la douche
ob("combles-coffrage-ventilation", "Coffrages des conduits de ventilation : douche, WC et fausse poutre du palier", "equipement")
box("C", "chenefonce", (XR - VX, TY0, ridge - VB), (XR + VX, 4.84, ridge - 0.05), skip="TNS", grp="toitint")
rect("C", "mur", (DX0, BY1, ZD), (1, 0, 0), (0, -1, 0), BX1 - DX0, BY1 - DY0, grp="toitint")
poly("C", "mur", (0, DY0, 0), (1, 0, 0), (0, 0, 1), [(DX0, ZD), (BX1, ZD), (BX1, rz_(BX1)), (DX0, rz_(DX0))], grp="toitint")
rect("C", "mur", (DX0, BY1, ZD), (0, -1, 0), (0, 0, 1), BY1 - DY0, rz_(DX0) - ZD, grp="toitint")
yc, ec = BY1 - 0.25, 0.26
poly("C", "mur", (0, yc, 0), (1, 0, 0), (0, 0, 1), [(BX0, rz_(BX0) - ec), (DX0, rz_(DX0) - ec), (DX0, rz_(DX0)), (BX0, rz_(BX0))], grp="toitint")
rect("C", "mur", (BX0, BY1, rz_(BX0) - ec), (DX0 - BX0, 0, (DX0 - BX0) * sl), (0, -1, 0), (DX0 - BX0) * math.hypot(1, sl), 0.25, grp="toitint")
rect("C", "mur", (DX0, yc, rz_(DX0) - ec), (0, 1, 0), (0, 0, 1), 0.25, ZD - rz_(DX0) + ec, grp="toitint")

# ---------------------------------------------------------------- portes
ob("combles-porte-chambre1", "Porte de la chambre 1, à dessus incliné", "porte")
porte_rampant("c1", *CLO["combles-cage-sud"]["passages"][0][:2], 3.04, CLO["combles-cage-sud"]["passages"][0][2], 88)
ob("combles-porte-chambre2", "Porte de la chambre 2", "porte")
door("C", "c2", "y", 4.07, 4.79, 6.365, Z, HP, 1, 88)
ob("combles-porte-chambre3", "Porte de la chambre 3", "porte")
door("C", "c3", "x", 5.00, 5.71, 4.885, Z, HP, 0, 86)
ob("combles-porte-salle-eau", "Porte de la salle d’eau", "porte")
door("C", "c4", "x", 3.70, 4.36, 4.885, Z, HP, 0, 86, open0=False)
ob("combles-trappe-bagagerie", "Portillon du rangement bas et de la ventilation", "porte")
a, b, h = CLO["combles-cage-ouest"]["passages"][0]
with dyn("c5", "C", (2.645, b - 0.02, Z), 85, False):
    part("vantail", "vantail", "porte")
    rbox("C", "chene", (2.625, a + 0.012, Z + 0.01), (2.665, b - 0.012, Z + h - 0.012), 0.003)
    for s in (-1, 1):
        sweep("C", "noir", [(2.645 + s * 0.02, a + 0.07, Z + 0.90), (2.645 + s * 0.05, a + 0.07, Z + 0.90), (2.645 + s * 0.05, a + 0.07, Z + 0.76)], 0.007, 6)
part(None)
solids.append(dict(door="c5", r=[2.60, a, 2.69, b, Z, Z + h]))


# ---------------------------------------------------------------- palier
@gen
def garde(p, q):
    L = math.dist(p, q)
    sweep("C", "chene", [(*p, Z + 1.00), (*q, Z + 1.00)], 0.021, 12)
    n = int(L / 0.105)
    for i in range(n + 1):
        r = i / n
        x, y = p[0] + (q[0] - p[0]) * r, p[1] + (q[1] - p[1]) * r
        sweep("C", "noir", [(x, y, Z), (x, y, Z + 0.99)], 0.012 if i in (0, n) else 0.006, 6)


@gen
def penderie_basse(L: float, x0: float, prof: float, n: int, est: bool, haut: float) -> None:
    """penderie sous la pente, entre deux cloisons : façades verticales de hauteur haut, bandeau jusqu'au rampant ; dos à y=0, à l'abscisse x0 de la maison"""
    xf = x0 + (-1 if est else 1) * prof
    fond("C", 0, L, Z, Z + haut, -prof + 0.0205)
    for i in range(n):
        facade("C", "chene", L * i / n, L * (i + 1) / n, Z + 0.06, Z + haut, -prof)
        poignee_v("C", L * (i + (0.90 if i % 2 == 0 else 0.10)) / n, -prof, Z + 0.80, Z + 1.05)
    box("C", "chene", (0, -prof + 0.004, Z + haut + 0.003), (L, -prof + 0.021, rz_(xf) - 0.001), skip="TNEW", lm=0.5)


ob("combles-garde-corps", "Garde-corps de la trémie, côté palier", "garde-corps")
garde((TX0 + 0.02, TY1 + 0.025), (TX1 - 0.02, TY1 + 0.025))
solids.append([TX0, TY1, TX1, TY1 + 0.05, Z, Z + 1.05])
ob("combles-placards-palier", "Placard du palier, sous la pente : linge et ménage", "mobilier", usage=vol(1.13, 0.57, 1.45))
with place(1, 2.09, TY0):
    penderie_basse(1.135, 2.09, 0.60, 2, False, 1.58)
    solid("C", 0, -0.60, 1.135, 0, 0, 1.45)
rect("C", "mur", (2.09, 4.22, Z), (0, -1, 0), (0, 0, 1), 1.135, h_(2.09))  # dos et joue du placard, vus du rangement bas
pan("mur", 4.22, 2.09, 2.60, 1)
ob("combles-tableau-palier", "Tableau du palier", "decoration")
pic("C", "art2", (4.70, 4.84, Z + 1.50), 0.34, 0.44, "S")

# ---------------------------------------------------------------- rangement bas, à l'ouest : ventilation, valises, couettes
ob("combles-vmc", "Ventilation double flux du logement 2, dans le rangement bas", "equipement", usage=dict(technique=True))
box("C", "isolant", (1.36, 5.44, Z), (1.92, 6.42, Z + 0.05), skip="B", lm=0.4)
centrale_vmc("C", 1.35, 5.43, Z + 0.05)
for x, y, e in ((1.45, 6.295, 0.09), (1.45, 6.425, 0.09), (1.64, 6.295, 0.23), (1.64, 6.425, 0.23)):  # quatre conduits montent sous le rampant, vers le coffre au-dessus du WC
    sweep("C", "isolant", [(x, y, Z + 0.40), (x, y, rz_(x) - e - 0.05), (x + 0.05, y, rz_(x + 0.05) - e), (2.97, y, rz_(2.97) - e)], 0.060, 12)
ob("combles-bagagerie", "Valises et couettes de réserve", "mobilier", usage=vol(1.10, 1.75, 1.05))
for x, y, m, l, h in ((1.32, 3.30, "bleu", 0.44, 0.64), (1.32, 3.63, "laquev", 0.46, 0.70), (1.34, 3.96, "rouge", 0.40, 0.55), (1.80, 3.36, "joint", 0.34, 0.60), (1.80, 3.68, "jaune", 0.34, 0.52), (1.36, 4.32, "noir", 0.48, 0.68)):
    valise("C", x, y, Z, m, l, 0.25, h)
for x, y in ((1.42, 4.92), (1.42, 5.05)):
    soft("C", "linblanc", (x, 4.95, Z + (0.12 if y < 5 else 0.33)), (0.80, 0.50, 0.20), 0.07, 0.02, 8)

# ---------------------------------------------------------------- chambre 1 : trois lits de 90, armoire toute hauteur
for i, (id, nom, x, y, m, low) in enumerate((("combles-ch1-lit-90", "Lit 90 sous la fenêtre", 4.205, 1.055, "linocre", 0.04), ("combles-ch1-lit-2", "Lit 90 sud, pieds sous la pente", 1.935, 1.055, "linvert", 0.06), ("combles-ch1-lit-3", "Lit 90 nord, pieds sous la pente", 1.935, 2.505, "linvert", 0.06))):
    ob(id, nom, "mobilier", usage=dict(couchages=1, permanent=True, literie="90 × 190"))
    bed("C", x, y, Z, -pi / 2, 0.9, 1.90, m, head=False, low=low)
    part("tete", "tête de lit", "mobilier")
    if i:
        rbox("C", "chene", (2.912, y - 0.48, Z), (2.952, y + 0.48, Z + 0.90), 0.004)
        soft("C", "linblanc", (2.893, y, Z + 0.68), (0.035, 0.88, 0.36), 0.015, 0.004, 8)
        solid("C", kx0, y - 0.48, 2.955, y + 0.48, 0, 0.9)
    else:
        soft("C", "linvert", (5.172, y, Z + 0.66), (0.05, 0.92, 0.50), 0.022, 0.006, 8)
        solid("C", 3.23, y - 0.50, 5.20, y + 0.48, 0, 0.6)
ob("combles-ch1-coffre", "Coffre entre les deux lits, sous la pente", "mobilier", usage=vol(0.44, 0.48, 0.44))
with place(1, kx0, 1.55):
    coffre_bas("C", Z, 0.455, 0.50, 0.48)
    part("objets", "livre et verre d’eau", "decoration")
    livre("C", (0.15, -0.30, Z + 0.482), 0.024, 0.135, 0.20, 27, 0.3)
    verre_eau("C", 0.35, -0.36, Z + 0.482)
    part(None)
ob("combles-ch1-penderie", "Armoire toute hauteur de la chambre 1", "mobilier", usage=vol(1.38, 0.53, 2.25))
with place(3, 5.20, 2.985):
    placard("C", Z, 1.385, 0.55, 2.30, 3)
    rect("C", "chene", (0, -0.53, Z + 2.30), (1, 0, 0), (0, 0, 1), 1.385, h_(4.67) - 2.30, lm=0.5)  # bandeau : le conduit de ventilation passe derrière
    poly("C", "chene", (1.385, 0, 0), (0, 1, 0), (0, 0, 1), [(-0.53, Z + 2.30), (0, Z + 2.30), (0, rz_(5.20)), (-0.53, rz_(4.67))], lm=0.5)
ob("combles-ch1-chevets", "Liseuses des deux lits sous la pente", "eclairage")
for y in (1.36, 2.20):
    with place(3, 2.893, y):
        liseuse("C", 0, -0.02, Z + 0.80)
        light("point", (0, -0.17, Z + 0.80), 0.03, 4)
ob("combles-ch1-liseuse", "Liseuse du lit sous la fenêtre", "eclairage")
with place(3, 5.20, 0.82):
    liseuse("C", 0, -0.02, Z + 1.06)
    light("point", (0, -0.17, Z + 1.06), 0.03, 4)
ob("combles-ch1-tapis", "Tapis", "decoration")
rug("C", "teddy", 3.22, 1.66, 4.55, 2.86, Z)
ob("combles-ch1-tableau-est", "Tableau", "decoration")
pic("C", "art3", (4.18, 2.995, Z + 1.52), 0.52, 0.38, "S")
ob("combles-ch1-store-lucarne", "Store occultant de la petite fenêtre", "decoration")
with place(2, LUC[1] + 0.04, iy0):
    store("C", LUC[1] - LUC[0] + 0.08, LUC[3] + 0.05, 0.18, "lin")
ob("combles-ch1-store", "Store occultant", "decoration")
with place(2, PS[0][1] + 0.05, iy0):
    store("C", PS[0][1] - PS[0][0] + 0.10, PS[0][3] + 0.04, 0.24, "lin")

# ---------------------------------------------------------------- chambre 2 : lit 140, accessible des deux côtés
ob("combles-ch2-lit", "Lit 140 de la chambre 2", "mobilier", usage=dict(couchages=2, permanent=True, literie="140 × 190"))
bed("C", 6.55, 1.555, Z, pi, 1.40, 1.90, "linvert", "tartan", head=False)
part("tete", "tête de lit", "mobilier")
soft("C", "linocre", (6.55, 0.575, Z + 0.55), (1.46, 0.05, 0.38), 0.022, 0.006, 10)
solid("C", 5.82, 0.55, 7.28, 2.53, 0, 0.6)
ob("combles-ch2-chevets", "Tables et lampes de chevet", "eclairage")
for a, b in ((5.33, 5.72), (7.33, 7.70)):
    rbox("C", "chene", (a, 0.565, Z + 0.14), (b, 0.88, Z + 0.46), 0.006)
    box("C", "joint", (a + 0.02, 0.8805, Z + 0.295), (b - 0.02, 0.8815, Z + 0.300), skip="SEWTB", lm=0.2)
    solid("C", a, 0.55, b, 0.88, 0, 0.46)
    lampe_poser("C", (a + b) / 2 + (0.05 if a < 6 else -0.05), 0.70, Z + 0.46, 6)
part("objets", "livres et verre d’eau", "decoration")
livre("C", (5.425, 0.765, Z + 0.46), 0.022, 0.13, 0.195, 33, 0.25)
livre("C", (5.425, 0.765, Z + 0.482), 0.016, 0.115, 0.175, 12, 0.05)
verre_eau("C", 7.62, 0.80, Z + 0.46)
part(None)
ob("combles-ch2-coffre", "Commode basse sous la pente", "mobilier", usage=vol(2.36, 0.57, 0.78))
with place(3, kx1, 2.96):
    tete_coffre("C", Z, 2.36, 0.60, 0.80, n=4)
ob("combles-ch2-penderie", "Penderie sous la pente, à l’entrée de la chambre 2", "mobilier", usage=vol(1.27, 0.95, 1.40))
with place(3, 7.87, 4.36):
    penderie_basse(1.275, 7.87, 0.60, 3, True, 1.60)
    solid("C", 0, -0.60, 1.275, 1.18, 0, 1.45)
ob("combles-ch2-tapis", "Tapis", "decoration")
rug("C", "teddy", 5.36, 1.30, 7.72, 2.88, Z)
ob("combles-ch2-tableau", "Tableau", "decoration")
pic("C", "art1", (5.29, 1.85, Z + 1.52), 0.74, 0.52, "E")
ob("combles-ch2-pateres", "Patères", "mobilier")
with place(1, 6.41, 3.13):
    box("C", "chene", (0, -0.022, Z + 1.48), (0.62, 0, Z + 1.58), skip="N")
    for i in range(4):
        x = 0.08 + i * 0.15
        sweep("C", "noir", [(x, -0.02, Z + 1.52), (x, -0.065, Z + 1.51), (x, -0.075, Z + 1.56)], 0.006, 8)
ob("combles-ch2-store", "Store occultant", "decoration")
with place(2, PS[1][1] + 0.05, iy0):
    store("C", PS[1][1] - PS[1][0] + 0.10, PS[1][3] + 0.04, 0.24, "lin")

# ---------------------------------------------------------------- chambre 3 : deux lits de 90
ob("combles-ch3-lit-1", "Lit 90 sous la fenêtre de la chambre 3", "mobilier", usage=dict(couchages=1, permanent=True, literie="90 × 190"))
bed("C", 6.31, 6.015, Z, pi / 2, 0.9, 1.90, "linocre", head=False, low=0.04)
part("tete", "tête de lit", "mobilier")
soft("C", "linocre", (5.362, 6.015, Z + 0.72), (0.05, 0.90, 0.58), 0.022, 0.006, 8)
solid("C", 5.33, 5.53, 7.29, 6.50, 0, 0.6)
ob("combles-ch3-lit-2", "Lit 90 en alcôve, sous la pente", "mobilier", usage=dict(couchages=1, permanent=True, literie="90 × 190"))
bed("C", 7.83, 5.435, Z, pi, 0.9, 1.90, "linvert", head=False, low=0.06)
part("tete", "tête de lit", "mobilier")
soft("C", "linocre", (7.83, 4.477, Z + 0.64), (0.90, 0.05, 0.46), 0.022, 0.006, 8)
solid("C", 7.34, 4.45, 8.32, 6.42, 0, 0.6)
ob("combles-ch3-liseuse-1", "Liseuse du lit sous la fenêtre", "eclairage")
with place(1, 5.335, 5.72):
    liseuse("C", 0, -0.02, Z + 1.18)
    light("point", (0, -0.17, Z + 1.18), 0.03, 4)
ob("combles-ch3-liseuse-2", "Liseuse du lit en alcôve", "eclairage")
with place(2, 7.60, 4.45):
    liseuse("C", 0, -0.02, Z + 1.05)
    light("point", (0, -0.17, Z + 1.05), 0.03, 4)
ob("combles-ch3-coffre", "Coffre à couvercle sous la pente, le long du lit", "mobilier", usage=vol(1.98, 0.66, 0.42))
with place(3, kx1, 6.48):
    coffre_bas("C", Z, 2.00, 0.68, 0.46)
ob("combles-ch3-penderie", "Penderie profonde de la chambre 3, à tirette", "mobilier", usage=vol(0.38, 0.88, 2.30))
with place(0, 4.945, iy1):
    placard("C", Z, 0.385, 0.90, 2.35, 1)
poly("C", "mur", (0, 5.62, 0), (1, 0, 0), (0, 0, 1), [(4.94, Z + 2.35), (5.33, Z + 2.35), (5.33, rz_(5.33)), (XR, ridge), (4.94, rz_(4.94))], grp="toitint")  # au-dessus : départ des conduits vers la souche
rect("C", "mur", (5.33, 5.62, Z + 2.35), (0, 1, 0), (0, 0, 1), 0.88, h_(5.33) - 2.35, grp="toitint")
ob("combles-ch3-objets", "Livres, plante et vase", "decoration")
with place(3, kx1, 6.48):
    livres("C", 0.86, 1.42, -0.30, Z + 0.462, 17)
ph("C", "potted_plant_04", (8.72, 6.20, Z + 0.462), 0, 0.7)
ph("C", "ceramic_vase_02", (8.70, 4.72, Z + 0.462), 0, 0.5)
ob("combles-ch3-tapis", "Tapis", "decoration")
rug("C", "tartan", 5.80, 4.98, 7.20, 5.50, Z)
ob("combles-ch3-store", "Store occultant", "decoration")
with place(0, PN[0][0] - 0.05, iy1):
    store("C", PN[0][1] - PN[0][0] + 0.10, PN[0][3] + 0.04, 0.22, "lin")

# ---------------------------------------------------------------- salle d'eau
ob("combles-salle-eau", "Douche 90 × 90 des combles", "sanitaire", usage=dict(douche=1))
with place(0, DX0, BY1):  # entrée par l'ouest ; vitre pleine côté lavabo
    douche("C", Z, BX1 - DX0, BY1 - DY0, [(0, DY0 - BY1, BX1 - DX0, DY0 - BY1), (0, -0.34, 0, 0)], 0.45, hv=1.90, hh=2.04)
ob("combles-salle-eau-wc", "WC des combles", "sanitaire", usage=dict(wc=1))
with place(0, 3.50, BY1):
    wc_mural("C", Z, 0.88)
ob("combles-salle-eau-vasque", "Meuble vasque 62", "sanitaire", usage=dict(vasque=1, **vol(0.62, 0.40, 0.46)))
with place(3, BX1, 5.56):
    vasque("C", Z, 0.62, 1, 0.42, miroir=(1.18, 1.92), puissance=11)
ob("combles-salle-eau-seche-serviettes", "Échelle porte-serviettes", "equipement")
with place(1, BX0, 5.02):
    porte_serviettes("C", Z, 0.44, 0.30, 9)
ob("combles-salle-eau-etageres", "Tablette au-dessus du WC", "mobilier", usage=vol(0.86, 0.17, 0.25))
with place(0, 3.07, BY1):
    etageres("C", Z, 0.86, 0.17, (1.36,), montants=False)
    linge_plie("C", 0.22, -0.09, Z + 1.382, 2, 2, 0.26)
ob("combles-spot-douche", "Spot étanche de la douche", "eclairage")
spot("C", 4.32, 6.02, ZD, 9)

# ---------------------------------------------------------------- éclairage et régulation
for i, (x, y, p) in enumerate(((4.20, 2.20, 17), (5.00, 3.52, 13), (5.00, 4.42, 13), (3.30, 4.10, 11), (5.62, 2.70, 14), (6.20, 5.25, 17), (6.83, 3.70, 10), (3.60, 5.42, 14), (1.95, 5.05, 7))):
    ob(f"combles-luminaire-faitage-{i + 1}", f"Luminaire {i + 1} des combles", "eclairage")
    z = rz_(x) - (0.0 if abs(x - XR) > 0.08 else VB if TY0 < y < 4.84 else 0.16)
    light("point", (x, y, z - 0.14), 0.06, p)
    lathe("CT", "lampe", [(0.0001, -0.09), (0.045, -0.075), (0.062, -0.045), (0.045, -0.012), (0.0001, 0.03)], (x, y, z), 18)
ob("combles-balisage", "Balisage de nuit du palier", "eclairage")
with place(0, 3.40, 4.84):
    balise("C", Z)
ob("combles-thermostats", "Thermostats d’ambiance, un par chambre", "equipement")
for k, x, y in ((0, 3.82, 2.995), (1, 6.41, 3.86), (2, 5.97, 4.93)):
    with mural("C", k, x, y, 1.45):
        thermostat("C", Z)
appareillage("C", [
    ("i", 0, 2.87, 2.995, 1.12, 1), ("i", 0, 3.56, 4.84, 1.10, 1), ("i", 0, 4.46, 4.84, 1.10, 1), ("i", 0, 5.86, 4.84, 1.10, 1), ("i", 1, 6.41, 3.95, 1.10, 1), ("i", 2, 5.84, 4.93, 1.10, 1),
    ("u", 3, 5.20, 1.36, 1.05, 1), ("u", 2, 2.78, iy0, 0.72, 1), ("u", 0, 2.66, 2.995, 0.72, 1), ("u", 2, 5.52, iy0, 0.98, 1), ("u", 2, 7.40, iy0, 0.98, 1),
    ("u", 1, 5.33, 6.24, 1.14, 1, 0, True), ("u", 2, 8.08, 4.45, 0.98, 1), ("p", 0, 4.02, 2.995, 0.30, 1), ("p", 1, 5.29, 2.80, 0.30, 1), ("p", 2, 6.95, 4.93, 0.30, 1), ("p", 0, 3.20, 4.84, 0.30, 1), ("p", 2, 4.62, 4.93, 1.10, 1), ("p", 3, 2.96, 5.66, 0.40, 1),
])
ob("combles-wifi", "Point d’accès Wi-Fi des combles", "equipement")
with place(0, 4.58, 4.84):
    point_wifi("C", (0, 0, Z + 2.18), True)
ob("combles-ventilation", "Bouches de ventilation", "equipement")
bouche_vmc("C", 4.66, 5.84, ZD)  # extraction de la salle d'eau
for k, x, y, z, l in ((3, 4.67, 2.29, 2.40, 0.24), (1, 5.29, 2.72, 2.38, 0.24), (1, 4.94, 5.27, 2.38, 0.24)):  # soufflage des trois chambres
    with place(k, x, y):
        grille_air("C", 0, Z + z, l, 0.10)
for i, (x, y) in enumerate(((4.05, 4.45), (4.30, 1.85), (6.45, 2.72), (6.55, 5.22))):
    ob(f"combles-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("C", x, y, rz_(x) - 0.01)
plinthes("C")
