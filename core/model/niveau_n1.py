"""1er étage, logement 1 : une chambre 160, une chambre à deux lits, une salle de bains, un WC séparé, séjour-cuisine pour six de plain-pied sur la terrasse.

Peu de meubles, le long des murs ou creusés dedans ; les passages principaux font 90 cm et plus. Le WC est au bout du dégagement, contre la colonne
technique : sa place est rendue à la salle de bains, dont la buanderie se range dans une alcôve.
Le chêne clair fait le caractère du logement : un mur de lames au séjour, qui prend l'écran et la porte de la chambre 1, et une tête de lit d'un mur à l'autre dans les deux chambres.
"""
from equipements import *
from gros_oeuvre import *

Z, H = zA, cA - zA
_alea = random.getstate()
HE = 2.40  # faux plafond des pièces d'eau
vol = lambda *d: dict(rangement=True, rangement_m3=round(float(np.prod(d)), 2))

# ---------------------------------------------------------------- gros œuvre et menuiseries
coque("A", S=S1, N=N1, E=E1)
for c in CLO:
    if zone_de(c) == "A":
        cloison(c)
sols("A")
plafonds("A")
rect("A", "plafond", (3.49, 3.69, Z + HE), (1, 0, 0), (0, 0, 1), 0.82, H - HE, grp="plaf")  # retombée du faux plafond du dégagement : la ventilation y passe
F("A", "n1-sol-parquet", ix0, 0.2, W - 0.02, iy1)
for k, (a, b, c, d) in enumerate(S1):
    ob(f"n1-porte-fenetre-{k + 1}", f"Porte-fenêtre sud {k + 1}", "porte")
    frenchdoor("A", ("fa", "fb", "fc")[k], a, b, Z, d)
RID = [((1.23, 3.09), [(1.27, 1.67), (2.65, 3.05)]), ((4.43, 5.91), [(5.46, 5.87)]), ((6.82, 8.24), [(6.86, 7.23)])]
for k, (tr, pan) in enumerate(RID):
    ob(f"n1-rideaux-{k + 1}", f"Rideaux de la porte-fenêtre {k + 1}", "decoration")
    rideaux("A", tr, pan, Z, Z + 2.42, 0.605)
a, b, c, d = E1[0]
ob("n1-porte-terrasse", "Porte d’entrée du logement 1, sur la terrasse", "porte")
box("A", "calcaire", (ix1, a, Z), (W, b, Z + 0.012), skip="BNS")
with place(3, W - 0.26, b):
    porte_entree("A", "ea", b - a, d - c, Z, 1, 78, depoli=True)  # verre dépoli, comme au 2e : du passage partagé avec le voisin, on ne voit pas le séjour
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
# mur d'écran : lames de chêne de 11 à 12 cm, de la façade au dégagement et du sol au plafond ; l'écran y affleure, la porte de la chambre 1 y est prise sans encadrement
YM, XE = 1.62, 0.615  # axe de l'écran et du canapé ; demi-largeur de la réserve de l'écran, jeu de 5 mm compris
LAMES_N1 = [(0.552, YM - XE, 4, [(0.006, H - 0.006)]), (YM - XE, YM + XE, 10, [(0.006, 0.795), (1.511, H - 0.006)]), (YM + XE, 2.826, 5, [(0.006, H - 0.006)]), (2.826, 3.474, 6, [(2.014, H - 0.006)]), (3.474, 3.687, 2, [(0.006, H - 0.006)])]
ob("n1-mur-ecran", "Mur d’écran en lames de chêne, du sol au plafond", "revetement")
with place(1, 3.49, 0):
    parement_lames("A", Z, H, LAMES_N1, reserve=(YM - XE, YM + XE, 0.795, 1.511), rive=3.685)
ob("n1-porte-chambre1", "Porte de la chambre 1, prise dans les lames du mur d’écran", "porte")
with place(1, 3.49, 0):
    porte_lames("A", "a1", 2.80, 3.50, Z, 2.04, LAMES_N1, 3, (2.824, 3.476, 2.014))
