"""2e étage, logement 2 : une grande pièce de vie ouverte (cuisine, repas, salon), une petite entrée au nord, une salle de bains avec baignoire et buanderie, un WC.

Les pièces d'eau tiennent derrière l'escalier, au milieu de la façade nord : la salle de bains y gagne une fenêtre, le salon récupère l'angle nord-ouest.
L'escalier n'a ni mur ni claire-voie côté pièce de vie : un limon, une rambarde de 1 m, des placards dessous. Côté salle de bains, le lave-linge
et le sèche-linge se glissent sous ses marches hautes.
"""
from equipements import *
from gros_oeuvre import *

_hasard = random.getstate()  # rendu à la fin du fichier
Z, H = zB, cB - zB
HE = 2.40
vol = lambda *d: dict(rangement=True, rangement_m3=round(float(np.prod(d)), 2))
ESC = BAT["plan"]["escalier"]
SX, SY0, SY1 = ESC["depart_x"], ESC["y0"], ESC["y1"]
NH, GI = ESC["hauteurs"], ESC["giron"]
RH = (zC - zB) / NH
RUN = (NH - 1) * GI
TX0, TY0, TX1, TY1 = ESC["tremie"]
RAMB = ESC["rambarde"]
YP = SY0 - 0.040  # façades des placards sous l'escalier, juste devant le limon
sous = lambda x: max(0.0, (SX - x - 0.21) * (zC - 0.27 - zB) / (RUN - 0.21))  # hauteur libre sous le limon, au-dessus du sol du 2e

# ---------------------------------------------------------------- gros œuvre et menuiseries
coque("B", S=S2, N=N2, E=E2)
for c in CLO:
    if zone_de(c) == "B":
        cloison(c, "chene" if c == "n2-cage-escalier-ouest" else "mur")  # au bout de l'escalier, le chêne tourne sur le chant : un panneau, pas une peau
sols("B")
plafonds("B")
F("B", "n2-sol-parquet", ix0, 0.2, ix1, iy1)
for k, (a, b, c, d) in enumerate(S2):
    ob(f"n2-fenetre-sud-{k + 1}", f"Fenêtre sud {k + 1}", "fenetre")
    windowfix("B", "S", a, b, c, d, 0.30)
    box("B", "chene", (a + 0.001, 0.32, c - 0.03), (b - 0.001, t + 0.05, c + 0.006), skip="S")
ob("n2-rideaux-1", "Store occultant du salon", "decoration")
with place(2, S2[0][1] + 0.06, t):
    store("B", S2[0][1] - S2[0][0] + 0.12, cB - 0.01, 0.38, "lin")  # replié au-dessus de la vitre
ob("n2-rideaux-3", "Store de la cuisine", "decoration")
with place(2, S2[2][1] + 0.06, t):
    store("B", S2[2][1] - S2[2][0] + 0.12, cB - 0.01, 0.38, "linblanc")
a, b, c, d = N2[0]
ob("n2-fenetre-nord", "Fenêtre nord", "fenetre")
windowfix("B", "N", a, b, c, d, DP - 0.25, depoli=True)  # verre dépoli : elle éclaire la salle de bains, au-dessus de la baignoire
box("B", "quartzite", (a + 0.001, iy1 - 0.02, c - 0.03), (b - 0.001, DP - 0.27, c + 0.006), skip="N")
a, b, c, d = E2[0]
ob("n2-fenetre-est", "Fenêtre est", "fenetre")
windowfix("B", "W", a, b, c, d, W - 0.25)
box("B", "chene", (ix1 - 0.02, a + 0.001, c - 0.03), (W - 0.27, b - 0.001, c + 0.006), skip="E")
a, b, c, d = N2[1]
m = a + 1.0
ob("n2-porte-entree", "Porte d’entrée du logement 2", "porte")
with place(0, a, DP - 0.25):
    porte_entree("B", "eb", 1.0, d - c, Z, 1, depoli=True)  # verre dépoli, comme le châssis fixe à côté : de la rue, on ne voit pas l'intérieur
ob("n2-baie-nord-fixe", "Châssis fixe de la baie nord", "fenetre")
windowfix("B", "N", m, b, c, d, DP - 0.25, depoli=True, fixe=True)
solids.append([m, DP - 0.30, b, DP - 0.20, c, d])
ob("n2-seuil-entree", "Seuil de l’entrée nord", "sol")
box("B", "calcaire", (a, iy1, c - 0.01), (b, DP + 0.012, c + 0.008), skip="BWE")
F("B", "n2-seuil-entree", a, iy1 - 0.05, m, DP + 0.05)
ob("n2-porte-salle-bain", "Porte de la salle de bains", "porte")
door("B", "b1", "y", 4.12, 4.83, 5.815, Z, 2.04, 0, 86, verrou=-1)  # ouverte, elle se range le long du mur de l'escalier
ob("n2-porte-wc", "Porte du WC", "porte")
door("B", "b3", "x", 5.93, 6.59, 5.005, Z, 2.04, 0, -86, open0=False, verrou=1)

