"""2e étage, logement 2 : une grande pièce de vie ouverte (cuisine, repas, salon), une petite entrée au nord, une salle de bains avec baignoire et buanderie, un WC.

Les pièces d'eau tiennent derrière l'escalier, au milieu de la façade nord : la salle de bains y gagne une fenêtre, le salon récupère l'angle nord-ouest.
L'escalier n'a ni mur ni claire-voie côté pièce de vie : un limon, une rambarde de 1 m, des placards dessous. Côté salle de bains, le lave-linge
et le sèche-linge se glissent sous ses marches hautes.
"""
from equipements import *
from gros_oeuvre import *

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
        cloison(c)
sols("B")
plafonds("B")
F("B", "n2-sol-parquet", ix0, 0.2, ix1, iy1)
for k, (a, b, c, d) in enumerate(S2):
    ob(f"n2-fenetre-sud-{k + 1}", f"Fenêtre sud {k + 1}", "fenetre")
    windowfix("B", "S", a, b, c, d, 0.30)
    box("B", "chene", (a + 0.001, 0.32, c - 0.03), (b - 0.001, t + 0.05, c + 0.006), skip="S")
    with place(2, (a + b) / 2, 0.33):
        poignee_fenetre("B", 0, (c + d) / 2 - 0.1)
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
windowfix("B", "N", m, b, c, d, DP - 0.25, depoli=True)
solids.append([m, DP - 0.30, b, DP - 0.20, c, d])
ob("n2-seuil-entree", "Seuil de l’entrée nord", "sol")
box("B", "calcaire", (a, iy1, c - 0.01), (b, DP + 0.012, c + 0.008), skip="BWE")
F("B", "n2-seuil-entree", a, iy1 - 0.05, m, DP + 0.05)
ob("n2-porte-salle-bain", "Porte de la salle de bains", "porte")
door("B", "b1", "y", 4.12, 4.83, 5.815, Z, 2.04, 0, 86)  # ouverte, elle se range le long du mur de l'escalier
ob("n2-porte-wc", "Porte du WC", "porte")
door("B", "b3", "x", 5.93, 6.59, 5.005, Z, 2.04, 0, -86, open0=False)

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
with place(1, SX, SY0):
    x = SY1 - SY0 - 0.035
    sweep("B", "chene", [(x, -0.04, Z + 0.93), (x, 0.02, Z + 0.95), (x, RUN - 0.05, zC + 0.86)], 0.020, 10)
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
xh = SX + 0.02 - (cB - Z - RH - hr - 0.004) / pente  # la main courante finit au ras du plafond
sweep("B", "chene", [(xd + 0.035, yr, lisse(xd) - 0.010), (xd, yr, lisse(xd)), (xh, yr, lisse(xh))], rr, 12)
cylindre("B", "noir", (xh, yr, cB - 0.034), (xh, yr, cB), 0.013, 14)
sweep("B", "noir", [(xd, yr, Z), (xd, yr, lisse(xd) - 0.010)], 0.014, 12)
box("B", "noir", (xd - 0.045, yr - 0.030, Z), (xd + 0.045, yr + 0.030, Z + 0.006), skip="B", lm=0.4)
x, pas = xd - GI / 2, GI / 2  # deux barreaux par marche : 10,9 cm d'axe en axe
while limon(x) < cB - 0.03:
    haut_ = lisse(x) - 0.012 if x > xh + 0.01 else cB
    sweep("B", "noir", [(x, yr, max(Z, limon(x) - 0.05)), (x, yr, haut_)], 0.0065, 8)
    x -= pas
sweep("B", "noir", [(xd, yr, limon(xd) - 0.03), (x + pas, yr, limon(x + pas) - 0.03)], 0.009, 8)  # lisse basse, fixée au limon
solids.append([TX0, YP, xd + 0.02, yr + 0.02, Z, cB])
ob("n2-tremie", "Habillage de la trémie existante", "escalier")
for o, U, L, h in (((TX1, TY0, cB), (-1, 0, 0), TX1 - TX0, zC - cB), ((TX0, TY1, cB), (1, 0, 0), TX1 - TX0, zC - cB), ((TX1, TY1, cB), (0, -1, 0), TY1 - TY0, zC - cB), ((TX0, TY0, cB), (0, 1, 0), TY1 - TY0, zC - RH - cB)):
    rect("B", "chene", o, U, (0, 0, 1), L, h)


