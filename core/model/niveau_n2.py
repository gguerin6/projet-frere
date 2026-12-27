"""2e étage, logement 2 : entrée nord d'où part l'escalier des combles, cuisine et repas, salon fermable, salle d'eau, WC, cellier."""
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
CV0, CV1 = ESC["claire_voie_x"]
YS = CLO["n2-cage-escalier-est"]["rect"][1]  # nu sud de la cage, côté repas
sous = lambda x: max(0.0, (SX - x - 0.21) * (zC - 0.27 - zB) / (RUN - 0.21))  # hauteur libre sous le limon, au-dessus du sol du 2e

# ---------------------------------------------------------------- gros œuvre et menuiseries
coque("B", S=S2, N=N2, E=E2)
for c in CLO:
    if zone_de(c) == "B":
        cloison(c)
PLINTHES["B"] = [q for q in PLINTHES["B"] if not (q[0] == "x" and abs(q[1] - YS) < 1e-3 and q[2] < CV0)]  # placards sous l'escalier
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
    store("B", S2[0][1] - S2[0][0] + 0.12, Z + 2.36, 0.40, "lin")
ob("n2-rideaux-3", "Store de la cuisine", "decoration")
with place(2, S2[2][1] + 0.06, t):
    store("B", S2[2][1] - S2[2][0] + 0.12, Z + 2.36, 0.26, "linblanc")
a, b, c, d = N2[0]
ob("n2-fenetre-nord", "Fenêtre nord", "fenetre")
windowfix("B", "N", a, b, c, d, DP - 0.25)
box("B", "chene", (a + 0.001, iy1 - 0.05, c - 0.03), (b - 0.001, DP - 0.27, c + 0.006), skip="N")
a, b, c, d = E2[0]
ob("n2-fenetre-est", "Fenêtre est", "fenetre")
windowfix("B", "W", a, b, c, d, W - 0.25)
box("B", "chene", (ix1 - 0.02, a + 0.001, c - 0.03), (W - 0.27, b - 0.001, c + 0.006), skip="E")
a, b, c, d = N2[1]
m = a + 1.0
ob("n2-porte-entree", "Porte d’entrée du logement 2", "porte")
with place(0, a, DP - 0.25):
    porte_entree("B", "eb", 1.0, d - c, Z, 1)
ob("n2-baie-nord-fixe", "Châssis fixe de la baie nord", "fenetre")
windowfix("B", "N", m, b, c, d, DP - 0.25)
solids.append([m, DP - 0.30, b, DP - 0.20, c, d])
ob("n2-seuil-entree", "Seuil de l’entrée nord", "sol")
box("B", "granit", (a, iy1, c - 0.01), (b, DP + 0.012, c + 0.008), skip="BWE")
F("B", "n2-seuil-entree", a, iy1 - 0.05, m, DP + 0.05)
ob("n2-seuil-claire-voie", "Seuil en chêne au pied de la claire-voie de l’escalier", "sol")
rbox("B", "chene", (5.50, YS - 0.012, Z - 0.004), (6.955, YS + 0.105, Z + 0.010), 0.003)
ob("n2-porte-sejour", "Porte coulissante entre l’entrée et la cuisine", "porte")
with place(0, 7.21, YS):  # se range devant la claire-voie de l'escalier
    porte_coulissante("B", "b4", 0.90, 2.08, Z, (-0.90, 0), True)