# ---------------------------------------------------------------- escalier, dans la trémie existante
ob("n2-escalier", "Escalier vers les combles, 16 hauteurs de 18,25 cm", "escalier")
with place(1, SX, SY0):  # local : largeur le long de x, montée vers +y ; dans la maison, on monte vers l'ouest
    w = SY1 - SY0
    for i in range(1, NH + 1):
        y, zt = (i - 1) * GI, Z + i * RH
        if i < NH:
            rbox("B", "chene", (0.012, y - 0.020, zt - 0.045), (w - 0.012, y + GI + 0.012, zt), 0.006)
            box("B", "laque", (0.014, y, zt - RH), (w - 0.014, y + 0.014, zt - 0.045), skip="TBEW", lm=0.6)
        else:  # dernière contremarche, sous la rive du parquet des combles
            rbox("B", "chene", (0.001, y - 0.020, zt - 0.045), (w - 0.001, y + 0.05, zt + 0.001), 0.006)
            box("B", "laque", (0.014, y - 0.001, zt - RH), (w - 0.014, y + 0.013, zt - 0.045), skip="TBEW", lm=0.6)
    for x in (0, w - 0.012):
        pts = [(-0.05, Z), (0.21, Z), (RUN, zC - 0.27), (RUN, zC), (RUN - 0.07, zC), (-0.05, Z + 0.20)]
        poly("B", "noir", (x + 0.012, 0, 0), (0, 1, 0), (0, 0, 1), pts, lm=0.6)
        poly("B", "noir", (x, 0, 0), (0, -1, 0), (0, 0, 1), [(-p, q) for p, q in pts][::-1], lm=0.6)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            A, B_, e = V((x, p[0], p[1])), V((x, q[0], q[1])), V((0.012, 0, 0))
            L = (B_ - A).length
            patches.append(dict(zone="B", mat="noir", P=[tuple(A), tuple(A + e), tuple(B_ + e), tuple(B_)], T=[(0, 2, 1), (0, 3, 2)], uv=[(0, 0)] * 4, l=[(0, 0), (0.012, 0), (0.012, L), (0, L)], w=0.012, h=L, lm=0.5, grp=""))
floors.append([SX - RUN, SY0 - 0.02, SX + 0.05, SY1 + 0.02, zB, zC, "x-"])
ob("n2-escalier-main-courante", "Main courante de l’escalier, côté mur", "garde-corps")
pente = RH / GI
ZF = cB - 0.015  # dessous du cadre de chêne qui borde la trémie : rambarde et façades s'y arrêtent
bouts = lambda n, r, a, b: [r * (0.55, 0.80, 0.95)[i] if a and i < 3 else r * (0.55, 0.80, 0.95)[n - 1 - i] if b and i > n - 4 else r for i in range(n)]  # rayons d'un tube dont les bouts libres sont arrondis


def courante(pts: list, k: float, debut: bool = True, fin_: bool = True) -> list:
    """tracé d'une main courante : angles en courbe, et trois points serrés à chaque bout libre pour l'arrondir (voir bouts)"""
    L = [V(p) for p in coude(pts, k, 7)]
    a, b = (L[1] - L[0]).normalized(), (L[-2] - L[-1]).normalized()
    A = [L[0], L[0] + a * 0.002, L[0] + a * 0.007, L[0] + a * 0.016] if debut else [L[0]]
    B_ = [L[-1] + b * 0.016, L[-1] + b * 0.007, L[-1] + b * 0.002, L[-1]] if fin_ else [L[-1]]
    return [tuple(p) for p in (*A, *L[1:-1], *B_)]


with place(1, SX, SY0):
    x, zb = SY1 - SY0 - 0.035, Z + 0.95
    P_ = courante([(0.868, -0.065, zb), (x, -0.065, zb), (x, 0.02, zb), (x, RUN - 0.05, zC + 0.86)], 0.038, debut=False)  # en bas, elle se couche puis rentre dans le mur : rien n'accroche une manche
    sweep("B", "chene", P_, bouts(len(P_), 0.020, False, True), 14)
    for y, mur in ((0.35, 0.865), (1.25, 0.865), (2.10, 0.865), (2.95, 0.880)):
        zz = Z + 0.95 + y * (zC - zB) / RUN * 0.985
        sweep("B", "noir", [(x, y, zz - 0.02), (x, y, zz - 0.06), (mur, y, zz - 0.07)], 0.007, 6)
# rambarde côté pièce de vie : elle suit la pente, à hauteur normalisée ; en haut, là où l'escalier traverse le plafond, les barreaux s'arrêtent sous celui-ci
ob("n2-escalier-rambarde", "Rambarde de l’escalier, hauteur 1 m, barreaux fins", "garde-corps")
yr, hr, rr = RAMB["plan_y"], RAMB["hauteur"], 0.021
nez = lambda x: Z + RH + (SX + 0.02 - x) * pente  # ligne des nez de marche
lisse = lambda x: nez(x) + hr - rr  # axe de la main courante : son dessus est à la hauteur voulue
limon = lambda x: Z + 0.20 + (SX + 0.05 - x) * (zC - Z - 0.20) / (RUN - 0.02)  # dessus du limon
xd = RAMB["depart_x"]
xh = SX + 0.02 - (ZF - Z - RH - hr - 0.004) / pente  # la main courante finit au ras du cadre de la trémie
P_ = courante([(xd + 0.125, yr, lisse(xd + 0.01)), (xd + 0.01, yr, lisse(xd + 0.01)), (xh, yr, lisse(xh))], 0.042)  # en bas, elle passe à l'horizontale au-dessus du poteau et se termine arrondie
sweep("B", "chene", P_, bouts(len(P_), rr, True, True), 16)
cylindre("B", "noir", (xh, yr, ZF - 0.034), (xh, yr, ZF), 0.013, 14)
sweep("B", "noir", [(xd, yr, Z), (xd, yr, lisse(xd) - 0.010)], 0.014, 12)
box("B", "noir", (xd - 0.045, yr - 0.030, Z), (xd + 0.045, yr + 0.030, Z + 0.006), skip="B", lm=0.4)
x, pas = xd - GI / 2, GI / 2  # deux barreaux par marche : 10,9 cm d'axe en axe
while limon(x) < ZF - 0.02:
    haut_ = lisse(x) - 0.012 if x > xh + 0.01 else ZF  # au-delà de la main courante, les barreaux meurent dans le cadre de chêne, pas dans le plâtre
    sweep("B", "noir", [(x, yr, max(Z, limon(x) - 0.05)), (x, yr, haut_)], 0.0065, 8)
    x -= pas
