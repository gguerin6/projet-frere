"""1er étage, logement 1 : chambre 160 avec salle d'eau, cabine de quatre couchages, séjour-cuisine de plain-pied sur la terrasse."""
from equipements import *
from gros_oeuvre import *

Z, H = zA, cA - zA
HE = 2.40  # faux plafond des pièces d'eau
vol = lambda *d: dict(rangement=True, rangement_m3=round(float(np.prod(d)), 2))

# ---------------------------------------------------------------- gros œuvre et menuiseries
coque("A", S=S1, N=N1, E=E1)
for c in CLO:
    if zone_de(c) == "A":
        cloison(c)
sols("A")
plafonds("A")
rect("A", "plafond", (3.49, 3.41, Z + HE), (1, 0, 0), (0, 0, 1), 0.82, H - HE, grp="plaf")  # retombée du faux plafond du dégagement : la ventilation y passe
F("A", "n1-sol-parquet", ix0, 0.2, W - 0.02, iy1)
for k, (a, b, c, d) in enumerate(S1):
    ob(f"n1-porte-fenetre-{k + 1}", f"Porte-fenêtre sud {k + 1}", "porte")
    frenchdoor("A", ("fa", "fb", "fc")[k], a, b, Z, d)
RID = [((1.23, 3.09), [(1.27, 1.67), (2.65, 3.05)]), ((4.43, 5.91), [(4.45, 4.52), (5.46, 5.87)]), ((6.82, 8.24), [(6.86, 7.23)])]
for k, (tr, pan) in enumerate(RID):
    ob(f"n1-rideaux-{k + 1}", f"Rideaux de la porte-fenêtre {k + 1}", "decoration")
    rideaux("A", tr, pan, Z, Z + 2.42, 0.605)
a, b, c, d = E1[0]
ob("n1-porte-terrasse", "Porte d’entrée du logement 1, sur la terrasse", "porte")
box("A", "granit", (ix1, a, Z), (W, b, Z + 0.012), skip="BNS")
with place(3, W - 0.26, b):
    porte_entree("A", "ea", b - a, d - c, Z, 1, 78)
a, b, c, d = E1[1]
ob("n1-fenetre-est", "Fenêtre est", "fenetre")
windowfix("A", "W", a, b, 3.86, d, W - 0.18)
solids += [[ix1, a, W - 0.12, b, c, 3.86], [W - 0.24, a, W - 0.12, b, 3.86, d]]
box("A", "chene", (W - 0.24, a, c), (W - 0.12, b, 3.86))
box("A", "chene", (ix1 - 0.02, a - 0.03, 3.84), (W - 0.24, b + 0.03, 3.86), skip="E")
rect("A", "mur", (ix1, b, Z), (0, -1, 0), (0, 0, 1), b - a, 3.84 - Z)  # sous la tablette, l'ancienne baie est refermée au nu du mur
PLINTHES["A"].append(("y", ix1, a, b, "O"))
a, b, c, d = N1[0]
ob("n1-fenetre-nord", "Petite fenêtre nord", "fenetre")
windowfix("A", "N", a, b, c, d, DP - 0.25)
box("A", "chene", (a + 0.001, iy1 - 0.05, c - 0.03), (b - 0.001, DP - 0.27, c + 0.006), skip="N")
with place(0, 0, DP - 0.28):
    poignee_fenetre("A", b - 0.03, (c + d) / 2)
ob("n1-porte-chambre1", "Porte de la chambre 1", "porte")
door("A", "a1", "y", 2.80, 3.50, 3.445, Z, 2.04, 1, -86)
ob("n1-porte-suite", "Porte de la salle d’eau de la chambre 1", "porte")
door("A", "a5", "x", 1.38, 2.02, 3.595, Z, 2.04, 0, 86)
ob("n1-porte-wc", "Porte du WC", "porte")
door("A", "a2", "y", 3.72, 4.42, 3.445, Z, 2.04, 0, -86, open0=False)
ob("n1-porte-salle-eau", "Porte de la salle d’eau", "porte")
door("A", "a3", "y", 4.91, 5.60, 3.445, Z, 2.04, 1, 86, open0=False)  # vers le dégagement : la double vasque est derrière
ob("n1-porte-chambre2", "Porte de la chambre 2", "porte")
door("A", "a4", "y", 4.55, 5.28, 4.355, Z, 2.04, 0, -86)
ob("n1-porte-placard-menage", "Porte du placard ménage", "porte")
door("A", "a6", "x", 3.52, 3.92, 5.785, Z, 2.04, 0, -86, open0=False)