ob("n2-porte-cellier", "Porte du cellier", "porte")
door("B", "b2", "x", 0.88, 1.58, 4.405, Z, 2.04, 0, -86, open0=False)  # vers le salon : les machines et les étagères restent accessibles
ob("n2-porte-salle-bain", "Porte de la salle d’eau", "porte")
door("B", "b1", "y", 4.87, 5.54, 4.455, Z, 2.04, 1, -80)
ob("n2-porte-wc", "Porte du WC", "porte")
door("B", "b3", "y", 5.75, 6.41, 4.455, Z, 2.04, 1, 86, open0=False)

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
            rbox("B", "chene", (0.0, y - 0.020, zt - 0.045), (w, y + 0.05, zt + 0.001), 0.006)
            box("B", "laque", (0.014, y - 0.001, zt - RH), (w - 0.014, y + 0.013, zt - 0.045), skip="TBEW", lm=0.6)
    for x in (0, w - 0.012):
        pts = [(-0.05, Z), (0.21, Z), (RUN, zC - 0.27), (RUN, zC), (RUN - 0.07, zC), (-0.05, Z + 0.20)]
        poly("B", "noir", (x + 0.012, 0, 0), (0, 1, 0), (0, 0, 1), pts, lm=0.6)
        poly("B", "noir", (x, 0, 0), (0, -1, 0), (0, 0, 1), [(-p, q) for p, q in pts][::-1], lm=0.6)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            A, B_, e = V((x, p[0], p[1])), V((x, q[0], q[1])), V((0.012, 0, 0))
            L = (B_ - A).length
            patches.append(dict(zone="B", mat="noir", P=[tuple(A), tuple(A + e), tuple(B_ + e), tuple(B_)], T=[(0, 2, 1), (0, 3, 2)], uv=[(0, 0)] * 4, l=[(0, 0), (0.012, 0), (0.012, L), (0, L)], w=0.012, h=L, lm=0.5, grp=""))
    # joues pleines sous les premières marches, derrière la claire-voie
    yj = CV1 - CV0
    tri = [(0.21, Z), (yj, Z), (yj, Z + sous(CV0))]
    poly("B", "chene", (0.006, 0, 0), (0, -1, 0), (0, 0, 1), [(-p, q) for p, q in tri][::-1], lm=0.6)
floors.append([SX - RUN, SY0 - 0.02, SX + 0.05, SY1 + 0.02, zB, zC, "x-"])
ob("n2-escalier-main-courante", "Mains courantes de l’escalier", "garde-corps")
pente = (zC - zB) / RUN
with place(1, SX, SY0):
    for x, appuis in ((0.035, ((0.35, -0.045), (0.95, -0.045), (1.90, -0.015), (2.90, -0.015))), (SY1 - SY0 - 0.035, ((0.35, 0.865), (1.25, 0.865), (2.10, 0.865), (2.95, 0.880)))):
        sweep("B", "chene", [(x, -0.04, Z + 0.93), (x, 0.02, Z + 0.95), (x, RUN - 0.05, zC + 0.86)], 0.020, 10)
        for y, mur in appuis:
            zz = Z + 0.95 + y * pente * 0.985
            sweep("B", "noir", [(x, y, zz - 0.02), (x, y, zz - 0.06), (mur, y, zz - 0.07)], 0.007, 6)
ob("n2-escalier-claire-voie", "Claire-voie vitrée de l’escalier, côté repas", "garde-corps")
n = 13
for i in range(n):
    x = CV0 + 0.004 + i * (CV1 - CV0 - 0.043) / (n - 1)
    box("B", "chene", (x, YS + 0.022, Z + 0.03), (x + 0.035, YS + 0.062, cB - 0.03), skip="TB", lm=0.5)
for z0 in (Z, cB - 0.03):
    box("B", "chene", (CV0, YS + 0.016, z0), (CV1, YS + 0.068, z0 + 0.03), skip="EW" + ("B" if z0 == Z else "T"), lm=0.5)
rect("B", "plafond", (CV0, YS + 0.09, cB), (1, 0, 0), (0, -1, 0), CV1 - CV0, 0.09, grp="plaf")  # le plafond passe au-dessus de la claire-voie
solids.append([CV0, YS, CV1, YS + 0.09, Z, cB])
specials.append(dict(kind="glass", zone="B", P=[(CV0, YS + 0.076, Z + 0.03), (CV1, YS + 0.076, Z + 0.03), (CV1, YS + 0.076, cB - 0.03), (CV0, YS + 0.076, cB - 0.03)]))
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


ob("n2-placard-escalier-2", "Placards sous l’escalier, côté repas : épicerie, vaisselle, ménage", "mobilier", usage=dict(rangement=True, rangement_m3=2.4))
XP = [3.70, 4.14, 4.58, 5.02, 5.46]
haut = lambda x: Z + sous(x) - 0.06
poly("B", "joint", (0, YS - 0.0095, 0), (1, 0, 0), (0, 0, 1), [(XP[0], Z), (XP[-1], Z), (XP[-1], haut(XP[-1]) - 0.004), (XP[0], haut(XP[0]) - 0.004)], lm=0.15)
for i, (a, b) in enumerate(zip(XP, XP[1:])):
    biais("chene", a, b, Z + 0.06, haut(a), haut(b), YS - 0.030)
    x, zh = (b - 0.05, 0.92) if i % 2 == 0 else (a + 0.05, 0.92)
    poignee_v("B", x, YS - 0.030, Z + (zh if i < 3 else 0.72), Z + (zh if i < 3 else 0.72) + 0.24)