sweep("B", "noir", [(xd, yr, limon(xd) - 0.03), (x + pas, yr, limon(x + pas) - 0.03)], 0.009, 8)  # lisse basse, fixée au limon
solids.append([TX0, YP, xd + 0.02, yr + 0.02, Z, cB])
ob("n2-tremie", "Habillage de la trémie existante", "escalier")
for o, U, L, h in (((TX1, TY0, cB), (-1, 0, 0), TX1 - TX0, zC - cB), ((TX0, TY1, cB), (1, 0, 0), TX1 - TX0, zC - cB), ((TX1, TY1, cB), (0, -1, 0), TY1 - TY0, zC - cB), ((TX0, TY0, cB), (0, 1, 0), TY1 - TY0, zC - RH - cB)):
    rect("B", "chene", o, U, (0, 0, 1), L, h)
# cadre en applique sous le plafond, comme un chambranle : il habille l'arête de la trémie et reçoit les barreaux
box("B", "chene", (TX0, TY0 - 0.060, ZF), (TX1 + 0.060, TY0, cB), skip="T", lm=0.6)
box("B", "chene", (TX1, TY0, ZF), (TX1 + 0.060, TY1, cB), skip="TSN", lm=0.6)


def biais(m: str, a: float, b: float, z0: float, za: float, zb: float, y: float, ep: float = 0.02) -> None:
    """façade à dessus incliné, sous l'escalier : de x = a à b, haute de za côté a et zb côté b, au nu y, tournée vers le sud"""
    a, b, z0, za, zb = a + 0.0015, b - 0.0015, z0 + 0.0015, za - 0.0015, zb - 0.0015
    poly("B", m, (0, y, 0), (1, 0, 0), (0, 0, 1), [(a, z0), (b, z0), (b, zb), (a, za)], lm=0.8, rot=False)  # fil vertical, même quand le panneau est plus large que haut
    U = V((b - a, 0, zb - za))
    rect("B", m, (a, y, za), tuple(U), (0, 1, 0), U.length, ep, lm=0.4)
    rect("B", m, (a, y + ep, z0), (0, -1, 0), (0, 0, 1), ep, za - z0, lm=0.4)
    rect("B", m, (b, y, z0), (0, 1, 0), (0, 0, 1), ep, zb - z0, lm=0.4)


ob("n2-placard-escalier-2", "Placards sous l’escalier, côté repas : épicerie, vaisselle, jeux", "mobilier", usage=dict(rangement=True, rangement_m3=1.4))  # adossés à la buanderie : 30 cm de profondeur à gauche, davantage à droite
XP = [3.685, 4.13, 4.575, 5.02, 5.465]
haut = lambda x: min(Z + sous(x) + 0.018, ZF - 0.002)  # les façades recouvrent le bas du limon
ep = SY0 + 0.010 - YP
for i, (a, b) in enumerate(zip(XP, XP[1:])):
    biais("chene", a, b, Z + 0.06, haut(a), haut(b), YP, ep)
    x, zh = (b - 0.05 if i % 2 == 0 else a + 0.05), (0.92 if i < 3 else 0.72)
    poignee_v("B", x, YP, Z + zh, Z + zh + 0.24)
rect("B", "joint", (XP[0], YP + 0.045, Z), (1, 0, 0), (0, 0, 1), XP[-1] - XP[0], 0.06, lm=0.2)
biais("chene", XP[-1], SX - 0.21 - 0.05, Z, haut(XP[-1]), haut(SX - 0.26), YP, ep)  # panneau fixe sous les premières marches

# ---------------------------------------------------------------- salon, ouvert sur le repas : un canapé tourné vers l'écran, au fond ; derrière lui, un coin lecture sous la fenêtre
# pierre, laine écrue et terre cuite : ni les meubles ni les couleurs du salon du 1er
@gen
def fauteuil_bois(zone: str, x: float, y: float, z: float, rz: float, m: str, sc: float = 0.9) -> None:
    """fauteuil bas à structure de bois et deux coussins (modèle importé), dossier vers +y ; m : étoffe du projet mise à la place du cuir d'origine, à sa vraie échelle"""
    L, n = dense.setdefault(zone, []), len(dense.get(zone, []))
    ph(zone, "modern_arm_chair_01", (x, y, z), rz, sc, remat={"modern_arm_chair_01_pillow": m})
    for i in range(n, len(L)):
        if L[i][0] == m:
            a, vs, fs, uv, *q = L[i]
            L[i] = (a, vs, fs, [(u * 2.88 * sc / MAT[m]["scale"], v * 2.88 * sc / MAT[m]["scale"]) for u, v in uv], *q)  # l'image du modèle couvre 2,88 m d'étoffe


def table_basse(zone: str, x: float, y: float, z: float, m: str = "calcaire", motif: tuple = (0.5, 0.125), ech: float = 3.48) -> None:
    """table basse ronde (modèle importé), 77 cm : son plateau de marbre bleuté cède la place à la pierre m, aux mêmes mesures.
    motif : centre du disque dans l'image ; ech : côté de l'image, en mètres. Ici une seule dalle du calcaire, un peu agrandie : à sa taille (60 cm de haut), un joint couperait le plateau"""
    L, n = dense.setdefault(zone, []), len(dense.get(zone, []))
    ph(zone, "coffee_table_round_01", (x, y, z), 0.3, 0.68)
    a, vs, fs, uv, *q = L[n]
    vs, k, F, U = np.asarray(vs, float), 0, [], []
    for g in fs:
        if vs[list(g), 2].min() < z + 0.29985:  # le piètement ; le plateau est au-dessus
            F.append(g)
            U += uv[k : k + len(g)]
        k += len(g)
    ix = {i: j for j, i in enumerate(sorted({i for g in F for i in g}))}
    L[n] = (a, vs[list(ix)], [tuple(ix[i] for i in g) for g in F], U, *q)
    lathe(zone, m, [(0.379, 0.300), (0.382, 0.3015), (0.383, 0.305), (0.383, 0.329), (0.3815, 0.3325), (0.378, 0.334)], (x, y, z), 48)
    a, vs, fs, uv, *q = L[-1]
    w = np.asarray(vs, float) - (x, y, z)
    d = np.maximum(np.hypot(w[:, 0], w[:, 1]), 1e-6)
    e = (d + np.maximum(0, 0.334 - w[:, 2])) / d / ech  # le dessin du dessus file sur le chant
    L[-1] = (a, vs, fs, [(motif[0] + w[i, 0] * e[i], motif[1] + w[i, 1] * e[i]) for g in fs for i in g], *q)