# ---------------------------------------------------------------- séjour
# canapé d'angle : l'aile principale regarde l'écran, le retour longe le passage
ob("n1-canape-2", "Canapé d’angle, aile principale : trois places face à l’écran", "mobilier", usage=dict(places_salon=3))
sofa("A", 6.565, 1.61, Z, -pi / 2, 1.90, "sofa", [("linvert", -0.40, 0.46, 0.06), ("teddy", 0.62, 0.45, -0.10)], 0.87, (0.66, 0.55, 0.55), (0, 0), angle="g")
solid("A", 6.13, 0.66, 7.00, 2.56, 0, 0.85)
ob("n1-canape", "Canapé d’angle, retour convertible : un tiroir-lit comble l’angle", "mobilier", usage=dict(places_salon=2, couchages=2, permanent=False, literie="convertible 140 × 200"))
sofa("A", 5.375, 2.16, Z, 0, 1.51, "sofa", [("linocre", -0.02, 0.47, 0.05), ("teddy", 0.40, 0.43, -0.09)], 0.80, 2, (0.10, 0), plaid=("tartan", (0.44, 1.20), (-0.60, -0.10, pi / 2)))
solid("A", 4.62, 1.76, 6.13, 2.56, 0, 0.85)
ob("n1-tapis-salon", "Tapis du salon", "decoration")
rug("A", "berbere", 4.12, 0.72, 6.22, 2.02, Z)
ob("n1-table-basse", "Table basse ovale 88 × 52, en chêne", "mobilier")
table_ovale("A", 5.30, 1.21, 0.88, 0.52, Z + 0.012, 0.39)
solid("A", 4.86, 0.95, 5.74, 1.47, 0, 0.45)
ob("n1-objets-table-basse", "Objets de la table basse", "decoration")
for k, (dx, dy, w, p, h, an) in enumerate(((0, 0, 0.030, 0.225, 0.290, 0.16), (0.006, 0.004, 0.022, 0.20, 0.255, 0.34))):
    livre("A", (5.12 + dx, 1.25 + dy, Z + 0.402 + 0.030 * k), w, p, h, (37, 21)[k], couche=an)
ph("A", "wooden_bowl_01", (5.50, 1.16, Z + 0.402), 0.4, 0.62)
tasse("A", 5.33, 1.05, Z + 0.402, 0.8)
ob("n1-meuble-tv", "Console suspendue sous l’écran, trois poufs dessous", "mobilier", usage=vol(1.48, 0.34, 0.26))
with place(1, 3.49, 1.02):
    box("A", "chenefonce", (0, -0.34, Z + 0.40), (1.48, 0, Z + 0.66), skip="NS")
    fond("A", 0, 1.48, Z + 0.40, Z + 0.66, -0.3395)
    for i in range(3):
        facade("A", "chenefonce", i * 1.48 / 3, (i + 1) * 1.48 / 3, Z + 0.40, Z + 0.66, -0.36)
    solid("A", 0, -0.42, 1.48, 0, 0, 0.7)
ob("n1-pouf", "Trois poufs rangés sous la console", "mobilier", usage=dict(places_salon=3))
for y, m in ((1.27, "linvert"), (1.76, "linocre"), (2.25, "teddy")):
    pouf("A", 3.71, y, Z, 0.40, m, 0.375)
ob("n1-ecran", "Écran mural de 140 cm, face au canapé", "equipement")
with place(1, 3.49, 0):
    ecran("A", 1.76, Z + 0.80, 1.22)