# ---------------------------------------------------------------- salon, fermable pour la nuit
XS = CLO["n2-cage-escalier-ouest"]["rect"][0]  # nu ouest du mur de l'écran, limite du salon
ob("n2-claire-voie-salon", "Claire-voie et verre dépoli entre le salon et le repas", "cloison")
box("B", "mur", (XS, iy0, Z + 2.12), (XS + 0.09, YS, cB), skip="STN", lm=1)
n = 12
for i in range(n):
    y = iy0 + 0.004 + i * (1.29 - 0.043) / (n - 1)
    box("B", "chene", (XS + 0.022, y, Z + 0.03), (XS + 0.062, y + 0.035, Z + 2.12), skip="TB", lm=0.5)
box("B", "chene", (XS + 0.016, iy0, Z), (XS + 0.068, iy0 + 1.29, Z + 0.03), skip="BS", lm=0.5)
box("B", "chene", (XS, iy0 + 1.29, Z), (XS + 0.09, iy0 + 1.33, Z + 2.12), skip="TB", lm=0.5)
specials.append(dict(kind="glass", zone="B", frost=True, P=[(XS + 0.076, iy0, Z + 0.03), (XS + 0.076, iy0 + 1.29, Z + 0.03), (XS + 0.076, iy0 + 1.29, Z + 2.12), (XS + 0.076, iy0, Z + 2.12)]))
solids.append([XS, iy0, XS + 0.09, iy0 + 1.33, Z, cB])
ob("n2-porte-salon", "Porte coulissante du salon", "porte")
with place(3, XS, YS - 0.02):
    porte_coulissante("B", "bs", 1.12, 2.08, Z, (1.12, 0), True)
# canapé d'angle : l'aile principale, sous la fenêtre, regarde l'écran ; l'autre longe le mur ouest
ob("n2-canape", "Canapé d’angle, aile principale convertible : quatre places face à l’écran", "mobilier", usage=dict(places_salon=4, couchages=2, permanent=False, literie="convertible 140 × 200"))
sofa("B", 1.95, 1.01, Z, pi, 2.76, "sofa2", [("tartan", -0.98, 0.47, 0.06), ("linocre", 0.02, 0.45, -0.08), ("teddy", 0.62, 0.46, 0.07)], 0.88, (0.60, 0.60, 0.60, 0.70), (0.12, 0), angle="d")
solid("B", 0.57, 0.55, 3.33, 1.46, 0, 0.85)
ob("n2-canape-2", "Canapé d’angle, aile du mur ouest", "mobilier", usage=dict(places_salon=3))
sofa("B", 1.01, 2.3875, Z, pi / 2, 1.875, "sofa2", [("teddy", -0.55, 0.45, 0.05), ("linvert", 0.42, 0.46, -0.08)], 0.88, 3, (0, 0.12), plaid=("tartan", (0.46, 1.25), (0.70, -0.10, -pi / 2)))
solid("B", 0.55, 1.45, 1.46, 3.33, 0, 0.85)
ob("n2-pouf", "Deux poufs, contre la cloison de l’escalier", "mobilier", usage=dict(places_salon=2))
pouf("B", 3.355, 3.285, Z, 0.45, "linocre")
pouf("B", 3.365, 3.75, Z, 0.42, "linvert", 0.38)
ob("n2-tapis-salon", "Tapis du salon", "decoration")
rug("B", "berbere", 1.28, 1.28, 3.38, 3.18, Z)
ob("n2-table-basse", "Table basse ronde", "mobilier")
ph("B", "coffee_table_round_01", (2.31, 2.27, Z + 0.02), 0.3, 0.68)
solid("B", 2.02, 1.98, 2.60, 2.56, 0, 0.5)  # ronde, 68 cm
ob("n2-bol", "Bol", "decoration")
ph("B", "wooden_bowl_01", (2.36, 2.38, Z + 0.355), 1.1, 0.8)
ob("n2-bibliotheque", "Meuble de l’écran : caissons, étagères, livres et jeux", "mobilier", usage=dict(rangement=True, rangement_m3=0.68))
with place(0, 1.77, 4.36):
    meuble_tele("B", Z, 1.80, 2.20)