ob("n1-porte-wc", "Porte du WC", "porte")
door("A", "a2", "x", 3.57, 4.23, 5.215, Z, 2.04, 0, -86, open0=False, verrou=1)
ob("n1-porte-salle-eau", "Porte de la salle de bains", "porte")
door("A", "a3", "y", 4.40, 5.11, 3.445, Z, 2.04, 1, -86, open0=False, verrou=-1)  # vers la salle de bains ; ouverte, elle se range devant la colonne technique
ob("n1-porte-chambre2", "Porte de la chambre 2", "porte")
door("A", "a4", "y", *CLO["n1-cloison-degagement"]["passages"][0][:2], 4.355, Z, 2.04, 1, 175, plaque=True)  # charnière au nord : ouverte, elle se range à plat contre le mur, hors de l'allée entre les lits

# ---------------------------------------------------------------- séjour
# un canapé droit face à l'écran, un fauteuil ; on passe devant le canapé jusqu'à la porte-fenêtre
ob("n1-canape", "Canapé convertible trois places, face à l’écran", "mobilier", usage=dict(places_salon=3, couchages=2, permanent=False, literie="convertible 140 × 200"))
sofa("A", 5.94, YM, Z, -pi / 2, 1.92, "sofa", [("linvert", -0.62, 0.46, 0.10), ("teddy", 0.60, 0.45, -0.10)], 0.86, 3, (0.11, 0.11), plaid=("tartan", (0.44, 1.20), (0.62, -0.10, pi / 2)))
solid("A", 5.51, YM - 0.96, 6.37, YM + 0.96, 0, 0.85)
ob("n1-fauteuil", "Fauteuil", "mobilier", usage=dict(places_salon=1))
sofa("A", 4.42, 2.42, Z, 0.55, 0.76, "linvert", [("linocre", 0.0, 0.42, 0.06)], 0.76, 1, (0.09, 0.09))
solid("A", 4.02, 2.02, 4.82, 2.82, 0, 0.85)
ob("n1-tapis-salon", "Tapis du salon", "decoration")
rug("A", "berbere", 3.98, 0.80, 5.78, 2.44, Z)
ob("n1-table-basse", "Table basse ronde de 58 cm, en chêne", "mobilier")
table_ovale("A", 4.67, 1.42, 0.58, 0.58, Z + 0.012, 0.39)
solid("A", 4.38, 1.13, 4.96, 1.71, 0, 0.45)
ob("n1-objets-table-basse", "Objets de la table basse", "decoration")
for k, (dx, dy, w, p, h, an) in enumerate(((0, 0, 0.030, 0.225, 0.290, 0.16), (0.006, 0.004, 0.022, 0.20, 0.255, 0.34))):
    livre("A", (4.57 + dx, 1.42 + dy, Z + 0.402 + 0.030 * k), w, p, h, (37, 21)[k], couche=an)
ph("A", "wooden_bowl_01", (4.80, 1.50, Z + 0.402), 0.4, 0.45)
ob("n1-meuble-tv", "Caisson bas suspendu sous l’écran, du même chêne que le mur", "mobilier", usage=vol(1.23, 0.29, 0.26))
with place(1, 3.49, YM - XE):  # exactement la largeur de l'écran, joints alignés ; rien dessous ni dessus
    box("A", "chene", (0, -0.34, Z + 0.34), (2 * XE, -0.045, Z + 0.60), skip="NS")
    fond("A", 0, 2 * XE, Z + 0.34, Z + 0.60, -0.3395)
    for i in range(2):
        facade("A", "chene", i * XE, (i + 1) * XE, Z + 0.34, Z + 0.60, -0.36)
    solid("A", 0, -0.36, 2 * XE, 0, 0, 0.7)
ob("n1-ecran", "Écran de 140 cm au nu des lames, face au canapé", "equipement")
with place(1, 3.49, 0):
    ecran("A", YM, Z + 0.80, 1.22)