ob("n1-vase-meuble-tv", "Vase", "decoration")
ph("A", "ceramic_vase_01", (3.66, 2.38, Z + 0.66), 0, 0.55)
ob("n1-plante-salon", "Plante du salon", "decoration")
ph("A", "potted_plant_01", (3.79, 0.83, Z), 0.6, 0.70, 0.14)
solid("A", 3.62, 0.66, 3.96, 1.00)
ob("n1-appliques-salon", "Appliques du salon", "eclairage")
for x in (4.62, 6.10):
    with place(0, x, 3.41):
        applique("A", Z + 1.62, 8)
ob("n1-tableau-salon", "Tableau du salon", "decoration")
pic("A", "art1", (5.36, 3.41, Z + 1.62), 0.98, 0.66, "S")

# ---------------------------------------------------------------- repas : table pour huit
ob("n1-banquette", "Banquettes-coffres d’angle du coin repas", "mobilier", usage=dict(**vol(2.9, 0.42, 0.33)))
with place(3, 9.45, 2.70):
    banquette("A", Z, 2.15, 0.45, "linvert", 3)
with place(2, 9.00, 0.55):
    banquette("A", Z, 0.75, 0.45, "linvert", 1)
ob("n1-table-repas", "Table de repas 170 × 85, trois chaises et un tabouret", "mobilier", usage=dict(places_table=8))
table_seule("A", 8.475, 1.88, 1.68, 0.85, Z, pi / 2, chemin="lin")
for i, y in enumerate((1.34, 1.88, 2.42)):
    part(f"chaise-{i + 1}", "chaise", "mobilier")
    chair("A", 7.80, y, Z, pi / 2, "linvert", 0.48)
part("tabouret", "tabouret d’appoint, bout de table", "mobilier")
tabouret("A", 8.475, 2.60, Z)
part(None)
ob("n1-plante-table", "Plante de table", "decoration")
ph("A", "potted_plant_04", (8.47, 1.90, Z + 0.757), 0, 0.7)
for i, y in enumerate((1.45, 2.31)):
    ob(f"n1-suspension-{i + 1}", f"Suspension {i + 1}", "eclairage")
    pendant("A", 8.475, y, Z + 1.60, cA, 0.15, "noir", 26)
ob("n1-gaine-cuisine", "Gaine de la chute des cuisines", "cloison")
box("A", "mur", (9.33, 0.55, Z), (9.45, 0.67, cA), skip="SETB", lm=1)
ob("n1-tableau-repas", "Tableau du coin repas", "decoration")
pic("A", "art2", (ix1, 1.62, Z + 1.62), 0.95, 0.60, "W")

# ---------------------------------------------------------------- entrée
ob("n1-vestiaire", "Vestiaire de l’entrée", "mobilier", usage=vol(0.90, 0.58, 2.40))
with place(3, 9.45, 3.66):
    placard("A", Z, 0.90, 0.60, 2.40, 2, jusqu_a=H)
ob("n1-banc-entree", "Banc d’entrée, chaussures et patères", "mobilier", usage=vol(0.66, 0.33, 0.40))
with place(3, 9.45, 5.54):
    box("A", "chene", (0, -0.35, Z + 0.42), (0.66, 0, Z + 0.46), skip="N")
    for x in (0, 0.63):
        box("A", "chene", (x, -0.35, Z), (x + 0.03, 0, Z + 0.42), skip="NB")
    box("A", "chene", (0.03, -0.33, Z + 0.20), (0.63, 0, Z + 0.22), skip="NEW")
    soft("A", "linocre", (0.33, -0.175, Z + 0.485), (0.62, 0.33, 0.05), 0.02, 0.005, 10)
    box("A", "chene", (0, -0.025, Z + 1.60), (0.66, 0, Z + 1.72), skip="N")
    for i in range(4):
        x = 0.09 + i * 0.16
        sweep("A", "noir", [(x, -0.02, Z + 1.65), (x, -0.07, Z + 1.64), (x, -0.08, Z + 1.69)], 0.006, 8)
    solid("A", 0, -0.35, 0.66, 0, 0, 0.5)
    manteau("A", 0.25, -0.13, Z + 1.66, "linvert", 0, 0.76, 0.90)
    manteau("A", 0.57, -0.13, Z + 1.66, "linocre", 0, 0.66, 0.62)  # taille enfant : reste au-dessus de la commande d’éclairage
    panier("A", (0.10, -0.30, Z + 0.222), (0.54, -0.04, Z + 0.385))