ob("n2-ecran", "Écran de 125 cm, face au canapé", "equipement")
with place(0, 1.77, 4.355):
    ecran("B", 0.90, Z + 0.72, 1.10)
ob("n2-lampadaire", "Lampadaire", "eclairage")
lx, ly = 0.80, 3.52
lathe("B", "noir", [(0.14, 0), (0.14, 0.015), (0.012, 0.025), (0.011, 1.42)], (lx, ly, Z), 24)
lathe("B", "lampe", [(0.20, 1.36), (0.13, 1.61)], (lx, ly, Z), 30)
light("point", (lx, ly, Z + 1.48), 0.08, 16)
solid("B", 0.66, 3.38, 0.94, 3.66)
ob("n2-applique-salon", "Applique du salon", "eclairage")
with place(2, 3.08, iy0):
    applique("B", Z + 1.60, 8)
ob("n2-tableau-salon", "Tableau du salon", "decoration")
pic("B", "art1", (ix0, 2.39, Z + 1.62), 1.15, 0.78, "E")

# ---------------------------------------------------------------- repas : table pour neuf
ob("n2-banquette", "Banquette-coffre du coin repas", "mobilier", usage=vol(2.28, 0.44, 0.33))
with place(2, 6.20, iy0):
    banquette("B", Z, 2.28, 0.47, "linocre", 4)
ob("n2-table-repas", "Table de repas 210 × 90, quatre chaises et un tabouret", "mobilier", usage=dict(places_table=9))
table_seule("B", 5.06, 1.45, 2.10, 0.90, Z, chemin="lin")
for i, x in enumerate((4.29, 4.80, 5.32, 5.83)):
    part(f"chaise-{i + 1}", "chaise", "mobilier")
    chair("B", x, 2.10, Z, 0, "linocre", 0.48)
part("tabouret", "tabouret d’appoint, bout de table", "mobilier")
tabouret("B", 6.34, 1.47, Z)
part(None)
for i, x in enumerate((4.52, 5.60)):
    ob(f"n2-suspension-{i + 1}", f"Suspension {i + 1}", "eclairage")
    pendant("B", x, 1.45, Z + 1.60, cB, 0.17, "laquev", 24)
ob("n2-vase-table", "Vase de la table", "decoration")
ph("B", "ceramic_vase_02", (5.06, 1.42, Z + 0.757), 0, 0.8)
ob("n2-tableau-repas", "Tableau du coin repas", "decoration")
pic("B", "art2", (6.00, iy0, Z + 1.62), 0.78, 0.54, "N")

# ---------------------------------------------------------------- cuisine : deux plans de travail en L et colonne froid
ob("n2-cuisine", "Cuisine en L : lave-vaisselle, four sous la plaque, micro-ondes à hauteur des yeux, colonne froid", "mobilier",
   usage=dict(lave_vaisselle=1, micro_ondes=1, four=1, refrigerateur=1, plan_travail_m=3.8, rangement=True, rangement_m3=3.0))
with place(3, 9.45, 3.60):
    lineaire("B", Z, H, [("angle", 0.65), ("tiroirs", 0.60), ("four_plaque", 0.80), ("angle", 1.00)], "laque", hauts=[(0.0, 0.65, "etagere"), (0.65, 1.25, "mo"), (2.05, 3.05, "meuble")], hotte=(1.25, 2.05))
with place(2, 8.85, 0.55):
    lineaire("B", Z, H, [("angle", 0.35), ("lv", 0.60), ("evier", 0.80), ("tiroirs", 0.60)], "laque", hauts=[(-0.25, 0.55, "meuble"), (1.78, 2.35, "etagere")], fenetre=(0.59, 1.71, 1.09), plan=(0.025, 2.35), joues=(False, True), retour=0.60)
with place(0, 8.22, 3.60):
    lineaire("B", Z, H, [("froid", 0.60)], "laque")
ob("n2-objets-cuisine", "Objets de cuisine", "decoration")
bouilloire("B", 9.27, 3.42, Z + 0.90)
cafetiere("B", 9.26, 3.14, Z + 0.90)
pot_ustensiles("B", 9.29, 2.47, Z + 0.90)
assiettes("B", 9.32, 3.40, Z + 1.48, 6, 0.10)
vaisselle("B", 9.32, 3.08, Z + 1.83, 4)
ph("B", "wooden_cutting_board", (9.05, 0.68, Z + 0.90), 0.1)
bouteille("B", 9.35, 1.44, Z + 0.90)
bouteille("B", 9.34, 1.34, Z + 0.90, "ocre", 0.25, 0.032)
moulin("B", 9.26, 1.40, Z + 0.90)
for y, h, r in ((2.86, 0.19, 0.052), (2.74, 0.145, 0.050), (2.625, 0.11, 0.048)):
    bocal("B", 9.35, y, Z + 0.90, h, r)
