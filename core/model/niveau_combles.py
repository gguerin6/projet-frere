"""Combles, logement 2 : trois chambres (3 + 2 + 2 couchages permanents), salle d'eau, palier de rangement et bagagerie.

Tout ce qui se fait debout est au centre, sous plus de 1,80 m (x de 2,49 à 7,51) ; les lits, les coffres et les bagages occupent les pentes.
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
vol = lambda *d: dict(rangement=True, rangement_m3=round(float(np.prod(d)), 2))


# ---------------------------------------------------------------- murs sous pente
def crete(a: float, b: float) -> list[tuple]:
    """arête haute d'une paroi le long de x, de b vers a"""
    return [(b, rz_(b)), *([(XR, ridge)] if a < XR < b else []), (a, rz_(a))]


def pan(m: str, y: float, a: float, b: float, sens: int, portes: list = (), trous: list = (), z0: float = Z) -> None:
    """paroi verticale le long de x au plan y ; sens -1 regarde le sud, +1 le nord ; portes = (a, b, hauteur) ; trous = (x0, x1, z0, z1)"""
    pts = [(a, z0)]
    for p, q, h in sorted(portes):
        pts += [(p, z0), (p, z0 + h), (q, z0 + h), (q, z0)]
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
    P = [tuple(p) for p in c["passages"]]
    ob(cid, c["nom"], "cloison")
    if x1 - x0 > y1 - y0:
        op = [(a, b, Z, Z + h) for a, b, h in P]
        for y, n, s in ((y0, "S", -1), (y1, "N", 1)):
            for a, b, m in bandes("C", "x", y, x0, x1, n, op):
                pan(m, y, a, b, s, [p for p in P if a - 1e-6 <= p[0] and p[1] <= b + 1e-6])
        for a, b, h in P:
            rect("C", "mur", (a, y0, Z), (0, 1, 0), (0, 0, 1), y1 - y0, h)
            rect("C", "mur", (b, y1, Z), (0, -1, 0), (0, 0, 1), y1 - y0, h)
            rect("C", "mur", (a, y1, Z + h), (1, 0, 0), (0, -1, 0), b - a, y1 - y0)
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
        op = [(a, b, Z, Z + h) for a, b, h in P]
        for x, n in ((x0, "O"), (x1, "E")):
            for a, b, m in bandes("C", "y", x, y0, y1, n, op):
                hs = [(p - a, 0, q - a, h) for p, q, h in P if a - 1e-6 <= p and q <= b + 1e-6]
                if n == "E":
                    rect("C", m, (x, a, Z), (0, 1, 0), (0, 0, 1), b - a, h_(x), hs)
                else:
                    rect("C", m, (x, b, Z), (0, -1, 0), (0, 0, 1), b - a, h_(x), [(b - a - q, 0, b - a - p, h) for p, _, q, h in hs])
        for a, b, h in P:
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
    ob(f"combles-panne-{cote}", f"Panne {cote}", "structure")
    x, zb = XR + s * 1.9, rz_(XR + 1.9)
    box("C", "chenefonce", (x - 0.08, iy0, zb - 0.15), (x + 0.08, iy1, zb + 0.03), skip="TNS", grp="toitint")
ob("combles-panne-faitiere", "Panne faîtière", "structure")
box("C", "chenefonce", (XR - 0.08, iy0, ridge - 0.16), (XR + 0.08, iy1, ridge), skip="TNS", grp="toitint")
# coffrage de bois sous la panne : deux conduits plats, du placard de ventilation aux chambres 1 et 2, au-dessus de l'escalier
VY0, VY1, VX, VB = 2.84, 3.10, 0.27, 0.27
ob("combles-coffrage-ventilation", "Coffrage des conduits de ventilation, sous la panne faîtière", "equipement")
box("C", "chenefonce", (XR - VX, VY1, ridge - VB), (XR + VX, 5.762, ridge - 0.05), skip="TNS", grp="toitint")
box("C", "chenefonce", (TX0, VY0, ridge - 0.41), (TX1, VY1, ridge - 0.05), skip="TWE", grp="toitint")