ob("n1-plante", "Plante sur l’appui de la fenêtre est", "decoration")
ph("A", "potted_plant_04", (9.60, 5.80, 3.86), 0.5, 0.75)

# ---------------------------------------------------------------- cuisine en L
ob("n1-cuisine", "Cuisine en L : lave-vaisselle, four, micro-ondes, réfrigérateur 178 cm", "mobilier",
   usage=dict(lave_vaisselle=1, micro_ondes=1, four=1, refrigerateur=1, plan_travail_m=2.2, rangement=True, rangement_m3=3.05))
with place(1, 7.09, 3.46):
    lineaire("A", Z, H, [("mo", 0.60), ("froid", 0.60), ("tiroirs", 0.64), ("four_plaque", 0.60), ("angle", 0.60)], "laquev", hauts=[(1.20, 1.84, "meuble"), (2.44, 3.04, "meuble")], hotte=(1.84, 2.44))
with place(0, 7.69, 6.50):
    lineaire("A", Z, H, [("evier", 0.80), ("lv", 0.60), ("porte", 0.36)], "laquev", hauts=[(-0.25, 1.36, "meuble")], plan=(0.025, 1.76), joues=(False, True), retour=0.60)
ob("n1-objets-cuisine", "Objets de cuisine", "decoration")
bouilloire("A", 7.27, 4.82, Z + 0.90)
cafetiere("A", 7.27, 5.13, Z + 0.90)
pot_ustensiles("A", 7.24, 6.33, Z + 0.90)
ph("A", "wooden_cutting_board", (7.45, 6.38, Z + 0.90), 0.2)
ph("A", "wooden_bowl_01", (9.25, 6.22, Z + 0.90), 0.4, 0.9)
ph("A", "food_pears_asian_01", (9.23, 6.22, Z + 0.952), 0, 1.1)
bouteille("A", 7.19, 6.03, Z + 0.90)
bouteille("A", 7.20, 6.13, Z + 0.90, "ocre", 0.25, 0.032)
moulin("A", 7.28, 6.07, Z + 0.90)
for x, h, r in ((8.80, 0.19, 0.052), (8.92, 0.145, 0.050), (9.035, 0.11, 0.048)):
    bocal("A", x, 6.40, Z + 0.90, h, r)
savon("A", 8.42, 6.40, Z + 0.90, "ceram")

# ---------------------------------------------------------------- chambre 1
ob("n1-ch1-lit", "Lit 160 de la chambre 1", "mobilier", usage=dict(couchages=2, permanent=True, literie="160 × 200"))
bed("A", 1.66, 2.05, Z, pi / 2, 1.6, 2.0, "linblanc", "tartan", head=True)
solid("A", ix0, 1.22, 2.69, 2.88, 0, 0.6)
ob("n1-ch1-penderie", "Pont de lit : penderies, placards hauts, liseuses", "mobilier", usage=dict(rangement=True, rangement_m3=round(2 * 0.66 * 0.58 * 2.4 + 1.64 * 0.33 * 0.38, 2)))
with place(1, ix0, 0.57):
    pont_de_lit("A", Z, 0.66, 1.64, 0.66, H)
    part("objets", "livres et verre d’eau sur la tablette", "decoration")
    livre("A", (0.80, -0.08, Z + 1.085), 0.024, 0.135, 0.20, 21, 1.45)
    livre("A", (0.80, -0.08, Z + 1.109), 0.017, 0.12, 0.18, 6, 1.70)
    verre_eau("A", 0.96, -0.08, Z + 1.085)
    livre("A", (2.12, -0.08, Z + 1.085), 0.028, 0.14, 0.205, 40, 1.62)
    part(None)