savon("B", 7.15, 0.66, Z + 0.90, "ceram")
ph("B", "wooden_bowl_01", (6.78, 0.80, Z + 0.90), 0.4, 0.9)
ph("B", "food_pears_asian_01", (6.76, 0.80, Z + 0.952), 0, 1.1)
vaisselle("B", 6.56, 0.66, Z + 1.83, 5)
assiettes("B", 6.68, 0.68, Z + 1.48, 8, 0.11)
assiettes("B", 6.93, 0.68, Z + 1.48, 6, 0.10)
ph("B", "potted_plant_04", (6.62, 0.68, Z + 2.18), 0, 0.8)
ph("B", "ceramic_vase_01", (6.92, 0.68, Z + 2.18), 0, 0.6)

# ---------------------------------------------------------------- entrée
ob("n2-vestiaire", "Grand vestiaire de l’entrée", "mobilier", usage=vol(1.60, 0.53, 2.40))
with place(2, 7.10, 4.05):
    placard("B", Z, 1.60, 0.55, 2.40, 4, jusqu_a=H)
ob("n2-placard-entree", "Placard d’entrée : manteaux, chaussures, bagages", "mobilier", usage=vol(1.23, 0.60, 2.40))
with place(2, 9.45, 3.69):
    placard("B", Z, 1.23, 0.62, 2.40, 3, jusqu_a=H)
ob("n2-chaussures", "Meuble à chaussures et vide-poches", "mobilier", usage=vol(0.96, 0.33, 0.95))
with place(2, 5.48, 4.05):
    placard("B", Z, 0.96, 0.35, 0.95, 2, poignees=False)
    box("B", "chene", (-0.005, -0.36, Z + 0.95), (0.965, 0, Z + 0.975), skip="N")
ob("n2-objets-entree", "Vide-poches et vase", "decoration")
ph("B", "wooden_bowl_01", (4.76, 4.22, Z + 0.975), 0.3, 0.7)
ph("B", "ceramic_vase_01", (5.27, 4.21, Z + 0.975), 0, 0.7)
ob("n2-tableau-entree", "Tableau de l’entrée", "decoration")
pic("B", "art3", (5.00, 4.05, Z + 1.55), 0.62, 0.44, "N")
ob("n2-banc-entree", "Banc d’entrée", "mobilier", usage=vol(1.55, 0.35, 0.40))
with place(3, 9.45, 6.35):
    box("B", "chene", (0, -0.40, Z + 0.42), (1.55, 0, Z + 0.46), skip="N")
    for x in (0, 0.76, 1.52):
        box("B", "chene", (x, -0.40, Z), (x + 0.03, 0, Z + 0.42), skip="NB")
    box("B", "chene", (0.03, -0.38, Z + 0.20), (1.52, 0, Z + 0.22), skip="NEW")
    for a, b in ((0.02, 0.77), (0.78, 1.53)):
        soft("B", "linvert", ((a + b) / 2, -0.20, Z + 0.485), (b - a, 0.38, 0.05), 0.02, 0.005, 10)
    solid("B", 0, -0.40, 1.55, 0, 0, 0.5)
    panier("B", (0.12, -0.36, Z + 0.222), (0.62, -0.05, Z + 0.39))
ob("n2-pateres", "Patères", "mobilier")
with place(3, 9.45, 6.42):
    box("B", "chene", (0, -0.025, Z + 1.60), (0.94, 0, Z + 1.72), skip="N")
    for i in range(6):
        x = 0.08 + i * 0.156
        sweep("B", "noir", [(x, -0.02, Z + 1.65), (x, -0.07, Z + 1.64), (x, -0.08, Z + 1.69)], 0.006, 8)
    manteau("B", 0.24, -0.13, Z + 1.66, "linocre", 0, 0.78, 0.92)
    manteau("B", 0.70, -0.13, Z + 1.66, "bleu", 0, 0.72, 0.92)