# ---------------------------------------------------------------- portes
ob("combles-porte-chambre1", "Porte de la chambre 1", "porte")
door("C", "c1", "x", 3.68, 4.40, 4.805, Z, HP, 1, 86)
ob("combles-porte-chambre2", "Porte de la chambre 2", "porte")
door("C", "c2", "x", 5.56, 6.26, 3.435, Z, HP, 0, -80)
ob("combles-porte-chambre3", "Porte de la chambre 3", "porte")
door("C", "c3", "y", 4.86, 5.54, 6.325, Z, HP, 0, -86)
ob("combles-porte-salle-eau", "Porte de la salle d’eau", "porte")
door("C", "c4", "y", 4.95, 5.62, 3.525, Z, HP, 1, -86, open0=False)
ob("combles-trappe-bagagerie", "Portillon de la bagagerie", "porte")
a, b, h = CLO["combles-cloison-salle-eau-sud"]["passages"][0]
with dyn("c5", "C", (a + 0.02, 4.405, Z), -78, False):
    part("vantail", "vantail", "porte")
    rbox("C", "chene", (a + 0.012, 4.385, Z + 0.01), (b - 0.012, 4.425, Z + h - 0.012), 0.003)
    for s in (-1, 1):
        sweep("C", "noir", [(b - 0.07, 4.405 + s * 0.02, Z + 0.70), (b - 0.07, 4.405 + s * 0.05, Z + 0.70), (b - 0.07, 4.405 + s * 0.05, Z + 0.56)], 0.007, 6)
part(None)
solids.append(dict(door="c5", r=[a, 4.36, b, 4.45, Z, Z + h]))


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


ob("combles-garde-corps", "Garde-corps de la trémie", "garde-corps")
garde((TX1 + 0.03, 3.48), (TX1 + 0.03, TY1))
solids.append([TX1, 3.40, TX1 + 0.07, TY1 + 0.02, Z, Z + 1.05])
ob("combles-placards-palier", "Placards du palier : linge, ménage et ventilation", "mobilier", usage=vol(1.33, 0.66, 2.1))
YP = 5.75
with place(0, 3.57, iy1):
    p_ = iy1 - YP
    fond("C", 0, 2.71, Z, Z + 2.10, -p_ + 0.0205)
    for i in range(6):
        w = 2.71 / 6
        facade("C", "chene", i * w, i * w + w, Z + 0.06, Z + 2.10, -p_)
        poignee_v("C", i * w + (w - 0.05 if i % 2 == 0 else 0.05), -p_, Z + 0.95, Z + 1.20)
pan("mur", YP + 0.012, 3.57, 6.28, -1, z0=Z + 2.10)
solids.append([3.57, YP, 6.28, iy1, Z, ridge])
ob("combles-vmc", "Ventilation double flux, derrière les portes de droite", "equipement", usage=dict(technique=True))
for i in (3, 4, 5):
    for k in range(6):
        x = 3.57 + (i + 0.5) * 2.71 / 6
        box("C", "joint", (x - 0.12, YP - 0.001, Z + 1.86 + k * 0.028), (x + 0.12, YP, Z + 1.874 + k * 0.028), skip="NTBEW", lm=0.2)
ob("combles-tableau-palier", "Tableau du palier", "decoration")
pic("C", "art2", (6.28, 4.25, Z + 1.50), 0.60, 0.42, "W")

# ---------------------------------------------------------------- chambre 1 : lit 160 + lit 90
ob("combles-ch1-lit", "Lit 160 de la chambre 1", "mobilier", usage=dict(couchages=2, permanent=True, literie="160 × 200"))
bed("C", 2.43, 1.97, Z, pi / 2, 1.6, 2.0, "linblanc", head=False)
solid("C", 1.40, 1.14, 3.46, 2.80, 0, 0.6)
ob("combles-ch1-lit-90", "Lit 90 de la chambre 1", "mobilier", usage=dict(couchages=1, permanent=True, literie="90 × 200"))
bed("C", 2.48, 3.88, Z, -pi / 2, 0.9, 1.96, "linocre", head=False, low=0.06)
solid("C", 1.50, 3.40, 3.48, 4.36, 0, 0.6)
ob("combles-ch1-coffre", "Tête de lit-coffre sous la pente", "mobilier", usage=vol(2.20, 0.41, 1.0))
with place(1, kx0, 0.60):  # s'arrête au lit : on passe au nord vers le portillon de la bagagerie
    tete_coffre("C", Z, 2.20, 0.43, 1.02, n=4)
ob("combles-ch1-chevets", "Lampes de chevet", "eclairage")
for y in (0.98, 2.68):
    lampe_poser("C", 1.18, y, Z + 1.042, 6)
ob("combles-ch1-penderie", "Penderies de la chambre 1", "mobilier", usage=dict(rangement=True, rangement_m3=round(1.10 * 0.38 * 2.1 + 0.73 * 0.53 * 2.2, 2)))
part("penderie-1", "penderie", "mobilier")
with place(3, 4.47, 3.30):
    placard("C", Z, 1.10, 0.40, 2.10, 2)