ob("n1-ch1-tableau", "Tableau", "decoration")
pic("A", "art3", (3.40, 1.70, Z + 1.55), 0.72, 0.52, "W")
ob("n1-ch1-tapis", "Tapis", "decoration")
rug("A", "teddy", 2.15, 1.05, 3.20, 3.05, Z)

# salle d'eau de la chambre 1
ob("n1-suite-douche", "Douche 90 × 90 de la chambre 1", "sanitaire", usage=dict(douche=1))
with place(0, 0.55, 5.25):
    douche("A", Z, 0.90, 0.90, [(0, -0.90, 0.48, -0.90), (0.90, -0.40, 0.90, 0)], 0.42, niche=0.05)
ob("n1-suite-wc", "WC de la chambre 1", "sanitaire", usage=dict(wc=1))
with place(1, 0.55, 3.98):
    wc_mural("A", Z, 0.66)
ob("n1-suite-vasque", "Vasque de la chambre 1", "sanitaire", usage=dict(vasque=1, **vol(0.55, 0.38, 0.46)))
with place(0, 1.50, 5.25):
    vasque("A", Z, 0.55, 1, 0.40, joues=(True, False))
ob("n1-suite-seche-serviettes", "Échelle porte-serviettes de la chambre 1", "equipement")
with place(3, 2.05, 4.62):
    porte_serviettes("A", Z, 0.45, 0.75, 9)

# ---------------------------------------------------------------- WC et salle d'eau
ob("n1-wc-cuvette", "WC indépendant", "sanitaire", usage=dict(wc=1))
with place(1, 2.14, 4.07):
    wc_mural("A", Z, 0.86, "zellige")
ob("n1-wc-lave-mains", "Lave-mains", "sanitaire")
with place(0, 2.86, 4.50):
    lave_mains("A", Z, 0.36, 0.20)
ob("n1-salle-eau", "Douche 116 × 100 et double vasque", "sanitaire", usage=dict(douche=1, vasque=2))
with place(1, 0.55, 5.34):
    douche("A", Z, 1.16, 1.00, [(0.61, -1.00, 1.16, -1.00)], 0.58, niche=0.02)  # 62 cm entre le receveur et les machines : hors volume 2
with place(2, 3.12, 4.59):
    vasque("A", Z, 0.98, 2, 0.42, puissance=12, joues=(True, False))
ob("n1-lave-linge", "Lave-linge et sèche-linge superposés", "electromenager", usage=dict(lave_linge=1, seche_linge=1))
with place(0, 2.17, 6.50):  # 87 cm libres devant les hublots
    colonne_linge("A", Z, 0.60, 0.60)
ob("n1-salle-eau-etageres", "Étagères à linge et panier, entre la douche et les machines", "mobilier", usage=vol(0.56, 0.30, 1.9))
with place(0, 1.59, 6.50):
    etageres("A", Z, 0.56, 0.30, (0.45, 0.85, 1.25, 1.65, 2.02), montants=False)
    panier("A", (0.06, -0.28, Z + 0.002), (0.50, -0.02, Z + 0.40), "linblanc")
    for i, (x, h, n) in enumerate(((0.15, 0.872, 3), (0.42, 0.872, 2), (0.15, 1.272, 2), (0.42, 1.272, 3), (0.15, 1.672, 2))):
        linge_plie("A", x, -0.15, Z + h, 21 + i, n, 0.25)
    panier("A", (0.31, -0.26, Z + 1.672), (0.53, -0.04, Z + 1.83))
    for i, m in enumerate(("bleu", "blanc", "vert", "jaune")):
        rbox("A", m, (0.08 + i * 0.11, -0.24, Z + 0.472), (0.15 + i * 0.11, -0.12, Z + 0.70), 0.012)
ob("n1-buanderie", "Étendoir relevable au-dessus de la douche", "equipement", usage=dict(sechage_m=6))
for i in range(7):
    barre("A", (0.63, 5.47 + i * 0.135, Z + 2.22), (1.49, 5.47 + i * 0.135, Z + 2.22), "blanc", 0.007)