ob("n2-plante", "Plante", "decoration")
ph("B", "potted_plant_01", (6.35, 6.18, Z), 1.1, 0.85, 0.12)
solid("B", 6.18, 6.0, 6.52, 6.36)
ob("n2-tapis-entree", "Tapis d’entrée", "decoration")
box("B", "joint", (7.30, 5.55, Z), (8.60, 6.40, Z + 0.012), skip="B", lm=1)

# ---------------------------------------------------------------- salle d'eau, WC
ob("n2-salle-bain", "Douche 91 × 120 et double vasque 120", "sanitaire", usage=dict(douche=1, vasque=2))
with place(0, 1.89, 6.50):
    douche("B", Z, 0.91, 1.20, [(0.56, -1.20, 0.91, -1.20)], 0.50, niche=0.03)
with place(2, 3.57, 4.45):
    vasque("B", Z, 1.20, 2, 0.46, puissance=12)
ob("n2-placard-salle-bain", "Placard à linge de la salle d’eau, dans l’épaisseur de la cage", "mobilier", usage=vol(0.73, 0.36, 2.10))
with place(2, 4.41, 4.05):
    placard("B", Z, 0.73, 0.38, 2.10, 2, jusqu_a=HE)
ob("n2-seche-serviettes", "Échelle porte-serviettes de la salle d’eau", "equipement")
with place(1, 1.89, 4.55):
    porte_serviettes("B", Z, 0.50, 0.55, 12, "linblanc")
ob("n2-wc-cuvette", "WC indépendant", "sanitaire", usage=dict(wc=1))
with place(1, 3.20, 6.08):
    wc_mural("B", Z, 0.84)
ob("n2-wc-lave-mains", "Lave-mains", "sanitaire")
with place(0, 3.88, 6.50):
    lave_mains("B", Z, 0.36, 0.20)
ob("n2-gaine-technique", "Colonne technique", "cloison")
a, b, c, d = BAT["plan"]["gaine_technique"]["n2"]
box("B", "mur", (a, b, Z), (c, d, Z + HE), skip="NSTB", lm=1)
solid("B", a, b, c, d, 0, H)
for x, y, p in ((3.30, 5.10, 15), (2.32, 5.85, 14), (3.85, 5.95, 16), (1.25, 5.20, 30)):
    ob(f"n2-spot-{round(x * 100)}-{round(y * 100)}", "Spot étanche", "eclairage")
    spot("B", x, y, Z + HE, p)

# ---------------------------------------------------------------- cellier, buanderie, distribution
ob("n2-lave-linge", "Lave-linge et sèche-linge superposés", "electromenager", usage=dict(lave_linge=1, seche_linge=1))
with place(0, 0.55, 6.50):
    colonne_linge("B", Z, 0.61, 0.62)
ob("n2-refrigerateur-2", "Second réfrigérateur-congélateur", "electromenager", usage=dict(refrigerateur=1))
with place(0, 1.18, 6.50):
    refrigerateur("B", Z, 0.61, 0.62)
ob("n2-cellier-etageres", "Étagères du cellier", "mobilier", usage=vol(0.70, 0.33, 2.1))
with place(1, 0.55, 4.47):
    etageres("B", Z, 0.70, 0.33, (0.35, 0.80, 1.20, 1.60, 2.00))
    panier("B", (0.06, -0.31, Z + 0.822), (0.36, -0.03, Z + 1.06), "lin")
    for i, m in enumerate(("bleu", "blanc", "vert", "rouge", "blanc")):
        rbox("B", m, (0.06 + i * 0.11, -0.26, Z + 1.222), (0.13 + i * 0.11, -0.13, Z + 1.45), 0.012)
    linge_plie("B", 0.20, -0.17, Z + 1.622, 3)
    linge_plie("B", 0.50, -0.17, Z + 1.622, 8, 2)
aspirateur("B", 0.72, 4.66, Z, False)  # sous l'étagère basse
ob("n2-distribution", "Collecteur du plancher chauffant, vannes et tableau du logement 2", "equipement", usage=dict(technique=True))
with place(3, 1.80, 5.45):
    trappe("B", 0.05, 0.70, Z + 0.30, Z + 0.90)
    rbox("B", "blanc", (0.05, -0.08, Z + 1.30), (0.70, 0, Z + 1.85), 0.01)
    for k in range(3):
        box("B", "noir", (0.09, -0.083, Z + 1.36 + k * 0.16), (0.66, -0.08, Z + 1.44 + k * 0.16), skip="N", lm=0.3)