def sellette(zone: str, x: float, y: float, z: float, d: float, h: float, m: str = "chene") -> None:
    """petit support à trois pieds pour une plante ; d = diamètre du plateau, h = hauteur"""
    etat, a = random.getstate(), d / 2  # le fil du bois des meubles suivants ne change pas
    lathe(zone, m, [(a - 0.012, h - 0.024), (a - 0.002, h - 0.018), (a, h - 0.010), (a - 0.004, h - 0.001), (a - 0.010, h)], (x, y, z), 32)
    for k in range(3):
        c, s = math.cos(0.4 + 2 * pi * k / 3), math.sin(0.4 + 2 * pi * k / 3)
        sweep(zone, m, [(x + 0.76 * a * c, y + 0.76 * a * s, z + h - 0.020), (x + 1.04 * a * c, y + 1.04 * a * s, z)], [0.014, 0.010], 10)
    random.setstate(etat)


@gen
def tambour(zone: str, x: float, y: float, z: float, d: float, h: float, m: str) -> None:
    """pouf droit gainé d'étoffe, dessus à peine bombé, passepoil en haut et en bas ; d = diamètre"""
    seg, s, a = fin(40), MAT[m]["scale"], d / 2
    P = [(a * 0.90, 0.0), (a * 0.985, 0.010), (a, 0.026), (a * 1.004, h * 0.45), (a, h - 0.030), (a * 0.985, h - 0.012), (a * 0.93, h), (a * 0.72, h + 0.007), (a * 0.45, h + 0.011), (a * 0.18, h + 0.012)]
    vs = [(x + r_ * math.cos(2 * pi * k / seg), y + r_ * math.sin(2 * pi * k / seg), z + 0.004 + e) for r_, e in P for k in range(seg)]
    fs, uv = [], []
    for i in range(len(P) - 1):
        for k in range(seg):
            g = (i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k)
            fs.append(g)
            uv += [(2 * pi * a * (k + j) / seg / s, P[c][1] / s) for j, c in ((0, i), (1, i), (1, i + 1), (0, i + 1))] if i < 5 else [(vs[q][0] / s, vs[q][1] / s) for q in g]
    for g in (tuple(range(seg))[::-1], tuple((len(P) - 1) * seg + k for k in range(seg))):
        fs.append(g)
        uv += [(vs[q][0] / s, vs[q][1] / s) for q in g]
    add(zone, m, vs, fs, uv, ang=50)
    for e in (0.018, h - 0.014):
        sweep(zone, m, [(x + (a + 0.001) * math.cos(q), y + (a + 0.001) * math.sin(q), z + 0.004 + e) for q in np.linspace(0, 2 * pi, seg + 1)], 0.0036, 5)
    solid(zone, x - d * 0.42, y - d * 0.42, x + d * 0.42, y + d * 0.42, 0, h)


XS = CLO["n2-cage-escalier-ouest"]["rect"][0]  # nu ouest du mur au bout de l'escalier
XA = CLO["n2-cloison-cellier-sud"]["rect"][0]  # côté est du fond du salon
XM = (ix0 + XA) / 2  # axe de l'écran
ob("n2-canape", "Canapé convertible trois places, face à l’écran", "mobilier", usage=dict(places_salon=3, couchages=2, permanent=False, literie="convertible 140 × 200"))
sofa("B", 1.70, 2.72, Z, pi, 2.20, "sofa2", [("tartan", -0.74, 0.47, 0.06), ("linocre", 0.72, 0.45, -0.08)], 0.88, 3, (0.11, 0.11))
solid("B", 0.60, 2.28, 2.80, 3.16, 0, 0.85)
ob("n2-tapis-salon", "Tapis du salon, laine écrue unie", "decoration")
rug("B", "teddy", XM - 0.90, 2.98, XM + 0.90, 4.86, Z)
ob("n2-table-basse", "Table basse ronde, plateau de pierre claire", "mobilier")
table_basse("B", XM + 0.05, 3.92, Z + 0.02)  # la pierre des salles de bains
solid("B", XM - 0.24, 3.63, XM + 0.34, 4.21, 0, 0.5)  # ronde, 77 cm
ob("n2-bibliotheque", "Console suspendue sous l’écran", "mobilier", usage=vol(1.80, 0.34, 0.26))
with place(0, XM - 0.90, iy1):
    box("B", "chene", (0, -0.34, Z + 0.38), (1.80, 0, Z + 0.64), skip="NS")
    fond("B", 0, 1.80, Z + 0.38, Z + 0.64, -0.3395)
    for i in range(3):
        facade("B", "chene", i * 0.60, (i + 1) * 0.60, Z + 0.38, Z + 0.64, -0.36)
    solid("B", 0, -0.36, 1.80, 0, 0, 0.7)
    livre("B", (0.30, -0.18, Z + 0.64), 0.028, 0.21, 0.27, 37, 1.50)
    livre("B", (0.30, -0.18, Z + 0.668), 0.022, 0.19, 0.25, 21, 1.72)