ob("n1-plante-salon", "Plante du salon", "decoration")
ph("A", "potted_plant_01", (3.79, 0.80, Z), 0.6, 0.70, 0.14)
solid("A", 3.62, 0.63, 3.96, 0.96)
ob("n1-appliques-salon", "Appliques du salon", "eclairage")
for x in (4.62, 6.60):
    with place(0, x, 3.69):
        applique("A", Z + 1.62)
ob("n1-tableau-salon", "Tableau du salon", "decoration")
pic("A", "art1", (5.61, 3.69, Z + 1.62), 1.06, 0.72, "S")

# ---------------------------------------------------------------- repas : table ronde pour six, des chaises tout autour, aucune banquette
TX_, TY_ = 8.05, 1.80
ob("n1-table-repas", "Table ronde de 130 cm et six chaises", "mobilier", usage=dict(places_table=6))
table_ronde("A", TX_, TY_, 1.30, Z)
for i in range(6):
    q = i * pi / 3
    part(f"chaise-{i + 1}", "chaise", "mobilier")
    chair("A", TX_ + 0.76 * math.cos(q), TY_ + 0.76 * math.sin(q), Z, q - pi / 2, "lin", 0.50)
part(None)
ob("n1-coupe-table", "Coupe de poires sur la table", "decoration")
ph("A", "wooden_bowl_01", (TX_, TY_, Z + 0.75), 0.4, 0.9)
ph("A", "food_pears_asian_01", (TX_ - 0.02, TY_, Z + 0.802), 0, 1.1)
ob("n1-suspension-1", "Suspension au centre de la table", "eclairage")
pendant("A", TX_, TY_, Z + 1.50, cA, 0.32, "noir")  # 64 cm : la moitié de la table
ob("n1-prise-table", "Prise de sol sous la table, pour l’appareil à raclette", "equipement")
prise_sol("A", TX_ + 0.22, TY_, Z)  # entre deux branches du pied : on ne la voit pas, on ne bute pas dedans
ob("n1-gaine-cuisine", "Gaine de la chute des cuisines", "cloison")
box("A", "mur", (9.33, 0.55, Z), (9.45, 0.67, cA), skip="SETB", lm=1)
ob("n1-tableau-repas", "Tableau du coin repas", "decoration")
pic("A", "art2", (ix1, TY_, Z + 1.62), 0.95, 0.60, "W")

# ---------------------------------------------------------------- entrée
ob("n1-vestiaire", "Vestiaire de l’entrée, 42 cm de profondeur ; tableau électrique derrière la porte du nord", "mobilier", usage=vol(0.45, 0.40, 2.40))
with place(3, 9.45, 3.66):
    placard("A", Z, 0.90, 0.42, 2.40, 2, jusqu_a=H)
ob("n1-tableau-electrique", "Tableau électrique du logement 1, dans le vestiaire de l’entrée", "equipement", usage=dict(technique=True))  # une moitié de placard lui est réservée, du sol au plafond, sans eau
with place(3, 9.45, 3.64):  # à 2 cm de la joue du placard
    tableau_elec("A", Z + 0.20, 0.36, 0.60, 3, 0.10)
ob("n1-tapis-entree", "Tapis-brosse encastré dans la pierre de l’entrée", "decoration")
tapis_brosse("A", 8.80, 3.81, 9.40, 4.71, Z)
ob("n1-banc-entree", "Banc d’entrée à lattes, chaussures sur deux claies, patères des grands et des petits", "mobilier", usage=vol(0.66, 0.33, 0.40))
with place(3, 9.45, 5.54):
    banc_chaussures("A", Z, 0.66, 0.35, 0.45)
    for h in (1.65, 1.20):  # la rangée du bas est à la main d'un enfant
        pateres("A", 0.63, Z + h, 3)
    manteau("A", 0.105, -0.062, Z + 1.648, "toilebleue", 0.68, 1)

# ---------------------------------------------------------------- cuisine en L
ob("n1-cuisine", "Cuisine en L : lave-vaisselle, four, micro-ondes, réfrigérateur 178 cm", "mobilier",
   usage=dict(lave_vaisselle=1, micro_ondes=1, four=1, refrigerateur=1, plan_travail_m=2.2, rangement=True, rangement_m3=2.0))