def biais(m: str, a: float, b: float, z0: float, za: float, zb: float, y: float, ep: float = 0.02) -> None:
    """façade à dessus incliné, sous l'escalier : de x = a à b, haute de za côté a et zb côté b, au nu y, tournée vers le sud"""
    a, b, z0, za, zb = a + 0.0015, b - 0.0015, z0 + 0.0015, za - 0.0015, zb - 0.0015
    poly("B", m, (0, y, 0), (1, 0, 0), (0, 0, 1), [(a, z0), (b, z0), (b, zb), (a, za)], lm=0.8)
    U = V((b - a, 0, zb - za))
    rect("B", m, (a, y, za), tuple(U), (0, 1, 0), U.length, ep, lm=0.4)
    rect("B", m, (a, y + ep, z0), (0, -1, 0), (0, 0, 1), ep, za - z0, lm=0.4)
    rect("B", m, (b, y, z0), (0, 1, 0), (0, 0, 1), ep, zb - z0, lm=0.4)


ob("n2-placard-escalier-2", "Placards sous l’escalier, côté repas : épicerie, vaisselle, jeux", "mobilier", usage=dict(rangement=True, rangement_m3=1.4))  # adossés à la buanderie : 30 cm de profondeur à gauche, davantage à droite
XP = [3.685, 4.13, 4.575, 5.02, 5.465]
haut = lambda x: min(Z + sous(x) + 0.018, cB - 0.004)  # les façades recouvrent le bas du limon
ep = SY0 + 0.010 - YP
for i, (a, b) in enumerate(zip(XP, XP[1:])):
    biais("chene", a, b, Z + 0.06, haut(a), haut(b), YP, ep)
    x, zh = (b - 0.05 if i % 2 == 0 else a + 0.05), (0.92 if i < 3 else 0.72)
    poignee_v("B", x, YP, Z + zh, Z + zh + 0.24)
rect("B", "joint", (XP[0], YP + 0.045, Z), (1, 0, 0), (0, 0, 1), XP[-1] - XP[0], 0.06, lm=0.2)
biais("chene", XP[-1], SX - 0.21 - 0.05, Z, haut(XP[-1]), haut(SX - 0.26), YP, ep)  # panneau fixe sous les premières marches

# ---------------------------------------------------------------- salon, ouvert sur le repas : un canapé tourné vers l'écran, au fond ; derrière lui, un coin lecture sous la fenêtre
XS = CLO["n2-cage-escalier-ouest"]["rect"][0]  # nu ouest du mur au bout de l'escalier
XA = CLO["n2-cloison-cellier-sud"]["rect"][0]  # côté est du fond du salon
XM = (ix0 + XA) / 2  # axe de l'écran
ob("n2-canape", "Canapé convertible trois places, face à l’écran", "mobilier", usage=dict(places_salon=3, couchages=2, permanent=False, literie="convertible 140 × 200"))
sofa("B", 1.70, 2.72, Z, pi, 2.20, "sofa2", [("tartan", -0.74, 0.47, 0.06), ("linocre", 0.72, 0.45, -0.08)], 0.88, 3, (0.11, 0.11))
solid("B", 0.60, 2.28, 2.80, 3.16, 0, 0.85)
ob("n2-tapis-salon", "Tapis du salon", "decoration")
rug("B", "berbere", XM - 0.90, 2.98, XM + 0.90, 4.86, Z)
ob("n2-table-basse", "Table basse ronde", "mobilier")
ph("B", "coffee_table_round_01", (XM + 0.05, 3.92, Z + 0.02), 0.3, 0.68)
solid("B", XM - 0.24, 3.63, XM + 0.34, 4.21, 0, 0.5)  # ronde, 68 cm
ob("n2-bol", "Bol", "decoration")
ph("B", "wooden_bowl_01", (XM + 0.09, 4.00, Z + 0.355), 1.1, 0.8)
ob("n2-bibliotheque", "Console suspendue sous l’écran", "mobilier", usage=vol(1.80, 0.34, 0.26))
with place(0, XM - 0.90, iy1):
    box("B", "chenefonce", (0, -0.34, Z + 0.38), (1.80, 0, Z + 0.64), skip="NS")
    fond("B", 0, 1.80, Z + 0.38, Z + 0.64, -0.3395)
    for i in range(3):
        facade("B", "chenefonce", i * 0.60, (i + 1) * 0.60, Z + 0.38, Z + 0.64, -0.36)
    solid("B", 0, -0.42, 1.80, 0, 0, 0.7)
    livre("B", (0.30, -0.18, Z + 0.64), 0.028, 0.21, 0.27, 37, 1.50)
    livre("B", (0.30, -0.18, Z + 0.668), 0.022, 0.19, 0.25, 21, 1.72)