part("penderie-2", "penderie", "mobilier")
with place(0, 4.47, 2.115):
    placard("C", Z, 0.73, 0.55, 2.20, 2)
ob("combles-ch1-bureau", "Bureau sous la petite fenêtre", "mobilier")
rbox("C", "chene", (4.50, 0.56, Z + 0.72), (5.19, 1.00, Z + 0.75), 0.008)
rbox("C", "chene", (4.52, 0.94, Z), (4.56, 0.98, Z + 0.72), 0.004)
rbox("C", "chene", (5.13, 0.94, Z), (5.17, 0.98, Z + 0.72), 0.004)
solid("C", 4.50, 0.56, 5.19, 1.00, 0, 0.8)
ob("combles-ch1-chaise", "Chaise de bureau", "mobilier")
chair("C", 4.82, 1.18, Z, 0, "linocre")
ob("combles-ch1-lampe-bureau", "Lampe de bureau", "eclairage")
ph("C", "desk_lamp_arm_01", (5.05, 0.72, Z + 0.75), pi, 0.55)
ob("combles-ch1-tapis", "Tapis", "decoration")
rug("C", "teddy", 2.05, 1.00, 3.95, 3.10, Z)
ob("combles-ch1-tableau-est", "Tableau", "decoration")
pic("C", "art3", (5.20, 1.02, Z + 1.55), 0.52, 0.38, "W")
ob("combles-ch1-liseuse", "Liseuse du lit 90", "eclairage")
with place(0, 0, 4.36):
    liseuse("C", 3.10, -0.02, Z + 1.05)
light("point", (3.10, 4.18, Z + 1.0), 0.03, 4)
ob("combles-ch1-store-lucarne", "Store occultant de la petite fenêtre", "decoration")
with place(2, LUC[1] + 0.04, iy0):
    store("C", LUC[1] - LUC[0] + 0.08, LUC[3] + 0.05, 0.18, "lin")
ob("combles-ch1-store", "Store occultant", "decoration")
with place(2, PS[0][1] + 0.05, iy0):
    store("C", PS[0][1] - PS[0][0] + 0.10, PS[0][3] + 0.04, 0.24, "lin")

# ---------------------------------------------------------------- chambre 2 : lit 160
ob("combles-ch2-lit", "Lit 160 de la chambre 2", "mobilier", usage=dict(couchages=2, permanent=True, literie="160 × 200"))
bed("C", 7.57, 1.97, Z, -pi / 2, 1.6, 2.0, "linvert", head=False)
solid("C", 6.54, 1.14, 8.60, 2.80, 0, 0.6)
ob("combles-ch2-coffre", "Tête de lit-coffre sous la pente", "mobilier", usage=vol(2.75, 0.41, 1.0))
with place(3, kx1, 3.35):
    tete_coffre("C", Z, 2.75, 0.43, 1.02, n=4)
ob("combles-ch2-chevets", "Lampes de chevet", "eclairage")
for y in (0.98, 2.96):
    lampe_poser("C", 8.82, y, Z + 1.042, 6)
ob("combles-ch2-penderie", "Penderie de la chambre 2", "mobilier", usage=vol(1.20, 0.53, 2.2))
with place(1, 5.29, 0.60):
    placard("C", Z, 1.20, 0.55, 2.20, 2)
ob("combles-ch2-tapis", "Tapis", "decoration")
rug("C", "teddy", 6.02, 1.05, 7.95, 3.12, Z)
ob("combles-ch2-tableau", "Tableau", "decoration")
pic("C", "art1", (5.53, 2.75, Z + 1.55), 0.74, 0.52, "E")
ob("combles-ch2-pateres", "Patères", "mobilier")
with place(0, 6.42, 3.39):
    box("C", "chene", (0, -0.022, Z + 1.48), (0.62, 0, Z + 1.58), skip="N")
    for i in range(4):
        x = 0.08 + i * 0.15
        sweep("C", "noir", [(x, -0.02, Z + 1.52), (x, -0.065, Z + 1.51), (x, -0.075, Z + 1.56)], 0.006, 8)
ob("combles-ch2-store", "Store occultant", "decoration")
with place(2, PS[1][1] + 0.05, iy0):
    store("C", PS[1][1] - PS[1][0] + 0.10, PS[1][3] + 0.04, 0.24, "lin")