with place(1, 7.09, 4.06):
    lineaire("A", Z, H, [("froid", 0.60), ("tiroirs", 0.64), ("four_plaque", 0.60), ("angle", 0.60)], "laquev", hauts=[(0.60, 1.24, "mo"), (1.84, 2.44, "meuble")], hotte=(1.24, 1.84))
with place(0, 7.69, 6.50):
    lineaire("A", Z, H, [("evier", 0.80), ("lv", 0.60), ("porte", 0.36)], "laquev", hauts=[(-0.25, 0.80, "meuble")], plan=(0.025, 1.76), joues=(False, True), retour=0.60, motif=(0.613, 0.095))
ob("n1-objets-cuisine", "Objets de cuisine", "decoration")
cafetiere("A", 7.27, 5.13, Z + 0.90)
pot_ustensiles("A", 7.24, 6.33, Z + 0.90)
ph("A", "wooden_cutting_board", (7.45, 6.33, Z + 0.90), 0.2)
savon("A", 8.42, 6.40, Z + 0.90, "ceram")

# ---------------------------------------------------------------- chambre 1
HT = 1.20  # hauteur des têtes de lit : les liseuses sont posées dessus, pas à cheval sur leur bord
ob("n1-ch1-lit", "Lit 160 de la chambre 1", "mobilier", usage=dict(couchages=2, permanent=True, literie="160 × 200"))
YL = 2.05  # axe du lit : le milieu du mur ; 54 cm libres côté fenêtre, 68 cm devant le placard
with place(0, -0.055, YL - 1.88):  # décalé d'un bloc : la couette et le plaid déjà simulés restent valables
    bed("A", 1.66, 1.88, Z, pi / 2, 1.6, 2.0, "linblanc", "tartan", head=False)
solid("A", ix0, YL - 0.83, 2.64, YL + 0.83, 0, 0.6)
ob("n1-ch1-tete", "Tête de lit : panneau de chêne d’un mur à l’autre", "mobilier")
with place(1, ix0, 0.55):
    panneau_tete("A", Z, 3.00, HT)
ob("n1-ch1-chevets", "Deux chevets suspendus et liseuses", "mobilier")
with place(1, ix0, 0):
    for y in (YL - 1.05, YL + 1.05):
        rbox("A", "chene", (y - 0.19, -0.32, Z + 0.40), (y + 0.19, -0.03, Z + 0.55), 0.005)
        box("A", "joint", (y - 0.17, -0.3205, Z + 0.470), (y + 0.17, -0.3195, Z + 0.474), skip="NEWTB", lm=0.2)
        liseuse("A", y, -0.05, Z + 1.12)
        solid("A", y - 0.19, -0.32, y + 0.19, 0, 0, 0.55)
    part("objets", "livre et verre d’eau", "decoration")
    livre("A", (3.07, -0.16, Z + 0.55), 0.026, 0.135, 0.20, 21, 1.45)
    verre_eau("A", 0.93, -0.13, Z + 0.55)
    part(None)
ob("n1-ch1-penderie", "Placard de la chambre 1, creusé dans la cloison, à deux portes coulissantes : penderie et étagères", "mobilier", usage=vol(1.50, 0.58, 2.35))
_a, _b, _h = CLO["n1-cloison-salle-eau"]["passages"][0]
_y1 = CLO["n1-cloison-placard-chambre1"]["rect"][1]
with place(0, _a, _y1):
    placard_coulissant("A", Z, _b - _a, _y1 - 3.552, _h - 0.004)  # battante, la première porte buterait dans le chevet, dans un sens comme dans l'autre
ob("n1-ch1-tableau", "Tableau", "decoration")
pic("A", "art3", (3.40, 1.70, Z + 1.55), 0.72, 0.52, "W")
ob("n1-ch1-tapis", "Tapis", "decoration")
rug("A", "teddy", 1.85, 1.07, 3.00, 3.03, Z)  # hors de l'arc de la porte

# ---------------------------------------------------------------- WC séparé, au bout du dégagement
ob("n1-wc-cuvette", "WC indépendant", "sanitaire", usage=dict(wc=1))
with place(0, 3.90, 6.50):
    wc_mural("A", Z, 0.82)