for x in (0.72, 1.40):
    barre("A", (x, 5.43, Z + 2.235), (x, 6.32, Z + 2.235), "noir", 0.008)
    for y in (5.56, 6.19):
        barre("A", (x, y, Z + 2.235), (x, y, Z + HE), "noir", 0.003, 4)
ob("n1-seche-serviettes", "Échelle porte-serviettes de la salle d’eau", "equipement")
with place(2, 2.12, 5.34):
    porte_serviettes("A", Z, 0.36, 0.55, 11, "linblanc")
ob("n1-gaine-technique", "Colonne technique", "cloison")
a, b, c, d = BAT["plan"]["gaine_technique"]["n1"]
box("A", "mur", (a, b, Z), (c, d, Z + HE), skip="NETB", lm=1)
solid("A", a, b, c, d, 0, H)
for x, y, p in ((1.30, 4.15, 15), (2.62, 4.05, 16), (1.15, 5.90, 14), (2.45, 5.55, 17)):
    ob(f"n1-spot-{round(x * 100)}-{round(y * 100)}", "Spot étanche", "eclairage")
    spot("A", x, y, Z + HE, p)

# ---------------------------------------------------------------- chambre 2 : quatre couchages face à face, allée de 1,06 m dans l'axe de la porte
ob("n1-ch2-lits-nord", "Lits superposés 90 × 190, au nord", "mobilier", usage=dict(couchages=2, permanent=True, literie="2 × 90 × 190 superposés"))
with place(0, 5.02, 6.50):
    superposes("A", Z, tete="E", echelle="O", couettes=("linvert", "linocre"))
ob("n1-ch2-lits-est", "Lits superposés 90 × 190, au sud", "mobilier", usage=dict(couchages=2, permanent=True, literie="2 × 90 × 190 superposés"))
with place(2, 7.00, 3.50):
    superposes("A", Z, tete="O", echelle="E", couettes=("linocre", "linvert"))
ob("n1-ch2-bacs", "Bacs à roulettes sous les lits bas", "mobilier", usage=vol(4 * 0.46, 0.70, 0.16))
with place(0, 5.02, 6.50):
    bacs_lit("A", Z, 0.56, 0.94, -0.97)
with place(2, 7.00, 3.50):
    bacs_lit("A", Z, 0.48, 0.94, -0.97)
ob("n1-ch2-casiers", "Quatre casiers individuels, au bout de l’allée", "mobilier", usage=vol(1.00, 0.43, 2.2))
with place(3, 7.00, 5.50):
    box("A", "chene", (0, -0.429, Z), (1.00, 0, Z + 2.30), skip="NBS")
    fond("A", 0, 1.00, Z, Z + 2.30, -0.4295)
    for i in range(2):
        for k in range(2):
            facade("A", ("laquev", "laque")[(i + k) % 2], i * 0.50, i * 0.50 + 0.50, Z + 0.06 + k * 1.12, Z + 1.18 + k * 1.12, -0.45)
            u = i * 0.50 + (0.45 if i == 0 else 0.05)
            cylindre("A", "laiton", (u, -0.45, Z + 0.72 + k * 0.90), (u, -0.472, Z + 0.72 + k * 0.90), 0.013, 10)
    solid("A", 0, -0.45, 1.00, 0, 0, 2.3)
ob("n1-ch2-etagere", "Rayonnage de la niche : bacs, livres et linge", "mobilier", usage=vol(0.60, 0.35, 2.2))
with place(2, 5.01, 3.50):
    etageres("A", Z, 0.60, 0.35, (0.05, 0.50, 0.95, 1.40, 1.85, 2.25))
    for x, h in ((0.16, 0.072), (0.44, 0.072), (0.30, 1.422)):
        panier("A", (x - 0.13, -0.32, Z + h), (x + 0.13, -0.03, Z + h + 0.26))
    livres("A", 0.05, 0.55, -0.30, Z + 0.522, 11)
    livres("A", 0.05, 0.36, -0.30, Z + 0.972, 12)
    linge_plie("A", 0.30, -0.17, Z + 1.872, 5)