# ---------------------------------------------------------------- chambre 3 : lits jumeaux
for i, (y, m) in enumerate(((3.95, "linocre"), (6.02, "linvert"))):
    ob(f"combles-ch3-lit-{i + 1}", f"Lit 90 {'sud' if i == 0 else 'nord'} de la chambre 3", "mobilier", usage=dict(couchages=1, permanent=True, literie="90 × 200"))
    bed("C", 7.42, y, Z, pi / 2, 0.9, 1.98, m, head=False, low=0.04)
    part("tete", "tête de lit", "mobilier")
    soft("C", "linblanc", (6.405, y, Z + 0.72), (0.06, 0.92, 0.62), 0.025, 0.006, 8)
    solid("C", 6.37, y - 0.46, 8.42, y + 0.46, 0, 0.6)
    ob(f"combles-ch3-liseuse-{i + 1}", f"Liseuse et tablette du lit {i + 1}", "eclairage")
    yl = y + (0.30 if i == 0 else -0.30)
    with place(1, 6.37, yl):
        liseuse("C", 0, -0.02, Z + 1.22)
        light("point", (0, -0.17, Z + 1.18), 0.03, 4)
ob("combles-ch3-coffre", "Coffres de bout de lit, à couvercle", "mobilier", usage=vol(1.84, 0.58, 0.50))
for y, L in ((4.405, 0.905), (6.48, 0.925)):
    with place(3, kx1, y):
        coffre_bas("C", Z, L)
ob("combles-ch3-penderie", "Penderie sous la pente, entre les lits", "mobilier", usage=vol(1.14, 0.58, 1.27))
with place(3, kx1, 5.55):
    L, p_, ha, hf = 1.14, 0.60, h_(kx1), h_(kx1 - 0.58)
    fond("C", 0, L, Z, Z + hf - 0.012, -p_ + 0.0205)
    for i in range(2):
        facade("C", "chene", i * L / 2, i * L / 2 + L / 2, Z + 0.06, Z + h_(kx1 - p_) - 0.004, -p_)
        poignee_v("C", L / 2 + (0.05 if i else -0.05), -p_, Z + 0.70, Z + 0.95)
    poly("C", "chene", (0, 0, 0), (0, -1, 0), (0, 0, 1), [(0, Z), (p_ - 0.021, Z), (p_ - 0.021, Z + hf), (0, Z + ha)], lm=0.7)
    poly("C", "chene", (L, 0, 0), (0, 1, 0), (0, 0, 1), [(-p_ + 0.021, Z), (0, Z), (0, Z + ha), (-p_ + 0.021, Z + hf)], lm=0.7)
    solid("C", 0, -p_, L, 0, 0, 1.40)
ob("combles-ch3-objets", "Livres, plante et vase", "decoration")
with place(3, kx1, 4.405):
    livres("C", 0.08, 0.62, -0.24, Z + 0.552, 17)
ph("C", "potted_plant_04", (8.84, 6.28, Z + 0.552), 0, 0.8)
ph("C", "ceramic_vase_02", (8.86, 3.62, Z + 0.552), 0, 0.55)
ob("combles-ch3-tapis", "Tapis", "decoration")
rug("C", "tartan", 6.75, 4.55, 7.80, 5.42, Z)
ob("combles-ch3-store", "Store occultant", "decoration")
with place(0, PN[0][0] - 0.05, iy1):
    store("C", PN[0][1] - PN[0][0] + 0.10, PN[0][3] + 0.04, 0.22, "lin")

# ---------------------------------------------------------------- salle d'eau
ob("combles-salle-eau", "Douche 100 × 88 des combles", "sanitaire", usage=dict(douche=1))
with place(0, 2.48, iy1):
    douche("C", Z, 1.00, 0.88, [(0, -0.88, 0, 0), (0, -0.88, 0.38, -0.88)], 0.80, hv=1.72, hh=1.98)
ob("combles-salle-eau-wc", "WC des combles", "sanitaire", usage=dict(wc=1))
with place(1, 2.10, 5.25):
    wc_mural("C", Z, 0.70)
ob("combles-salle-eau-vasque", "Meuble vasque 80", "sanitaire", usage=dict(vasque=1, **vol(0.80, 0.42, 0.46)))
with place(2, 3.46, 4.45):
    vasque("C", Z, 0.80, 1, 0.44, miroir=(1.18, 1.78), puissance=11)
ob("combles-salle-eau-seche-serviettes", "Échelle porte-serviettes", "equipement")
with place(1, 2.10, 4.50):
    porte_serviettes("C", Z, 0.36, 0.35, 9)
ob("combles-salle-eau-etageres", "Étagères sous la pente", "mobilier", usage=vol(0.80, 0.34, 1.2))
with place(1, 2.10, 5.66):
    etageres("C", Z, 0.80, 0.34, (0.10, 0.50, 0.90, 1.25), montants=False)
    linge_plie("C", 0.22, -0.17, Z + 0.522, 2)
    linge_plie("C", 0.58, -0.17, Z + 0.522, 9)
    rbox("C", "teddy", (0.08, -0.30, Z + 0.122), (0.40, -0.03, Z + 0.36), 0.02)