ob("n2-ecran", "Écran de 165 cm, face au canapé", "equipement")
with place(0, 0, iy1 - 0.005):
    ecran("B", XM, Z + 0.84, 1.44)
ob("n2-fauteuil-lecture", "Fauteuil de lecture en bois et laine écrue, près de la fenêtre", "mobilier", usage=dict(places_salon=1))
fauteuil_bois("B", 1.20, 1.16, Z, 2.20, "teddy")
solid("B", 0.70, 0.70, 1.58, 1.58, 0, 0.85)
ob("n2-pouf", "Pouf du fauteuil de lecture", "mobilier", usage=dict(places_salon=1))
tambour("B", 1.92, 1.45, Z, 0.40, 0.34, "sofa")  # repose-pieds, à 20 cm du fauteuil ; il reste 63 cm derrière le canapé et 70 cm devant la fenêtre
ob("n2-lampadaire", "Lampadaire", "eclairage")
lx, ly = 0.78, 1.94
zb = abat_jour("B", lx, ly, Z + 1.36, 0.20, 0.165, 0.25, 3.6)  # ampoule de 1 700 lumens ; la toile passe à 3 cm de la pierre, l'ampoule à 23 : sa lumière rase le mur, au-dessus de 1,70 m et au-dessous de 1,35 m
lathe("B", "noir", [(0.0001, 0), (0.138, 0), (0.140, 0.002), (0.140, 0.011), (0.137, 0.014), (0.022, 0.017), (0.013, 0.022), *((0.0105, h) for h in (0.034, 0.32, 0.62, 0.92, 1.16, 1.31, 1.358, zb - Z + 0.002))], (lx, ly, Z), 28)
yp = 2.16 - 0.0355  # cordon jusqu'à la prise double du mur ouest, cachée derrière le dossier du canapé
cylindre("B", "noir", (0.559, yp, Z + 0.30), (0.596, yp, Z + 0.30), 0.018, 14)
sweep("B", "noir", souple([(0.596, yp, Z + 0.30), (0.616, yp, Z + 0.292), (0.622, yp, Z + 0.25), (0.602, yp - 0.004, Z + 0.10), (0.600, yp - 0.012, Z + 0.012), (0.610, 2.085, Z + 0.0035), (0.660, 2.00, Z + 0.007)], 30), 0.003, 6)
solid("B", 0.64, 1.80, 0.92, 2.08)
ob("n2-plante", "Plante", "decoration")
sellette("B", 3.10, 0.93, Z, 0.30, 0.40)  # au sol, la table et le canapé la cachaient : il n'en dépassait qu'une feuille
ph("B", "potted_plant_02", (3.10, 0.93, Z + 0.40), 2.2, 0.90, 0.25)
solid("B", 2.90, 0.73, 3.30, 1.13)
ob("n2-applique-salon", "Applique du salon", "eclairage")
with place(2, 3.62, iy0):
    applique("B", Z + 1.60)
ob("n2-tableau-salon", "Tableau du salon", "decoration")
pic("B", "art4", (XA, 4.62, Z + 1.56), 1.15, 0.78, "W")