ob("n2-pouf", "Deux poufs rangés sous la console", "mobilier", usage=dict(places_salon=2))
for x, m in ((XM - 0.45, "linocre"), (XM + 0.45, "linvert")):
    pouf("B", x, iy1 - 0.22, Z, 0.40, m, 0.36)
ob("n2-ecran", "Écran de 165 cm, face au canapé", "equipement")
with place(0, 0, iy1 - 0.005):
    ecran("B", XM, Z + 0.84, 1.44)
ob("n2-fauteuil-lecture", "Fauteuil de lecture, près de la fenêtre", "mobilier", usage=dict(places_salon=1))
sofa("B", 1.14, 1.20, Z, 2.20, 0.78, "linvert", [("teddy", 0.0, 0.42, 0.06)], 0.78, 1, (0.09, 0.09))
solid("B", 0.70, 0.76, 1.58, 1.64, 0, 0.85)
ob("n2-lampadaire", "Lampadaire", "eclairage")
lx, ly = 0.78, 1.94
lathe("B", "noir", [(0.14, 0), (0.14, 0.015), (0.012, 0.025), (0.011, 1.42)], (lx, ly, Z), 24)
lathe("B", "lampe", [(0.20, 1.36), (0.13, 1.61)], (lx, ly, Z), 30)
light("point", (lx, ly, Z + 1.48), 0.08, 16)
solid("B", 0.64, 1.80, 0.92, 2.08)
ob("n2-plante", "Plante", "decoration")
ph("B", "potted_plant_01", (3.16, 0.88, Z), 1.1, 0.85, 0.12)
solid("B", 2.99, 0.70, 3.33, 1.06)
ob("n2-applique-salon", "Applique du salon", "eclairage")
with place(2, 3.62, iy0):
    applique("B", Z + 1.60, 8)
ob("n2-tableau-salon", "Tableau du salon", "decoration")
pic("B", "art1", (XA, 4.62, Z + 1.56), 1.15, 0.78, "W")

# ---------------------------------------------------------------- repas : table perpendiculaire à la façade, dans l'axe de la fenêtre ; on s'assoit de chaque côté, on passe au bout
XT = (S2[1][0] + S2[1][1]) / 2
ob("n2-table-repas", "Table de repas 160 × 90 et six chaises, une septième place en bout", "mobilier", usage=dict(places_table=7))
with place(1, XT, 0.57):
    table_seule("B", 0.80, 0, 1.60, 0.90, Z, chemin="lin")
for i, (c, y) in enumerate(((c, y) for c in (-1, 1) for y in (0.88, 1.37, 1.86))):
    part(f"chaise-{i + 1}", "chaise", "mobilier")
    chair("B", XT + c * 0.66, y, Z, -c * pi / 2, "linocre", 0.46)
part(None)
for i, y in enumerate((0.97, 1.77)):
    ob(f"n2-suspension-{i + 1}", f"Suspension {i + 1}", "eclairage")
    pendant("B", XT, y, Z + 1.60, cB, 0.17, "laquev", 24)
ob("n2-vase-table", "Vase de la table", "decoration")
ph("B", "ceramic_vase_02", (XT, 1.37, Z + 0.757), 0, 0.8)
ob("n2-tableau-repas", "Tableau du coin repas", "decoration")
pic("B", "art2", (6.32, iy0, Z + 1.62), 0.86, 0.60, "N")

# ---------------------------------------------------------------- cuisine en L, ouverte sur l'entrée : colonne froid au bout, puis quatre mètres de plan de travail
ob("n2-cuisine", "Cuisine en L : lave-vaisselle, four sous la plaque, micro-ondes à hauteur des yeux, colonne froid", "mobilier",
   usage=dict(lave_vaisselle=1, micro_ondes=1, four=1, refrigerateur=1, plan_travail_m=4.0, rangement=True, rangement_m3=2.6))
with place(3, 9.45, 4.35):
    lineaire("B", Z, H, [("froid", 0.60), ("porte", 0.80), ("tiroirs", 0.60), ("four_plaque", 0.80), ("angle", 1.00)], "laque", hauts=[(1.40, 2.00, "mo"), (2.80, 3.80, "meuble")], hotte=(2.00, 2.80))