ob("n1-ch2-pateres", "Patères et place pour deux valises, dans la niche", "mobilier")
with place(1, 4.40, 3.90):
    box("A", "chene", (0, -0.022, Z + 1.48), (0.56, 0, Z + 1.58), skip="N")
    for i in range(4):
        x = 0.07 + i * 0.14
        sweep("A", "noir", [(x, -0.02, Z + 1.52), (x, -0.065, Z + 1.51), (x, -0.075, Z + 1.56)], 0.006, 8)
ob("n1-ch2-bureau", "Bureau sous la fenêtre nord", "mobilier")
with place(0, 4.02, 6.50):
    rbox("A", "chene", (0, -0.45, Z + 0.72), (0.94, 0, Z + 0.75), 0.008)
    for x in (0.02, 0.88):
        rbox("A", "chene", (x, -0.43, Z), (x + 0.04, -0.39, Z + 0.72), 0.004)
    solid("A", 0, -0.45, 0.94, 0, 0, 0.8)
ob("n1-ch2-chaise", "Chaise de bureau", "mobilier")
chair("A", 4.69, 5.84, Z, pi, "linocre", 0.50)
ob("n1-ch2-lampe-bureau", "Lampe de bureau", "eclairage")
ph("A", "desk_lamp_arm_01", (4.16, 6.34, Z + 0.75), 0.4, 0.62)
ob("n1-ch2-store", "Store occultant de la petite fenêtre nord", "decoration")
with place(0, N1[0][0] - 0.05, iy1):
    store("A", N1[0][1] - N1[0][0] + 0.10, N1[0][3] + 0.05, 0.20, "lin")
ob("n1-ch2-tapis", "Tapis", "decoration")
rug("A", "tartan", 5.20, 4.62, 6.44, 5.38, Z)

# ---------------------------------------------------------------- placard ménage : entretien, distribution du logement
ob("n1-placard-menage", "Aménagement du placard ménage", "mobilier", usage=vol(0.46, 0.30, 0.70))
with place(0, 3.49, 6.50):
    etageres("A", Z, 0.46, 0.30, (1.84, 2.16), montants=False)
    for i, m in enumerate(("bleu", "blanc", "vert", "rouge")):
        rbox("A", m, (0.05 + i * 0.10, -0.24, Z + 1.862), (0.12 + i * 0.10, -0.12, Z + 2.09), 0.012)
aspirateur("A", 3.68, 6.24, Z)
ob("n1-distribution", "Collecteur du plancher chauffant, vannes et tableau du logement 1", "equipement", usage=dict(technique=True))
with place(1, 3.49, 5.90):
    trappe("A", 0.02, 0.56, Z + 0.30, Z + 0.85)
with place(0, 3.49, 6.50):  # tableau face à la porte, rien devant à cette hauteur
    rbox("A", "blanc", (0.03, -0.075, Z + 1.08), (0.43, 0, Z + 1.72), 0.01)
    for k in range(3):
        box("A", "noir", (0.06, -0.078, Z + 1.15 + k * 0.18), (0.40, -0.075, Z + 1.24 + k * 0.18), skip="N", lm=0.3)

# ---------------------------------------------------------------- éclairage et régulation
for x, y, p, *i in ((4.05, 2.98, 10), (5.60, 3.00, 10), (5.25, 0.98, 9), (7.35, 2.98, 10), (7.30, 1.00, 8), (8.45, 3.95, 11), (8.05, 5.05, 12), (8.95, 5.20, 9), (3.90, 4.62, 10, "395-455"),
                    (2.95, 1.05, 8), (2.95, 2.65, 8), (1.35, 0.95, 6), (5.95, 5.00, 24, "520-445"), (4.72, 5.05, 18, "570-520"), (4.70, 5.74, 18, "462-565")):
    ob(f"n1-spot-{i[0] if i else f'{round(x * 100)}-{round(y * 100)}'}", "Spot", "eclairage")  # identifiant d'origine conservé quand le spot est déplacé
    spot("A", x, y, Z + HE if x < 4.31 and y > 3.41 else cA, p)