ob("n1-wc-lave-mains", "Lave-mains", "sanitaire")
with place(1, 3.49, 5.33):
    lave_mains("A", Z, 0.36, 0.20)

# ---------------------------------------------------------------- salle de bains de tout le logement : douche à l'ouest, vasques au nord, buanderie dans l'alcôve au sud, le milieu libre
ob("n1-salle-eau", "Douche sans marche 140 × 100, fermée par des parois de verre, et double vasque 120", "sanitaire", usage=dict(douche=1, vasque=2))
with place(1, 0.55, 5.10):
    douche("A", Z, 1.40, 1.00, [(0, 0, 0, -1.00), (0.70, -1.00, 1.40, -1.00)], 0.98, niche=0.28)  # une paroi de côté, une devant ; la porte entre les deux
with place(0, 1.585, 6.50):
    vasque("A", Z, 1.20, 2, 0.46, puissance=15, motif=(0.02, 0.30))  # la veine montait entre les robinets
ob("n1-porte-douche", "Porte vitrée de la douche", "porte")
with place(1, 0.55, 5.10):
    porte_douche("A", "da", 0.0065, 0.6935, -1.00, Z)
ob("n1-lave-linge", "Placard buanderie : lave-linge et sèche-linge superposés derrière la porte", "electromenager", usage=dict(lave_linge=1, seche_linge=1))
with place(2, 2.770, 3.64):
    placard_linge("A", "la", "n1-lave-linge", Z, 0.625, 0.67, HE - 0.004)
ob("n1-salle-eau-etageres", "Placard : linge de maison, produits et aspirateur", "mobilier", usage=vol(0.55, 0.62, 2.3))
with place(2, 3.348, 3.64):
    placard_menage("A", "ma", "n1-salle-eau-etageres", Z, 0.575, 0.67, HE - 0.004)
    box("A", "laque", (-0.05, -0.6495, Z), (0, 0, Z + HE - 0.004), skip="NEWTB", lm=0.6)  # joue fixe contre le mur : sans elle, la porte du placard butait sur la poignée de celle de la pièce
    facade("A", "laque", -0.05, 0, Z + 0.06, Z + HE - 0.004, -0.67)
    solid("A", -0.05, -0.67, 0, 0, 0, HE - 0.004)
ob("n1-seche-serviettes", "Échelle porte-serviettes, à côté de la douche", "equipement")
with place(1, 0.55, 4.41):
    porte_serviettes("A", Z, 0.60, 0.55, 11, "linblanc")
ob("n1-gaine-technique", "Colonne technique", "cloison")
a, b, c, d = BAT["plan"]["gaine_technique"]["n1"]
box("A", "mur", (a, b, Z), (c, d, Z + HE), skip="NETB", lm=1)
solid("A", a, b, c, d, 0, H)
ob("n1-distribution", "Collecteur du plancher chauffant et vannes du logement 1, dans la colonne technique", "equipement", usage=dict(technique=True))
with place(0, 2.83, b):
    trappe("A", 0, 0.54, Z + 0.30, Z + 0.85)
for x, y, p, i in ((1.15, 4.74, 14, "130-415"), (3.90, 5.66, 14, "262-405"), (1.05, 6.05, 14, "115-590"), (2.45, 5.10, 18, "245-555")):  # identifiants d'origine conservés
    ob(f"n1-spot-{i}", "Spot étanche", "eclairage")
    spot("A", x, y, Z + HE, p)

# ---------------------------------------------------------------- chambre 2 : deux lits de 90, un chevet commun, une allée de 90 cm dans l'axe de la porte
for i, nom, y in (("nord", "nord", 6.04), ("est", "sud", 4.24)):
    ob(f"n1-ch2-lits-{i}", f"Lit 90 × 190, au {nom}", "mobilier", usage=dict(couchages=1, permanent=True, literie="90 × 190"))
    _n = len(dense["A"])
    bed("A", 5.99, y, Z, -pi / 2, 0.9, 1.9, "linblanc", "teddy", head=False, cadre=0.01)  # laine claire aux deux lits, comme le tapis : une seule couleur dans la plus petite pièce
    for k in [k for k in range(len(dense["A"]) - 1, _n - 1, -1) if dense["A"][k][0] == "linvert"]:  # bed() pose un coussin vert : ici un oreiller suffit
        del dense["A"][k], dense_ob["A"][k]
    solid("A", 5.02, y - 0.46, 7.00, y + 0.46, 0, 0.6)