# ---------------------------------------------------------------- repas : table perpendiculaire à la façade, dans l'axe de la fenêtre ; on s'assoit de chaque côté, on passe au bout
def chemin_de_table(zone: str, m: str, f, L: float, h: float, larg: float = 0.36, pend: float = 0.15, ep: float = 0.0022) -> None:
    """chemin de table posé à plat sur un plateau de longueur L et de hauteur h, dont il suit l'arête à chaque bout ; il garde les plis du placard. f : repère de la table -> maison"""
    rt, d, nx, ny = 0.012, ep / 2 + 0.0006, fin(12), fin(96, 160)
    R, S, G = rt + d, L / 2 + pend, []
    a0, a1, n = L / 2 - rt, L / 2 - rt + R * pi / 2, lambda q: max(1, round(ny * q / (2 * S)))
    bord = np.r_[np.linspace(a0, a1, 7)[:-1], np.linspace(a1, S, n(S - a1) + 1)]  # rangs serrés dans le pli : trop espacés, l'arête du plateau perçait le tissu
    rangs = np.r_[-bord[::-1], np.linspace(-a0, a0, n(2 * a0) + 1)[1:-1], bord].tolist()
    for s in rangs:
        c, a = math.copysign(1, s), abs(s) - (L / 2 - rt)
        for i in range(nx + 1):
            y = larg * (i / nx - 0.5)
            if a <= 0:
                pli = sum(0.0016 * math.exp(-(((s - q) / 0.011) ** 2)) for q in (-0.29 * L, 0.02 * L, 0.31 * L)) + 0.0009 * math.exp(-((y / 0.009) ** 2))
                x, zz = s, h + d + pli + 0.0005 * (1 + math.sin(7 * s + 9 * y) * math.cos(5 * s - 13 * y))
            elif a < R * pi / 2:
                x, zz = c * (L / 2 - rt + R * math.sin(a / R)), h - rt + R * math.cos(a / R)
            else:
                b = a - R * pi / 2
                onde = 0.5 + 0.5 * math.sin(2 * pi * 1.4 * i / nx + (0.7 if c > 0 else 2.4))
                x, zz = c * (L / 2 + d + (0.030 if c > 0 else 0.018) * onde * b), h - rt - b + 0.002 * onde
            G.append(f((x, y * (1 - 0.03 * max(0.0, a) / pend), zz)))
    feuille(zone, m, np.array(G).reshape(len(rangs), nx + 1, 3), larg, 2 * S, ep)
    a, vs, fs, uv, *q = dense[zone][-1]
    M = (nx + 1) * len(rangs)  # le dessin suit la longueur du tissu, pas le numéro du rang
    dense[zone][-1] = (a, vs, fs, [(u, (rangs[i % M // (nx + 1)] + S) / MAT[m]["scale"]) for (u, _), i in zip(uv, (i for g in fs for i in g))], *q)


@gen
def table_en_t(zone, cx, cy, L, l, z, m="chene", pieds="noir", chemin=""):
    """table rectangulaire, grand axe le long de x local, sur deux pieds en T placés dans l'axe, à 45 cm des bouts : aucun pied d'angle ne vole la place d'un convive ;
    chemin = matière du chemin de table"""
    f = lambda c: (cx + c[0], cy + c[1], z + c[2])
    b_ = lambda n, p, q, r_: rbox(zone, n, f(p), f(q), r_)
    part("plateau", "plateau", "mobilier")
    b_(m, (-L / 2, -l / 2, 0.71), (L / 2, l / 2, 0.75), 0.012)
    part("pied", "pieds en T", "mobilier")
    b_(pieds, (-L / 2 + 0.25, -0.035, 0.696), (L / 2 - 0.25, 0.035, 0.7095), 0.002)  # plat d'acier sous le plateau, d'un pied à l'autre
    for s in (-1, 1):
        x = s * (L / 2 - 0.45)
        b_(pieds, (x - 0.035, -0.34, 0.680), (x + 0.035, 0.34, 0.6955), 0.003)
        b_(pieds, (x - 0.035, -0.055, 0.016), (x + 0.035, 0.055, 0.681), 0.006)
        b_(pieds, (x - 0.040, -0.33, 0.0), (x + 0.040, 0.33, 0.016), 0.004)
    if chemin:
        part("chemin", "chemin de table", "decoration")
        chemin_de_table(zone, chemin, f, L, 0.75)
    part(None)
    solid(zone, cx - L / 2, cy - l / 2, cx + L / 2, cy + l / 2, 0, 0.8)


XT, YT = (S2[1][0] + S2[1][1]) / 2, 1.42  # milieu de la table
ob("n2-table-repas", "Table de repas 170 × 90 : six places, une septième d’appoint en bout", "mobilier", usage=dict(places_table=7, places_table_appoint=1))
with place(1, XT, YT):
    table_en_t("B", 0, 0, 1.70, 0.90, Z, chemin="lin")
for i, (c, y) in enumerate(((c, y) for c in (-1, 1) for y in (YT - 0.55, YT, YT + 0.55))):  # 55 cm par convive
    part(f"chaise-{i + 1}", "chaise", "mobilier")
    chair("B", XT + c * 0.66, y, Z, -c * pi / 2, "linocre", 0.46)
part(None)
for i, y in enumerate((YT - 0.42, YT + 0.42)):
    ob(f"n2-suspension-{i + 1}", f"Suspension {i + 1}", "eclairage")
    pendant("B", XT, y, Z + 1.60, cB, 0.17, "laquev")
ob("n2-vase-table", "Vase de la table", "decoration")
ph("B", "ceramic_vase_02", (XT, YT - 0.42, Z + 0.7535), 0, 0.8)  # sous la première suspension : au milieu, il cachait la plante depuis la cuisine

# ---------------------------------------------------------------- cuisine en L, ouverte sur l'entrée : colonne froid au bout, puis le plan de travail, 3,35 m libres hors évier et plaque
def poires(zone: str, x: float, y: float, z: float) -> None:
    """trois poires de taille réelle, 11 cm, dans la coupe posée en (x, y, z) : places trouvées en les laissant descendre jusqu'au contact"""
    n = len(dense[zone])
    ph(zone, "food_pears_asian_01", (0, 0, 0), 0, 1.5)  # cinq fruits, un par morceau
    places = {1: (-0.032, -0.013, 0.062, 0.35), 0: (0.026, -0.016, 0.067, 1.2), 3: (0.018, 0.062, 0.087, 0.40)}
    for i in reversed(range(n, len(dense[zone]))):
        if i - n not in places:
            del dense[zone][i], dense_ob[zone][i]
            continue
        (dx, dy, dz, a), (m, vs, *q) = places[i - n], dense[zone][i]
        vs = np.asarray(vs, float)
        dense[zone][i] = (m, xf(vs - (vs.max(0) + vs.min(0)) / 2, (x + dx, y + dy, z + dz), a), *q)


ob("n2-cuisine", "Cuisine en L : lave-vaisselle, four sous la plaque, micro-ondes à hauteur des yeux, colonne froid", "mobilier",
   usage=dict(lave_vaisselle=1, micro_ondes=1, four=1, refrigerateur=1, plan_travail_m=3.35, rangement=True, rangement_m3=2.6))
with place(3, 9.45, 4.35):
    lineaire("B", Z, H, [("froid", 0.60), ("porte", 0.80), ("tiroirs", 0.60), ("four_plaque", 0.80), ("angle", 1.00)], "laque", hauts=[(1.40, 2.00, "mo"), (2.80, 3.80, "meuble")], hotte=(2.00, 2.80))
with place(2, 8.85, 0.55):
    lineaire("B", Z, H, [("angle", 0.35), ("lv", 0.60), ("evier", 0.80)], "laque", fenetre=(0.59, 1.71, 1.09), plan=(0.025, 1.75), joues=(False, True), retour=0.60, motif=(0.067, 0.095))
ob("n2-objets-cuisine", "Objets de cuisine", "decoration")
bouilloire("B", 9.25, 3.46, Z + 0.90, rz=1.9)
cafetiere("B", 9.26, 3.14, Z + 0.90)
ph("B", "wooden_cutting_board", (9.05, 0.705, Z + 0.90), 0.1)
bouteille("B", 9.35, 1.44, Z + 0.90)
moulin("B", 9.27, 1.38, Z + 0.90)
savon("B", 7.96, 0.66, Z + 0.90, "ceram")
ph("B", "wooden_bowl_01", (9.17, 1.10, Z + 0.90), 0.4, 0.9)
poires("B", 9.17, 1.10, Z + 0.90)

# ---------------------------------------------------------------- entrée : un meuble le long du WC, un long banc sous la fenêtre
XE = CLO["n2-cloison-wc-est"]["rect"][2]  # dos du meuble de l'entrée
YE = CLO["n2-cloison-wc"]["rect"][3]
# le tableau électrique est seul dans son placard : l'eau du chauffage passe chez le voisin, au fond du vestiaire (tracés : reseaux.json)
ob("n2-distribution", "Placard électrique de l’entrée : tableau du logement 2, derrière un miroir en pied", "equipement", usage=dict(technique=True))
with place(1, XE, YE):
    placard("B", Z, 0.48, 0.48, 2.40, 1, poignees=False, jusqu_a=H)  # la porte s'ouvre d'une pression : rien ne coupe la glace
    part("miroir", "miroir en pied, 44 × 200 cm", "mobilier")
    box("B", "noir", (0.018, -0.486, Z + 0.198), (0.462, -0.480, Z + 2.202), skip="N", lm=0.4)  # chant noir, comme les miroirs des salles de bains
    specials.append(dict(kind="mirror", zone="B", P=[(0.020, -0.487, Z + 0.20), (0.460, -0.487, Z + 0.20), (0.460, -0.487, Z + 2.20), (0.020, -0.487, Z + 2.20)]))
    part(None)
ob("n2-vestiaire", "Vestiaire de l’entrée : manteaux et chaussures ; vannes et collecteur du chauffage au fond, derrière la première porte", "mobilier", usage=vol(0.94, 0.40, 2.40))
with place(1, XE, YE + 0.48):
    placard("B", Z, 0.965, 0.48, 2.40, 2, jusqu_a=H)
ob("n2-banc-entree", "Banc d’entrée, sous la fenêtre", "mobilier", usage=vol(1.70, 0.35, 0.40))
with place(3, 9.45, 6.42):
    box("B", "chene", (0, -0.40, Z + 0.42), (1.70, 0, Z + 0.46), skip="N")
    for x in (0, 1.67):
        box("B", "chene", (x, -0.40, Z), (x + 0.03, 0, Z + 0.42), skip="NB")
    box("B", "chene", (0.03, -0.38, Z + 0.20), (1.67, 0, Z + 0.22), skip="NEW")
    for i in range(3):  # trois coussins passepoilés, posés côte à côte
        gonfle("B", "linvert", "assise", (0.85 + (i - 1) * 0.555, -0.20, Z + 0.460 + 0.031), (0.550, 0.385, 0.062), 0, mou=0.55, ganse="linvert")
    solid("B", 0, -0.40, 1.70, 0, 0, 0.5)
    panier("B", (0.12, -0.36, Z + 0.222), (0.62, -0.05, Z + 0.39))
ob("n2-pateres", "Patères", "mobilier")
with place(3, 9.45, 6.42):
    box("B", "chene", (0, -0.025, Z + 1.60), (0.94, 0, Z + 1.72), skip="N")
    for i in range(6):
        x = 0.08 + i * 0.156
        sweep("B", "noir", [(x, -0.02, Z + 1.65), (x, -0.07, Z + 1.64), (x, -0.08, Z + 1.69)], 0.006, 8)
    manteau("B", 0.236, -0.062, Z + 1.648, "linocre", 0.74, 2)
ob("n2-tapis-entree", "Tapis d’entrée", "decoration")
box("B", "coco", (7.36, 5.55, Z), (8.60, 6.40, Z + 0.012), skip="B", lm=1)
TAPIS.append(("B", "coco", 7.36, 5.55, 8.60, 6.40, Z + 0.012))

# ---------------------------------------------------------------- salle de bains, sans douche : sous la fenêtre, un bloc de pierre d'un mur à l'autre, qui porte la baignoire et un banc ; au fond, face à la porte, un plan à deux vasques ; le reste est libre
a, b, c, d = BAT["plan"]["gaine_technique"]["n2"]  # le bloc s'aligne sur la colonne technique
ob("n2-salle-bain", "Baignoire 170 × 75 sous la fenêtre, dans un bloc de pierre prolongé par un banc, et double vasque 160", "sanitaire", usage=dict(baignoire=1, vasque=2))
with place(0, c, iy1):  # l'évacuation du WC passe au pied du mur, derrière la cuve et sous le banc, au-dessus de la dalle
    baignoire("B", Z, bloc=(0, 5.77 - c, iy1 - b), x0=0.81, y0=0.045, robinet=1.66, motif=(0.0, 0.08))
    part("objets", "serviettes et savon", "decoration")
    linge_plie("B", 0.52, -0.64, Z + 0.56, 4, 3, 0.36, 0.28)
    savon("B", 0.70, -0.12, Z + 0.56, "ceram")
    part(None)
with place(1, a, 4.052):
    vasque("B", Z, b - 4.054, 2, 0.46, puissance=18)
ob("n2-salle-bain-plante", "Plante, au bout du banc, près de la fenêtre", "decoration")
ph("B", "potted_plant_02", (3.46, 6.24, Z + 0.56), 0.6, 0.55, 0.25)
ob("n2-salle-bain-tapis", "Tapis de bain", "decoration")
rug("B", "teddy", 4.40, 5.02, 5.30, 5.56, Z)
ob("n2-lave-linge", "Lave-linge et sèche-linge superposés, dans un placard sous l’escalier", "electromenager", usage=dict(lave_linge=1, seche_linge=1))
p, q, h = CLO["n2-cage-escalier-nord"]["passages"][0]
with place(2, q - 0.002, 4.05 - 0.65):
    placard_linge("B", "lb", "n2-lave-linge", Z, q - p - 0.004, 0.65, h - 0.004, etagere=False)
ob("n2-cellier-etageres", "Placard sous l’escalier : linge, produits et aspirateur", "mobilier", usage=vol(0.58, 0.42, 1.42))
p, q, h = CLO["n2-cage-escalier-nord"]["passages"][1]
with place(2, q - 0.002, 4.05 - 0.45):
    placard_menage("B", "mb", "n2-cellier-etageres", Z, q - p - 0.004, 0.45, h - 0.004)
ob("n2-seche-serviettes", "Échelle porte-serviettes, à portée de la baignoire", "equipement")
with place(3, 5.77, 5.60):
    porte_serviettes("B", Z, 0.50, 0.55, 12, "linblanc")
ob("n2-wc-cuvette", "WC indépendant", "sanitaire", usage=dict(wc=1))
with place(0, 6.265, iy1):
    wc_mural("B", Z, 0.81)
ob("n2-wc-lave-mains", "Lave-mains", "sanitaire")
with place(1, 5.86, 5.13):
    lave_mains("B", Z, 0.36, 0.20)
ob("n2-gaine-technique", "Colonne technique", "cloison")
rect("B", "calcaire", (a, b, Z), (1, 0, 0), (0, 0, 1), c - a, HE)
rect("B", "calcaire", (c, b, Z), (0, 1, 0), (0, 0, 1), d - b, HE)
solid("B", a, b, c, d, 0, H)
for x, y, p, i in ((4.55, 4.86, 20, "330-510"), (4.86, 6.06, 14, "232-585"), (6.26, 5.66, 14, "385-595"), (3.60, 6.06, 12, "125-520")):  # identifiants d'origine conservés
    ob(f"n2-spot-{i}", "Spot étanche", "eclairage")
    spot("B", x, y, Z + HE, p)

# ---------------------------------------------------------------- éclairage et régulation
for x, y, p, *i in ((2.10, 3.95, 9, "210-345"), (3.10, 2.20, 9), (1.90, 1.75, 9), (4.30, 2.62, 8), (5.80, 2.62, 8), (8.10, 2.20, 11), (7.50, 1.55, 11), (7.85, 5.55, 11, "770-555"), (6.45, 4.50, 11, "620-550"), (1.63, 5.75, 9, "500-570"), (8.55, 4.75, 9, "890-530")):
    ob(f"n2-spot-{i[0] if i else f'{round(x * 100)}-{round(y * 100)}'}", "Spot", "eclairage")  # identifiant d'origine conservé quand le spot est déplacé
    spot("B", x, y, Z + HE if x > 5.86 and x < 7.10 and y > 4.05 else cB, p)
ob("n2-spot-760-360", "Spot du pied de l’escalier", "eclairage")
spot("B", 7.60, 3.60, cB, 11)
ob("n2-balisage", "Balisage de nuit, au pied de l’escalier", "eclairage")
with place(2, 7.02, 4.05):
    balise("B", Z)
ob("n2-detecteur-fuite", "Détecteur de fuite de la salle de bains", "equipement")
detecteur_fuite("B", 2.88, 4.60, Z)  # sous le meuble vasque, au pied du mur : l'eau y va, le regard et les pieds non
ob("n2-thermostats", "Thermostats d’ambiance, un par zone de chauffage", "equipement")
for k, x, y in ((3, XS, 3.07), (2, 6.72, 4.05)):
    with mural("B", k, x, y, 1.45):
        thermostat("B", Z)
appareillage("B", [
    ("i", 1, 7.25, 6.60, 1.10, 2), ("i", 2, 6.90, 4.05, 1.10, 3), ("i", 2, 3.80, iy0, 1.10, 2), ("i", 2, 6.02, 4.05, 1.10, 1), ("i", 0, 6.80, 4.96, 1.10, 1),
    ("p", 3, 9.45, 2.76, 1.12, 2, 0.008), ("p", 3, 9.45, 3.28, 1.12, 2, 0.008), ("p", 2, 8.46, 0.55, 1.12, 2, 0.008), ("p", 3, XS, 3.70, 0.30, 1), ("p", 0, XM, iy1, 1.10, 3), ("p", 1, 0.55, 2.16, 0.30, 2), ("p", 2, 3.80, iy0, 0.30, 1), ("p", 2, XT, iy0, 0.62, 2), ("p", 2, 6.36, iy0, 0.30, 1), ("p", 3, 9.45, 4.54, 0.30, 1),
    ("p", 1, 2.80, 4.12, 0.90, 1, 0.012),
])
ob("n2-wifi", "Point d’accès Wi-Fi du 2e", "equipement")
point_wifi("B", (6.70, 4.72, Z + HE))
ob("n2-ventilation", "Bouches d’extraction et de soufflage", "equipement")
for x, y in ((4.05, 5.05), (6.26, 5.95)):  # extraction dans les pièces d'eau
    bouche_vmc("B", x, y, Z + HE)
for k, x, y in ((0, 3.02, 3.965), (1, 7.10, 4.32)):  # soufflage du salon, depuis le faux plafond de la salle de bains ; extraction de la cuisine, par le faux plafond du dégagement
    with place(k, x, y):
        grille_air("B", 0, Z + 2.53)
ob("n2-coffre-ventilation", "Faux plafond du dégagement, devant la salle de bains et le WC : conduit de la cuisine", "equipement")
box("B", "mur", (5.86, 4.05, Z + HE), (CLO["n2-cage-escalier-nord"]["rect"][2], CLO["n2-cloison-wc"]["rect"][1], cB), skip="TWNS", grp="plaf", lm=1)
for i, (x, y) in enumerate(((2.90, 2.40), (6.85, 2.30), (8.00, 5.20))):
    ob(f"n2-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("B", x, y, cB)
plinthes("B")
random.setstate(_hasard)
random.getrandbits(32 * 1788)  # autant de tirages qu'avant la refonte de l'étage : le fil du bois des combles ne dépend pas de ce qui change ici