# ---------------------------------------------------------------- éclairage et régulation
for x, y, p in ((2.10, 3.45, 10), (3.10, 2.20, 9), (1.90, 1.75, 9), (4.30, 2.62, 8), (5.80, 2.62, 8), (8.10, 2.20, 11), (7.50, 1.55, 11), (7.70, 5.55, 11), (6.20, 5.50, 10), (5.00, 5.70, 9), (8.90, 5.30, 8)):
    ob(f"n2-spot-{round(x * 100)}-{round(y * 100)}", "Spot", "eclairage")
    spot("B", x, y, cB, p)
ob("n2-spot-760-360", "Spot du pied de l’escalier", "eclairage")
spot("B", 7.60, 3.60, Z + HE, 11)
ob("n2-balisage", "Balisage de nuit, au pied de l’escalier", "eclairage")
with place(3, 8.13, 3.40):
    balise("B", Z)
ob("n2-detecteur-fuite", "Détecteur de fuite du cellier", "equipement")
detecteur_fuite("B", 1.17, 5.76, Z)
ob("n2-thermostats", "Thermostats d’ambiance, un par zone de chauffage", "equipement")
for k, x, y in ((3, XS, 3.07), (0, 5.36, YS), (1, 4.50, 5.645)):
    with mural("B", k, x, y, 1.45):
        thermostat("B", Z)
appareillage("B", [
    ("i", 0, 7.13, 6.50, 1.10, 2), ("i", 0, 8.17, YS, 1.10, 2), ("i", 3, 8.13, 3.22, 1.10, 2), ("i", 2, 3.80, iy0, 1.10, 2), ("i", 1, 4.50, 5.645, 1.10, 1), ("i", 0, 1.69, 4.36, 1.10, 1),
    ("p", 3, 9.45, 2.76, 1.12, 2, 0.008), ("p", 3, 9.45, 3.28, 1.12, 2, 0.008), ("p", 2, 6.80, 0.55, 1.12, 2, 0.008), ("p", 3, XS, 3.70, 0.30, 1), ("p", 0, 2.45, 4.36, 0.95, 3), ("p", 1, 0.55, 3.50, 0.30, 2), ("p", 2, 3.80, iy0, 0.30, 1), ("p", 2, 6.36, iy0, 0.30, 1), ("p", 0, 6.80, 6.50, 0.30, 1),
    ("p", 2, 2.22, 4.45, 1.10, 1), ("p", 1, 0.55, 5.30, 1.10, 2),
])
ob("n2-wifi", "Point d’accès Wi-Fi du 2e", "equipement")
point_wifi("B", (5.62, 5.55, cB))
ob("n2-ventilation", "Bouches d’extraction et de soufflage", "equipement")
for x, y in ((2.75, 5.30), (4.10, 6.25), (1.50, 4.85)):  # extraction dans les pièces d'eau
    bouche_vmc("B", x, y, Z + HE)
for x, y in ((2.90, 4.36), (7.66, YS)):  # soufflage du salon, depuis le faux plafond de la salle d'eau ; extraction de la cuisine, par le faux plafond du pied de l'escalier
    with place(0, x, y):
        grille_air("B", 0, Z + 2.53)
ob("n2-coffre-ventilation", "Faux plafond et coffre du conduit de la cuisine, de l’escalier à la salle d’eau", "equipement")
box("B", "mur", (4.50, 4.05, Z + HE), (5.50, 4.36, cB), skip="TWSE", grp="plaf", lm=0.8)
XN = CLO["n2-cage-escalier-nord"]["rect"][2]
box("B", "mur", (SX, YS + 0.09, Z + HE), (8.13, 4.05, cB), skip="TSEN", grp="plaf", lm=1)
rect("B", "mur", (8.13, 4.05, Z + HE), (-1, 0, 0), (0, 0, 1), 8.13 - XN, cB - Z - HE, grp="plaf")
for i, (x, y) in enumerate(((2.90, 2.95), (6.85, 2.30), (6.95, 5.60))):
    ob(f"n2-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("B", x, y, cB)
a, b, c, d = BAT["plan"]["gaine_technique"]["n2"]
PLINTHES["B"] += [("y", a, b, d, "O"), ("y", c, b, d, "E")]
plinthes("B")