ob("n1-balisage", "Balisage de nuit du dégagement", "eclairage")
with place(1, 3.49, 4.665):
    balise("A", Z)
ob("n1-detecteur-fuite", "Détecteur de fuite de la buanderie", "equipement")
detecteur_fuite("A", 1.98, 6.05, Z)
ob("n1-thermostats", "Thermostats d’ambiance, un par zone de chauffage", "equipement")
for k, x, y in ((0, 6.75, 3.41), (3, 3.40, 2.62), (1, 4.40, 5.42)):
    with mural("A", k, x, y, 1.45):
        thermostat("A", Z)
appareillage("A", [
    ("i", 3, 9.45, 4.90, 1.10, 2), ("i", 1, 3.49, 3.61, 1.10, 1), ("i", 1, 3.49, 4.665, 1.10, 2), ("i", 3, 3.40, 2.62, 1.10, 1), ("i", 0, 2.17, 3.55, 1.10, 1), ("i", 1, 4.40, 5.42, 1.10, 1),
    ("p", 1, 7.09, 4.97, 1.12, 2, 0.008), ("p", 0, 9.05, 6.50, 1.12, 2, 0.008), ("p", 0, 5.98, 3.41, 0.30, 1), ("p", 1, 3.49, 1.52, 1.02, 3), ("p", 1, 3.49, 2.70, 0.30, 1), ("p", 2, 5.99, 0.55, 0.30, 2), ("p", 3, 4.31, 4.05, 0.30, 1),
    ("u", 1, 0.55, 1.34, 1.17, 1, 0.0045), ("u", 1, 0.55, 2.76, 1.17, 1, 0.0045), ("p", 3, 3.40, 0.95, 0.30, 2), ("u", 0, 4.28, 6.50, 0.95, 2), ("p", 1, 4.40, 5.60, 0.30, 1),
    ("p", 3, 2.05, 4.76, 1.10, 1), ("p", 2, 3.26, 4.59, 1.10, 1),
])
ob("n1-wifi", "Point d’accès Wi-Fi du 1er", "equipement")
point_wifi("A", (3.90, 3.92, Z + HE))
ob("n1-ventilation", "Bouches d’extraction et de soufflage", "equipement")
for x, y in ((1.75, 4.45), (2.95, 3.90), (0.95, 5.62)):  # extraction dans les pièces d'eau
    bouche_vmc("A", x, y, Z + HE)
for k, x, y, l in ((0, 2.75, 3.55, 0.36), (1, 4.40, 4.92, 0.36), (0, 3.90, 3.41, 0.50)):  # soufflage : chambre 1, chambre 2, séjour, depuis les faux plafonds voisins
    with place(k, x, y):
        grille_air("A", 0, Z + 2.52, l)
ob("n1-corniche", "Corniche du séjour : conduit d’extraction de la cuisine et éclairage indirect", "equipement")
box("A", "mur", (4.31, 3.16, Z + 2.43), (7.09, 3.41, cA), skip="TN", grp="plaf", lm=0.8)
with place(1, 7.09, 3.285):
    grille_air("A", 0, Z + 2.54, 0.20)
box("A", "lampe", (4.40, 3.330, Z + 2.418), (7.00, 3.355, Z + 2.43), skip="T", lm=0.2, grp="plaf")
light("area", (5.70, 3.30, Z + 2.41), (2.5, 0.05), 12)
for i, (x, y, z) in enumerate(((3.90, 5.12, Z + HE), (7.75, 3.55, cA), (4.95, 5.00, cA))):
    ob(f"n1-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("A", x, y, z)
a, b, c, d = BAT["plan"]["gaine_technique"]["n1"]
PLINTHES["A"] += [("x", b, a, c, "S"), ("y", a, b, d, "O")]
plinthes("A")