with place(2, 8.85, 0.55):
    lineaire("B", Z, H, [("angle", 0.35), ("lv", 0.60), ("evier", 0.80)], "laque", fenetre=(0.59, 1.71, 1.09), plan=(0.025, 1.75), joues=(False, True), retour=0.60, motif=(0.067, 0.095))
ob("n2-objets-cuisine", "Objets de cuisine", "decoration")
bouilloire("B", 9.27, 3.42, Z + 0.90)
cafetiere("B", 9.26, 3.14, Z + 0.90)
pot_ustensiles("B", 9.29, 2.47, Z + 0.90)
ph("B", "wooden_cutting_board", (9.05, 0.68, Z + 0.90), 0.1)
bouteille("B", 9.35, 1.44, Z + 0.90)
moulin("B", 9.27, 1.38, Z + 0.90)
savon("B", 7.96, 0.66, Z + 0.90, "ceram")
ph("B", "wooden_bowl_01", (9.17, 1.10, Z + 0.90), 0.4, 0.9)
ph("B", "food_pears_asian_01", (9.15, 1.10, Z + 0.952), 0, 1.1)

# ---------------------------------------------------------------- entrée : un meuble le long du WC, un long banc sous la fenêtre
XE = CLO["n2-cloison-wc-est"]["rect"][2]  # dos du meuble de l'entrée
YE = CLO["n2-cloison-wc"]["rect"][3]
ob("n2-distribution", "Placard technique de l’entrée : collecteur du plancher chauffant, vannes et tableau du logement 2", "equipement", usage=dict(technique=True, **vol(0.46, 0.44, 2.30)))
with place(1, XE, YE):
    placard("B", Z, 0.48, 0.48, 2.40, 1, jusqu_a=H)
ob("n2-vestiaire", "Vestiaire de l’entrée : manteaux et chaussures", "mobilier", usage=vol(0.94, 0.46, 2.40))
with place(1, XE, YE + 0.48):
    placard("B", Z, 0.965, 0.48, 2.40, 2, jusqu_a=H)
ob("n2-banc-entree", "Banc d’entrée, sous la fenêtre", "mobilier", usage=vol(1.70, 0.35, 0.40))
with place(3, 9.45, 6.42):
    box("B", "chene", (0, -0.40, Z + 0.42), (1.70, 0, Z + 0.46), skip="N")
    for x in (0, 1.67):
        box("B", "chene", (x, -0.40, Z), (x + 0.03, 0, Z + 0.42), skip="NB")
    box("B", "chene", (0.03, -0.38, Z + 0.20), (1.67, 0, Z + 0.22), skip="NEW")
    soft("B", "linvert", (0.85, -0.20, Z + 0.485), (1.66, 0.38, 0.05), 0.02, 0.005, 14)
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
ph("B", "potted_plant_02", (3.46, 6.24, Z + 0.56), 0.6, 0.55)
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
detecteur_fuite("B", 4.40, 4.13, Z)
ob("n2-thermostats", "Thermostats d’ambiance, un par zone de chauffage", "equipement")
for k, x, y in ((3, XS, 3.07), (2, 6.72, 4.05)):
    with mural("B", k, x, y, 1.45):
        thermostat("B", Z)
appareillage("B", [
    ("i", 1, 7.25, 6.60, 1.10, 2), ("i", 2, 6.90, 4.05, 1.10, 3), ("i", 2, 3.80, iy0, 1.10, 2), ("i", 2, 6.02, 4.05, 1.10, 1), ("i", 0, 6.80, 4.96, 1.10, 1),
    ("p", 3, 9.45, 2.76, 1.12, 2, 0.008), ("p", 3, 9.45, 3.28, 1.12, 2, 0.008), ("p", 2, 8.46, 0.55, 1.12, 2, 0.008), ("p", 3, XS, 3.70, 0.30, 1), ("p", 0, XM, iy1, 1.10, 3), ("p", 1, 0.55, 3.40, 0.30, 2), ("p", 2, 3.80, iy0, 0.30, 1), ("p", 2, 6.36, iy0, 0.30, 1), ("p", 3, 9.45, 4.54, 0.30, 1),
    ("p", 1, 2.80, 4.12, 1.02, 1, 0.008),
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