# ---------------------------------------------------------------- bagagerie
ob("combles-bagagerie", "Bagagerie : valises et couettes de réserve", "mobilier", usage=vol(1.06, 2.05, 1.25))
for x, y, m, l, h in ((1.30, 5.35, "bleu", 0.44, 0.64), (1.30, 5.68, "laquev", 0.46, 0.70), (1.32, 6.00, "rouge", 0.40, 0.55), (1.80, 5.60, "joint", 0.34, 0.60), (1.80, 5.95, "jaune", 0.34, 0.52), (1.35, 6.30, "noir", 0.48, 0.68)):
    valise("C", x, y, Z, m, l, 0.25, h)
box("C", "chene", (kx0, 5.15, Z + 0.86), (2.01, iy1, Z + 0.885), skip="NEW")
for y in (5.42, 5.95):
    soft("C", "linblanc", (1.45, y, Z + 0.99), (0.80, 0.44, 0.20), 0.07, 0.02, 8)

# ---------------------------------------------------------------- éclairage et régulation
for i, (x, y, p) in enumerate(((4.85, 1.25, 15), (5.00, 3.20, 16), (5.00, 5.30, 18), (4.02, 3.85, 14), (6.20, 2.40, 17), (6.95, 5.02, 20), (7.70, 5.02, 14), (3.18, 5.15, 18), (1.62, 5.00, 8))):
    ob(f"combles-luminaire-faitage-{i + 1}", f"Luminaire {i + 1} des combles", "eclairage")
    z = rz_(x) - (0.0 if abs(x - XR) > 0.08 else VB if VY1 < y < 5.76 else 0.16)
    light("point", (x, y, z - 0.14), 0.06, p)
    lathe("CT", "lampe", [(0.0001, -0.09), (0.045, -0.075), (0.062, -0.045), (0.045, -0.012), (0.0001, 0.03)], (x, y, z), 18)
ob("combles-balisage", "Balisage de nuit du palier", "eclairage")
with place(3, 6.28, 5.67):
    balise("C", Z)
ob("combles-thermostats", "Thermostats d’ambiance, un par chambre", "equipement")
for k, x, y in ((1, 6.37, 4.62), (0, 6.38, 3.39), (1, 3.57, 4.55)):
    with mural("C", k, x, y, 1.45):
        thermostat("C", Z)
appareillage("C", [
    ("i", 1, 3.57, 4.55, 1.10, 1), ("i", 3, 6.28, 5.67, 1.10, 1), ("i", 1, 6.37, 5.64, 1.10, 1), ("i", 0, 6.38, 3.39, 1.10, 1), ("i", 3, 3.48, 4.80, 1.10, 1),
    ("u", 0, 3.30, 4.36, 0.85, 1), ("u", 1, kx0 + 0.43, 1.02, 0.90, 1, 0, True), ("u", 1, kx0 + 0.43, 2.70, 0.90, 1, 0, True), ("u", 3, kx1 - 0.43, 1.02, 0.90, 1, 0, True), ("u", 3, kx1 - 0.43, 2.92, 0.90, 1, 0, True),
    ("u", 1, 6.37, 4.60, 0.75, 1), ("u", 1, 6.37, 6.36, 1.14, 1), ("u", 2, 5.02, 0.55, 0.86, 1), ("p", 3, 6.28, 4.20, 0.30, 1), ("p", 0, 6.90, 3.39, 0.30, 1), ("p", 2, 2.54, 4.45, 1.10, 1),
])
ob("combles-wifi", "Point d’accès Wi-Fi des combles", "equipement")
with place(0, 5.30, YP + 0.012):
    point_wifi("C", (0, 0, Z + 2.38), True)
ob("combles-ventilation", "Bouches de ventilation", "equipement")
for k, x, y, z, l in ((3, 3.48, 5.80, 1.98, 0.20), (3, 4.47, 2.97, 2.38, 0.24), (1, 5.53, 2.97, 2.38, 0.24), (1, 6.37, 5.92, 2.05, 0.30)):  # extraction de la salle d'eau, soufflage des trois chambres
    with place(k, x, y):
        grille_air("C", 0, Z + z, l)
for i, (x, y) in enumerate(((5.55, 5.10), (3.75, 2.75), (6.15, 1.60), (7.05, 4.95))):
    ob(f"combles-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("C", x, y, rz_(x) - 0.01)
plinthes("C")
