"""Combles, logement 2 : trois chambres (2 + 2 + 1 couchages permanents), salle d'eau, palier et rangement bas.

L'escalier arrive au milieu, dans la trémie existante, parallèle aux façades. Tout ce qui se fait debout est au centre, sous plus de 1,80 m
(x de 3,02 à 6,98) ; les lits, les penderies basses, la ventilation et les valises occupent les pentes. Même logique dans la salle d'eau :
on s'assoit sous la pente, on se lave au milieu, on se douche sous le faîtage. Les conduits montent à la souche par une gaine droite, derrière la douche.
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
for q, id, nom, sud in ((LUC, "combles-lucarne", "Petite fenêtre existante du pignon", True), (PS[0], "combles-fenetre-pignon-se", "Fenêtre proposée, chambre 2", True),
                        (PN[0], "combles-fenetre-pignon-ne", "Fenêtre proposée, chambre 3", False)):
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

# conduits de ventilation : une gaine droite sous la souche existante, dans l'angle de la douche, puis une fausse poutre sous la panne faîtière, au-dessus de la douche et du palier
VX, VB = 0.27, 0.27
BX0, BY0, BX1, BY1 = PAR_ID["combles-salle-eau"]["rects"][0]
GX, GY = 5.00, 6.08  # angle de la gaine droite
ob("combles-coffrage-ventilation", "Coffrages des conduits de ventilation : gaine droite sous la souche, fausse poutre au-dessus de la douche et du palier", "equipement")
box("C", "chenefonce", (XR - VX, TY0, ridge - VB), (XR + VX, 4.84, ridge - 0.05), skip="TNS", grp="toitint")
box("C", "mur", (XR - VX, BY0, ridge - VB), (BX1, GY, ridge - 0.05), skip="TNS", grp="toitint")
poly("C", "calcaire", (0, GY, 0), (1, 0, 0), (0, 0, 1), [(GX, Z), (BX1, Z), (BX1, rz_(BX1)), (GX, rz_(GX))])
rect("C", "calcaire", (GX, BY1, Z), (0, -1, 0), (0, 0, 1), BY1 - GY, h_(GX))
solids.append([GX, GY, BX1, BY1, Z, ridge])

# ---------------------------------------------------------------- portes
ob("combles-porte-chambre1", "Porte de la chambre 1, à dessus incliné", "porte")
porte_rampant("c1", *CLO["combles-cage-sud"]["passages"][0][:2], 3.04, CLO["combles-cage-sud"]["passages"][0][2], 88)
ob("combles-porte-chambre2", "Porte de la chambre 2", "porte")
door("C", "c2", "y", 4.07, 4.79, 6.365, Z, HP, 1, 88)
ob("combles-porte-chambre3", "Porte de la chambre 3", "porte")
door("C", "c3", "x", *CLO["combles-cloison-salle-eau"]["passages"][1][:2], 4.885, Z, HP, 0, 86)
ob("combles-porte-salle-eau", "Porte de la salle d’eau", "porte")
door("C", "c4", "x", *CLO["combles-cloison-salle-eau"]["passages"][0][:2], 4.885, Z, HP, 0, 86, open0=False)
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
for x, y, e in ((1.45, 6.295, 0.68), (1.45, 6.425, 0.68), (1.64, 6.295, 0.53), (1.64, 6.425, 0.53)):  # quatre conduits rejoignent le coffre bas de la salle d'eau, puis redescendent dans le faux plafond du 2e
    sweep("C", "isolant", [(x, y, Z + 0.40), (x, y, Z + e - 0.05), (x + 0.05, y, Z + e), (2.27, y, Z + e)], 0.060, 12)
ob("combles-bagagerie", "Valises et couettes de réserve", "mobilier", usage=vol(1.10, 1.75, 1.05))
for x, y, m, l, h in ((1.32, 3.30, "bleu", 0.44, 0.64), (1.32, 3.63, "laquev", 0.46, 0.70), (1.34, 3.96, "rouge", 0.40, 0.55), (1.80, 3.36, "joint", 0.34, 0.60), (1.80, 3.68, "jaune", 0.34, 0.52), (1.36, 4.32, "noir", 0.48, 0.68)):
    valise("C", x, y, Z, m, l, 0.25, h)
for x, y in ((1.42, 4.92), (1.42, 5.05)):
    soft("C", "linblanc", (x, 4.95, Z + (0.12 if y < 5 else 0.33)), (0.80, 0.50, 0.20), 0.07, 0.02, 8)

# ---------------------------------------------------------------- chambre 1 : lits superposés à l'est, rangement sous la pente à l'ouest, le milieu libre
ob("combles-ch1-lits-superposes", "Lits superposés 90 × 190, contre la cloison", "mobilier", usage=dict(couchages=2, permanent=True, literie="superposés, 2 × 90 × 190"))
with place(3, 5.20, 2.985):  # 45 cm restent libres devant la petite fenêtre
    superposes("C", Z, tete="O", echelle="E", zhaut=1.30)
XR1 = 2.34  # façade du rangement : 1,50 m sous la pente
ob("combles-ch1-rangement", "Grand rangement sous la pente : penderie basse, étagères et valises", "mobilier", usage=vol(2.44, 1.30, 1.10))
with place(1, XR1, iy0):
    penderie_basse(2.445, XR1, 0.0, 4, False, 1.40)
solids.append([kx0, iy0, XR1, TY0 - 0.09, Z, Z + 1.45])
ob("combles-ch1-tapis", "Tapis", "decoration")
rug("C", "teddy", 2.62, 0.95, 3.98, 2.55, Z)
ob("combles-ch1-tableau-est", "Tableau", "decoration")
pic("C", "art3", (3.30, iy0, Z + 1.36), 0.62, 0.44, "N")
ob("combles-ch1-store-lucarne", "Store occultant de la petite fenêtre", "decoration")
with place(2, LUC[1] + 0.04, iy0):
    store("C", LUC[1] - LUC[0] + 0.08, LUC[3] + 0.23, 0.18, "lin")  # replié au-dessus de la vitre

# ---------------------------------------------------------------- chambre 2 : lit 140, accessible des deux côtés
ob("combles-ch2-lit", "Lit 140 de la chambre 2", "mobilier", usage=dict(couchages=2, permanent=True, literie="140 × 190"))
bed("C", 6.55, 1.555, Z, pi, 1.40, 1.90, "linvert", "sofa", head=False)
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
with place(2, PS[0][1] + 0.05, iy0):
    store("C", PS[0][1] - PS[0][0] + 0.10, PS[0][3] + 0.07, 0.10, "lin")  # le toit est juste au-dessus : store fin, qui ne couvre que le châssis

# ---------------------------------------------------------------- chambre 3 : le lit dans l'alcôve basse, sous la pente ; toute la partie haute reste libre, devant la fenêtre
ob("combles-ch3-lit-1", "Lit 90 dans l’alcôve de la chambre 3, sous la pente", "mobilier", usage=dict(couchages=1, permanent=True, literie="90 × 190"))
bed("C", 7.87, 5.49, Z, pi, 0.9, 1.90, "linocre", head=False, low=0.04)
part("tete", "tête de lit", "mobilier")
soft("C", "linocre", (7.87, 4.478, Z + 0.66), (0.90, 0.05, 0.50), 0.022, 0.006, 8)
solid("C", 7.39, 4.45, 8.36, 6.48, 0, 0.6)
ob("combles-ch3-liseuse-1", "Liseuse du lit de la chambre 3", "eclairage")
with place(2, 7.62, 4.45):
    liseuse("C", 0, -0.02, Z + 1.08)
    light("point", (0, -0.17, Z + 1.08), 0.03, 4)
ob("combles-ch3-coffre", "Coffre à couvercle sous la pente, à côté du lit : il sert de tablette", "mobilier", usage=vol(1.98, 0.66, 0.42))
with place(3, kx1, 6.48):
    coffre_bas("C", Z, 2.00, 0.68, 0.46)
ob("combles-ch3-penderie", "Penderie profonde de la chambre 3, à tirette", "mobilier", usage=vol(0.38, 0.88, 2.20))
with place(0, BX1 + 0.095, iy1):
    placard("C", Z, 0.385, 0.90, 2.25, 1)
_a, _b = BX1 + 0.09, BX1 + 0.48
poly("C", "mur", (0, 5.62, 0), (1, 0, 0), (0, 0, 1), [(_a, Z + 2.25), (_b, Z + 2.25), (_b, rz_(_b)), (_a, rz_(_a))], grp="toitint")  # bandeau jusqu'au rampant
rect("C", "mur", (_b, 5.62, Z + 2.25), (0, 1, 0), (0, 0, 1), 0.88, h_(_b) - 2.25, grp="toitint")
ob("combles-ch3-objets", "Livres, plante et vase", "decoration")
with place(3, kx1, 6.48):
    livres("C", 0.86, 1.42, -0.30, Z + 0.462, 17)
ph("C", "potted_plant_04", (8.72, 6.20, Z + 0.462), 0, 0.7)
ph("C", "ceramic_vase_02", (8.70, 4.72, Z + 0.462), 0, 0.5)
ob("combles-ch3-tapis", "Tapis", "decoration")
rug("C", "tartan", 6.02, 5.20, 7.28, 6.06, Z)
ob("combles-ch3-store", "Store occultant", "decoration")
with place(0, PN[0][0] - 0.05, iy1):
    store("C", PN[0][1] - PN[0][0] + 0.10, PN[0][3] + 0.14, 0.17, "lin")  # replié au-dessus de la vitre

# ---------------------------------------------------------------- salle d'eau : WC sous la pente, vasque au milieu, douche sous le faîtage
XD, YV = 4.35, 6.04  # vitre de la douche ; devant du meuble vasque et du coffre bas
ob("combles-salle-eau", "Douche à l’italienne 115 × 100 et son banc de pierre, sous le faîtage", "sanitaire", usage=dict(douche=1))
with place(3, BX1, GY):  # entrée par l'ouest, 60 cm ; une seule vitre
    douche("C", Z, GY - BY0, BX1 - XD, [(GY - BY1, XD - BX1, 0.55, XD - BX1)], 0.42, hv=1.96, hh=2.08)
    part("douche")
    box("C", "calcaire", (GY - BY1, XD - BX1 + 0.013, Z), (0, GX - BX1, Z + 0.43), skip="WSB")  # banc au fond, à côté de la gaine
    box("C", "quartzite", (GY - BY1, XD - BX1 + 0.013, Z + 0.43), (0.012, GX - BX1, Z + 0.45), skip="WS")
    part(None)
ob("combles-salle-eau-wc", "WC des combles, sous la pente", "sanitaire", usage=dict(wc=1))
with place(1, BX0, (BY0 + YV) / 2):
    wc_mural("C", Z, YV - BY0, "mur")
ob("combles-salle-eau-vasque", "Meuble vasque 105", "sanitaire", usage=dict(vasque=1, **vol(1.05, 0.44, 0.46)))
with place(0, 3.235, BY1):
    vasque("C", Z, 1.05, 1, BY1 - YV, miroir=(1.10, 1.80), puissance=13)
ob("combles-salle-eau-etageres", "Coffre bas des arrivées d’eau et des conduits, prolongé par la tablette du meuble vasque", "mobilier", usage=vol(0.80, 0.40, 0.30))
box("C", "mur", (BX0, YV + 0.01, Z), (3.235, BY1, Z + 0.82), skip="NWTB")
box("C", "quartzite", (BX0, YV - 0.01, Z + 0.82), (3.235, BY1, Z + 0.85), skip="NWET")
rect("C", "quartzite", (BX0, YV - 0.01, Z + 0.85), (1, 0, 0), (0, 1, 0), 3.235 - BX0, BY1 - YV + 0.01, off=(0.10 - (3.235 - BX0) / MAT["quartzite"]["scale"], 0.55))  # même plaque que le plan de la vasque
solids.append([BX0, YV, 3.235, BY1, Z, Z + 1.0])
with place(0, 2.75, BY1):
    linge_plie("C", 0, -0.20, Z + 0.851, 2, 3, 0.30)
ob("combles-salle-eau-seche-serviettes", "Échelle porte-serviettes", "equipement")
with place(2, 3.50, BY0):
    porte_serviettes("C", Z, 0.44, 0.40, 9)
ob("combles-spot-douche", "Spot étanche de la douche", "eclairage")
spot("C", 4.86, 5.45, ridge - VB, 11)

# ---------------------------------------------------------------- éclairage et régulation
for i, (x, y, p) in enumerate(((3.45, 1.80, 17), (5.00, 3.52, 13), (5.00, 4.42, 13), (3.30, 4.10, 11), (5.62, 2.70, 14), (6.30, 5.50, 17), (6.83, 3.70, 10), (3.72, 5.42, 15), (1.85, 5.05, 7))):
    ob(f"combles-luminaire-faitage-{i + 1}", f"Luminaire {i + 1} des combles", "eclairage")
    z = rz_(x) - (0.0 if abs(x - XR) > 0.08 else VB if TY0 < y < 4.84 else 0.16)
    light("point", (x, y, z - 0.14), 0.06, p)
    lathe("CT", "lampe", [(max(0.0001, 0.062 * math.sin(t)), -0.03 - 0.06 * math.cos(t)) for t in np.linspace(0, math.pi, 13)], (x, y, z), 24)  # globe opale, à demi pris dans le lambris
ob("combles-balisage", "Balisage de nuit du palier", "eclairage")
with place(0, 3.40, 4.84):
    balise("C", Z)
ob("combles-thermostats", "Thermostats d’ambiance, un par chambre", "equipement")
for k, x, y in ((0, 3.82, 2.995), (1, 6.41, 3.86), (2, 6.52, 4.93)):
    with mural("C", k, x, y, 1.45):
        thermostat("C", Z)
appareillage("C", [
    ("i", 0, 2.87, 2.995, 1.12, 1), ("i", 0, 3.46, 4.84, 1.10, 1), ("i", 0, 4.42, 4.84, 1.10, 1), ("i", 0, 5.36, 4.84, 1.10, 1), ("i", 1, 6.41, 3.95, 1.10, 1), ("i", 2, 6.38, 4.93, 1.10, 1),
    ("p", 2, 2.62, iy0, 0.30, 2), ("u", 2, 5.52, iy0, 0.98, 1), ("u", 2, 7.40, iy0, 0.98, 1),
    ("u", 2, 7.46, 4.45, 0.98, 1), ("p", 2, 8.08, 4.45, 0.30, 2), ("p", 0, 4.02, 2.995, 0.30, 1), ("p", 1, 5.29, 2.80, 0.30, 1), ("p", 2, 6.95, 4.93, 0.30, 1), ("p", 0, 3.20, 4.84, 0.30, 1), ("p", 0, 3.33, 6.50, 0.98, 1, 0.008), ("p", 3, 2.26, 5.66, 0.40, 1),
])
ob("combles-wifi", "Point d’accès Wi-Fi des combles", "equipement")
with place(0, 4.58, 4.84):
    point_wifi("C", (0, 0, Z + 2.18), True)
ob("combles-ventilation", "Bouches de ventilation", "equipement")
bouche_vmc("C", 5.10, 5.88, ridge - VB)  # extraction de la salle d'eau, au point haut
for k, x, y, z, l in ((0, 4.72, 2.995, 2.36, 0.24), (1, 5.29, 2.72, 2.38, 0.24), (1, 5.44, 5.10, 2.28, 0.24)):  # soufflage des trois chambres
    with place(k, x, y):
        grille_air("C", 0, Z + z, l, 0.10)
for i, (x, y) in enumerate(((4.05, 4.45), (3.80, 1.85), (6.45, 2.72), (6.55, 5.40))):
    ob(f"combles-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("C", x, y, rz_(x) - 0.01)
plinthes("C")