ob("n1-ch2-tete", "Tête de lit commune : panneau de chêne d’un mur à l’autre, éclairage indirect dans son chant", "mobilier")
with place(3, 7.00, iy1):
    panneau_tete("A", Z, 2.72, HT, bandeau=True)
    light("area", (1.36, -0.010, Z + HT - 0.004), (2.60, 0.014), 5, vers=(0, 0, 1))  # vers le haut : le mur et le plafond de la pièce la plus sombre
ob("n1-ch2-chevets", "Chevet commun suspendu et deux liseuses", "mobilier")
with place(3, 7.00, 5.34):
    rbox("A", "chene", (0, -0.33, Z + 0.40), (0.40, -0.03, Z + 0.55), 0.005)
    solid("A", 0, -0.33, 0.40, 0, 0, 0.55)
    for x in (-0.12, 0.52):
        liseuse("A", x, -0.05, Z + 1.12)
livre("A", (6.86, 5.22, Z + 0.55), 0.024, 0.115, 0.18, 33, 0.10)
verre_eau("A", 6.88, 5.02, Z + 0.55)
ob("n1-ch2-casiers", "Placard toute hauteur, dans l’angle derrière la porte de la chambre 2", "mobilier", usage=vol(0.56, 0.54, 2.45))
with place(2, 4.985, 3.78):
    placard("A", Z, 0.58, 0.555, H - 0.004, 1)
ob("n1-ch2-pateres", "Patères", "mobilier")
with place(1, 4.40, 5.93):
    box("A", "chene", (0, -0.022, Z + 1.48), (0.56, 0, Z + 1.58), skip="N")
    for i in range(4):
        x = 0.07 + i * 0.14
        sweep("A", "noir", [(x, -0.02, Z + 1.52), (x, -0.065, Z + 1.51), (x, -0.075, Z + 1.56)], 0.006, 8)
ob("n1-ch2-store", "Store occultant de la petite fenêtre nord", "decoration")
with place(0, N1[0][0] + 0.01, iy1):
    store("A", N1[0][1] - N1[0][0] + 0.04, cA - 0.01, 0.17, "lin")  # replié sous le plafond, au-dessus de la vitre : il ne prend aucun jour
ob("n1-ch2-tapis", "Tapis", "decoration")
rug("A", "teddy", 5.10, 4.80, 6.50, 5.48, Z)  # hors de l'arc de la porte

# ---------------------------------------------------------------- éclairage et régulation
for x, y, p, *i in ((4.05, 2.98, 10), (5.60, 3.00, 10), (5.25, 0.98, 9), (7.35, 2.98, 10), (7.30, 1.00, 8), (8.45, 3.95, 11), (8.05, 5.80, 12, "805-505"), (8.95, 5.80, 9, "895-520"), (3.90, 4.45, 10, "395-455"),
                    (2.95, 1.05, 8), (2.95, 2.65, 8), (1.35, 0.95, 6), (5.55, 5.14, 24, "520-445")):  # les deux de la cuisine sont à l'aplomb du bord du plan : le cuisinier n'y travaille plus dans son ombre
    ob(f"n1-spot-{i[0] if i else f'{round(x * 100)}-{round(y * 100)}'}", "Spot", "eclairage")  # identifiant d'origine conservé quand le spot est déplacé
    spot("A", x, y, Z + HE if x < 4.31 and y > 3.69 else cA, p)
ob("n1-balisage", "Balisage de nuit du dégagement", "eclairage")
with place(3, 4.31, 4.22):
    balise("A", Z)
ob("n1-detecteur-fuite", "Détecteur de fuite de la salle de bains", "equipement")
detecteur_fuite("A", 2.60, 6.36, Z)  # sous le meuble vasque, au pied du mur
ob("n1-thermostats", "Thermostats d’ambiance, un par zone de chauffage", "equipement")
for k, x, y in ((0, 6.90, 3.69), (3, 3.40, 2.62), (1, 4.40, 5.86)):
    with mural("A", k, x, y, 1.45):
        thermostat("A", Z)
appareillage("A", [
    ("i", 3, 9.45, 4.86, 1.142, 1), ("i", 3, 9.45, 4.86, 1.058, 1), ("i", 1, 3.49, 3.634, 1.10, 1, 0.045), ("i", 1, 3.49, 4.285, 1.142, 1), ("i", 1, 3.49, 4.285, 1.058, 1), ("i", 3, 3.40, 2.62, 1.10, 1), ("i", 3, 4.31, 4.28, 1.10, 1),
    ("p", 1, 7.09, 4.97, 1.12, 2, 0.008), ("p", 0, 9.05, 6.50, 1.12, 2, 0.008), ("p", 0, 5.98, 3.69, 0.30, 1), ("p", 1, 3.49, 1.52, 1.02, 3), ("p", 1, 3.49, 2.649, 0.30, 1, 0.045), ("p", 2, 5.99, 0.55, 0.30, 2), ("p", 3, 4.31, 3.92, 0.30, 1),
    ("u", 1, 0.55, YL - 1.05, 0.70, 1, 0.03), ("u", 1, 0.55, YL + 1.05, 0.70, 1, 0.03), ("p", 3, 3.40, 0.95, 0.30, 2), ("p", 1, 4.40, 5.68, 0.30, 1), ("u", 3, 7.00, 5.46, 0.70, 1, 0.03), ("u", 3, 7.00, 4.82, 0.70, 1, 0.03),
    ("p", 0, 2.72, 6.50, 0.90, 1, 0.012),
])
ob("n1-wifi", "Point d’accès Wi-Fi du 1er", "equipement")
point_wifi("A", (3.90, 3.92, Z + HE))
ob("n1-ventilation", "Bouches d’extraction et de soufflage", "equipement")
for x, y in ((3.90, 5.95), (0.95, 5.35)):  # extraction dans les pièces d'eau
    bouche_vmc("A", x, y, Z + HE)
for k, x, y, l in ((0, 2.75, 3.55, 0.36), (1, 4.40, 5.06, 0.36), (0, 3.90, 3.69, 0.50)):  # soufflage : chambre 1, chambre 2, séjour, depuis les faux plafonds voisins
    with place(k, x, y):
        grille_air("A", 0, Z + 2.52, l)
ob("n1-corniche", "Corniche du séjour : conduit d’extraction de la cuisine et éclairage indirect", "equipement")
box("A", "mur", (4.31, 3.44, Z + 2.43), (7.09, 3.69, cA), skip="TN", grp="plaf", lm=0.8)
with place(0, 6.90, 3.44):
    grille_air("A", 0, Z + 2.54, 0.24)
box("A", "lampe", (4.40, 3.610, Z + 2.418), (7.00, 3.635, Z + 2.43), skip="T", lm=0.2, grp="plaf")
light("area", (5.70, 3.58, Z + 2.41), (2.5, 0.05), 12)
for i, (x, y, z) in enumerate(((3.90, 4.86, Z + HE), (7.75, 3.55, cA), (4.95, 5.00, cA))):
    ob(f"n1-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("A", x, y, z)
a, b, c, d = BAT["plan"]["gaine_technique"]["n1"]
PLINTHES["A"] += [("x", b, a, c, "S"), ("y", a, b, d, "O"), ("x", 0.67, 9.33, 9.45, "N"), ("y", 9.33, 0.55, 0.67, "O")]  # colonne technique, gaine du coin repas
plinthes("A")
random.setstate(_alea)
for _ in range(880):  # autant de tirages qu'avant la refonte de l'étage : le fil du bois des étages suivants ne dépend pas de ce qui change ici
    random.random()
