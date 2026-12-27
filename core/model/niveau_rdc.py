"""Rez-de-chaussée : garage, local à skis évolutif, local technique, garage et atelier de bricolage sous la terrasse, abri à vélos."""
from equipements import *
from atelier import *
from gros_oeuvre import *
from vehicules import voiture

STA = {v["id"]: v["rect"] for v in BAT["stationnement"]["voitures"]}
APP = BAT["appentis"]
LOC = BAT["local_evolutif"]
ATL = BAT["atelier"]
gx0, gx1 = GAR["x"]
gy0, gy1 = GAR["y"]
ge, gh = GAR["murs"], GAR["plafond"]
tx0, ty0, tx1, ty1 = ATL["rect"]
th = ATL["plafond"]
xs = tx0 - 0.06  # limite des matières entre garage et atelier, cachée par la cloison


# ---------------------------------------------------------------- gros œuvre
coque("G", S=SG, E=PG, jamb="betonmur")
ob("rdc-mur-est", "Mur est, face intérieure", "mur-exterieur")
wall("G", W - g_, ge, W, gy1 - ge, 0, gh, op=PG, neg=None, pos=[(ge, gy1 - ge, "betonmur")], ends=None, jamb=None, cap=False, coll=False)
for c in ("rdc-cloison-technique", "rdc-cloison-garage", "rdc-cloison-technique-est", "rdc-cloison-atelier"):
    cloison(c)
_k = dict(z0=0, z1=gh, ends=None, jamb="betonmur")
ob("rdc-garages-murs", "Murs des garages sous terrasse, face intérieure", "mur-exterieur")
_m = [(gx0, xs, "betonmur"), (xs, gx1 - ge, "mur")]
wall("G", gx0, gy0, gx1, gy0 + ge, op=GP, neg=None, pos=_m, **_k)
wall("G", gx0, gy1 - ge, gx1, gy1, neg=_m, pos=None, **_k)
wall("G", gx1 - ge, gy0 + ge, gx1, gy1 - ge, neg="mur", pos=None, **_k)
ob("rdc-garages-poutre", "Poutre béton supposée au droit du trumeau", "structure")
bx0, bx1 = GAR["poutre"]["x"]
box("G", "betonmur", (bx0, ge, GAR["poutre"]["sous_face"]), (bx1, gy1 - ge, gh), skip="TNS", grp="plaf", lm=1)
sols("G", extra=[("rdc-sol", (W - g_, PG[0][0], W, PG[0][1])), ("rdc-sol", (SG[0][0], 0.0, SG[0][1], g_)), *((i, (q[0], 0.0, q[1], ge)) for i, q in zip(("rdc-sol-garages", "rdc-sol-atelier"), GP))])
plafonds("G")
F("G", "rdc-sol", 0.3, 0.0, W, DP - g_)
F("G", "rdc-sol-garages", gx0 - g_, 0.0, xs, gy1 - ge)
F("G", "rdc-sol-atelier", xs, 0.0, gx1 - ge, gy1 - ge)


# ---------------------------------------------------------------- portes
@gen
def porte_garage(id, a, b, h, y, grilles=False):
    """porte à trois vantaux ouvrant vers l'extérieur : un vantail de service (1/3) et un double (2/3) ; grilles = ventilation basse"""
    w = (b - a) / 3
    for k, (x0, x1, piv, ang) in enumerate(((a + 0.01, a + w, a + 0.02, -95), (a + w, b - 0.01, b - 0.02, 95))):
        with dyn(f"{id}{k}", "G", (piv, y, 0), ang, False, f"{id}{1 - k}"):
            part(f"vantail-{k + 1}", f"vantail {k + 1}", "porte")
            n = k + 1
            for i in range(n):
                p, q = x0 + (x1 - x0) * i / n + 0.003, x0 + (x1 - x0) * (i + 1) / n - 0.003
                rbox("G", "volet", (p + 0.045, y - 0.018, 0.05), (q - 0.045, y + 0.018, 1.80), 0.004)
                for r in range(1, 5):
                    u = p + 0.045 + (q - p - 0.09) * r / 5
                    box("G", "joint", (u - 0.003, y - 0.0195, 0.06), (u + 0.003, y + 0.0195, 1.79), skip="TBEW", lm=0.3)
                for u0, u1, z0, z1 in ((p, p + 0.045, 0.02, h - 0.02), (q - 0.045, q, 0.02, h - 0.02), (p + 0.045, q - 0.045, 1.80, 1.85), (p + 0.045, q - 0.045, h - 0.07, h - 0.02), (p + 0.045, q - 0.045, 0.02, 0.05)):
                    box("G", "bac", (u0, y - 0.025, z0), (u1, y + 0.025, z1), lm=0.5)
                if grilles:
                    m = (p + q) / 2
                    box("G", "bac", (m - 0.17, y - 0.0225, 0.12), (m + 0.17, y + 0.0225, 0.27), lm=0.5)
                    for r in range(5):
                        box("G", "joint", (m - 0.15, y - 0.0235, 0.137 + r * 0.025), (m + 0.15, y + 0.0235, 0.150 + r * 0.025), skip="TBEW", lm=0.2)
                specials.append(dict(kind="glass", zone="G", dyn=f"{id}{k}", frost=True, P=[(p + 0.045, y, 1.85), (q - 0.045, y, 1.85), (q - 0.045, y, h - 0.07), (p + 0.045, y, h - 0.07)]))
            hx = x1 - 0.10 if k == 0 else x0 + 0.10
            for s in (-1, 1):
                sweep("G", "noir", [(hx, y + s * 0.02, 1.0), (hx, y + s * 0.07, 1.0), (hx, y + s * 0.07, 1.16)], 0.010, 6)
    part(None)
    solids.append(dict(door=f"{id}0", r=[a, y - 0.10, b, y + 0.10, 0, h]))


ob("rdc-porte-garage", "Porte du garage du rez-de-chaussée", "porte")
porte_garage("pg", SG[0][0], SG[0][1], SG[0][3], 0.07)
ob("rdc-garage-porte-1", "Porte du garage sous terrasse, ouest", "porte")
porte_garage("ph", GP[0][0], GP[0][1], GP[0][3], 0.05, True)
ob("rdc-garage-porte-2", "Porte vitrée de l’atelier, au rythme de la porte existante", "porte")
porte_atelier("pi", GP[1][0], GP[1][1], GP[1][3], 0.055)
ob("rdc-porte-atelier", "Cloison coulissante entre l’atelier et le garage", "porte")
_a, _b, _h = BAT["plan"]["cloisons"]["rdc-cloison-atelier"]["passages"][0]
cloison_coulissante("pk", BAT["plan"]["cloisons"]["rdc-cloison-atelier"]["rect"][0] - 0.035, _a, _b, _h + 0.01)
ob("rdc-porte-local-entree", "Porte du local à skis, côté mouillé", "porte")
door("G", "g1", "y", 0.75, 1.65, 5.80, 0, 2.04, 0, -86, style="blanc")
ob("rdc-porte-local-sortie", "Porte du local à skis, côté sec", "porte")
door("G", "g3", "y", 2.95, 3.75, 5.80, 0, 2.04, 1, 86, style="blanc")
ob("rdc-porte-atelier-technique", "Porte du local technique", "porte")
door("G", "g2", "y", 4.45, 5.38, 4.35, 0, 2.04, 0, -86, open0=False, style="blanc")
ob("rdc-porte-passage-garages", "Porte coupe-feu vers les garages", "porte")
box("G", "betonmur", (W - g_ + 0.10, PG[0][0], 0), (W, PG[0][0] + 0.001, 0.01), lm=0.1)
door("G", "g4", "y", PG[0][0] + 0.05, PG[0][1] - 0.05, W - g_ + 0.06, 0, 2.0, 1, -86, open0=False, style="bac")


@gen
def reglette(x, y, L, p, z=cG, axe="x"):
    """luminaire linéaire de plafond"""
    d = (L / 2, 0.05) if axe == "x" else (0.05, L / 2)
    light("area", (x, y, z - 0.07), (L, 0.12) if axe == "x" else (0.12, L), p, (1, 0.90, 0.78))
    box("G", "bac", (x - d[0], y - d[1], z - 0.03), (x + d[0], y + d[1], z), skip="T", lm=0.3, grp="plaf")
    box("G", "lampe", (x - d[0] + 0.02, y - d[1] + 0.01, z - 0.045), (x + d[0] - 0.02, y + d[1] - 0.01, z - 0.03), skip="T", lm=0.3, grp="plaf")


for i, (x, y, L, p, z, *axe) in enumerate(((7.7, 1.3, 1.4, 40, cG), (7.7, 4.3, 1.4, 40, cG), (3.2, 1.25, 2.4, 46, cG), (3.0, 2.95, 2.4, 40, cG), (2.6, 4.68, 1.4, 34, cG), (5.1, 5.2, 0.9, 18, cG), (11.2, 2.6, 1.6, 40, gh), (13.05, 2.30, 2.0, 46, th, "y"), (11.1, 5.02, 1.0, 14, gh), (3.0, -1.95, 1.8, 62, 2.32), (4.95, -1.55, 0.6, 24, 2.38), (13.95, 3.95, 1.4, 34, th), (14.86, 2.15, 2.2, 20, 2.095, "y"))):
    ob(f"rdc-luminaire-{i + 1}", f"Réglette lumineuse {i + 1}", "eclairage")
    reglette(x, y, L, p, z, *axe)

# ---------------------------------------------------------------- local évolutif, usage skis
ob("rdc-ratelier-skis", "Râtelier : 20 paires de skis et 4 snowboards", "mobilier", usage=dict(skis=20, snowboards=4))
with place(2, 5.05, 0.45):
    ratelier("G", 0, 4.10, 20, 4)
ob("rdc-seche-chaussures", "Séchoir à chaussures, 24 paires", "equipement", usage=dict(chaussures=24))
with place(1, 0.45, 1.00):
    seche_chaussures("G", 0, 2.40, 4, 6)
ob("rdc-banc", "Banc de franchissement, côté mouillé et côté sec", "mobilier", usage=dict(places_banc=10))
banc_franchissement("G", 1.60, 1.78, 5.00, 2.52, 0)
ob("rdc-casiers", "Vingt casiers individuels ventilés", "mobilier", usage=dict(casiers=20, rangement=True))
with place(0, 1.10, 3.95):
    casiers("G", 0, 3.00, 0.50, 1.95, 10, 2)
ob("rdc-sechoir-vetements", "Penderie de séchage", "equipement", usage=dict(rangement=True))
with place(0, 4.15, 3.95):
    sechoir_vetements("G", 0, 1.05)
ob("rdc-sechoir-vetements-2", "Second portant de séchage, dans l’angle du séchoir", "equipement", usage=dict(rangement=True))
with place(0, 0.53, 3.88):
    sechoir_vetements("G", 0, 0.54, 3, ("vert", "laque", "rouge"), 4, 0.235, 0.88)
ob("rdc-caniveau", "Caniveau siphonné", "equipement")
cx0, cy0, cx1, cy1 = LOC["attentes"]["caniveau"]
box("G", "inox", (cx0, cy0, 0), (cx1, cy1, 0.004), skip="B", lm=1)
for i in range(int((cx1 - cx0) / 0.12)):
    box("G", "joint", (cx0 + 0.03 + i * 0.12, cy0 + 0.02, 0.004), (cx0 + 0.10 + i * 0.12, cy1 - 0.02, 0.005), skip="BNSEW", lm=0.4)
ob("rdc-tapis-local", "Tapis gratte-neige", "decoration")
box("G", "caoutchouc", (4.55, 0.86, 0), (5.70, 1.24, 0.014), skip="B", lm=1)
ob("rdc-attentes-local", "Attentes du local évolutif : eau, évacuation, électricité", "equipement")
ax, ay = LOC["attentes"]["eau_evacuation"]
rbox("G", "blanc", (ax - 0.12, ay - 0.08, 0.42), (ax + 0.14, ay - 0.001, 0.74), 0.01)
for d, m in ((-0.06, "bleu"), (0.02, "rouge")):
    cylindre("G", "laiton", (ax + d, ay - 0.08, 0.64), (ax + d, ay - 0.13, 0.64), 0.013, 8)
    barre("G", (ax + d - 0.022, ay - 0.125, 0.665), (ax + d + 0.022, ay - 0.125, 0.665), m, 0.007)
cylindre("G", "bac", (ax + 0.09, ay - 0.08, 0.52), (ax + 0.09, ay - 0.105, 0.52), 0.024, 12)
gz = LOC["attentes"]["goulotte_z"]
for a, b in (((5.69, 1.72, gz), (5.75, 2.88, gz + 0.10)), ((0.45, 3.45, gz), (0.51, 3.95, gz + 0.10)), ((0.51, 3.89, gz), (1.08, 3.95, gz + 0.10))):
    box("G", "blanc", a, b, lm=0.5)
for y in (1.95, 2.30, 2.65):
    rbox("G", "laque", (5.675, y - 0.04, gz + 0.012), (5.692, y + 0.04, gz + 0.088), 0.004)
ob("rdc-ventilation-local", "Ventilation réglable du local", "equipement")
ex, ey = LOC["attentes"]["extraction"]
tuyau("G", "inox", [(ex - 0.12, ey, 2.41), (5.95, ey, 2.41), (5.95, g_ - 0.01, 2.41)], 0.0625, 14, 0.16)  # rejet en façade, hors de l'appentis
for x in (ex, 2.60, 4.68):
    box("G", "joint", (x - 0.14, ey - 0.030, 2.3445), (x + 0.14, ey + 0.030, 2.350), skip="T", lm=0.2)
cylindre("G", "bac", (5.95, 3.05, 2.41), (5.95, 2.55, 2.41), 0.094, 18)
for x in (1.70, 3.70, 5.40):
    box("G", "inox", (x - 0.012, ey - 0.068, 2.41), (x + 0.012, ey - 0.0635, cG), skip="T", lm=0.3)
    box("G", "inox", (x - 0.012, ey + 0.0635, 2.41), (x + 0.012, ey + 0.068, cG), skip="T", lm=0.3)
bouche_vmc("G", *LOC["attentes"]["arrivee_air"], cG)

# ---------------------------------------------------------------- local technique
for i, x in enumerate((0.90, 1.73)):
    ob(f"rdc-ballon-eau-{i + 1}", f"Ballon d’eau chaude 300 L, logement {i + 1}", "equipement", usage=dict(technique=True))
    ballon("G", x, 6.20, 0, 0.345, 1.86, "blanc", ("rouge", "bleu"))
ob("rdc-ballon-tampon", "Ballon tampon de chauffage", "equipement", usage=dict(technique=True))
ballon("G", 2.445, 6.275, 0, 0.27, 1.30, "laque", ("isolant", "isolant"))
ob("rdc-module-hydraulique", "Module hydraulique de la pompe à chaleur", "equipement", usage=dict(technique=True))
with place(0, 3.45, 6.60):
    module_hydraulique("G", 0)
ob("rdc-liaisons-pac", "Liaisons isolées de la pompe à chaleur, de la colonne technique au module", "equipement")
a, b, c, d = BAT["plan"]["gaine_technique"]["rdc"]
for i in range(2):
    tuyau("G", "isolant", [(c - 0.02, 6.26 - i * 0.10, 2.30 - i * 0.08), (3.70 + i * 0.18, 6.26 - i * 0.10, 2.30 - i * 0.08), (3.70 + i * 0.18, 6.26 - i * 0.10, 1.76)], 0.03, 7, 0.08)
ob("rdc-gaine-technique", "Colonne technique principale", "cloison")
box("G", "mur", (a, b, 0), (c, d, cG), skip="NTB", lm=1)
rbox("G", "blanc", (a + 0.06, b - 0.012, 0.35), (c - 0.06, b, 2.05), 0.004)
barre("G", (c - 0.10, b - 0.03, 1.10), (c - 0.10, b - 0.03, 1.22))
solid("G", a, b, c, d, 0, cG)
ob("rdc-panoplie", "Circulateurs, vannes et compteurs par logement", "equipement", usage=dict(technique=True))
with place(2, 2.60, 4.05):
    pompes("G", 0, 1.80, 3)
ob("rdc-arrivee-eau", "Arrivée d’eau : compteur, filtre, vannes de coupure", "equipement", usage=dict(technique=True))
with place(2, 3.70, 4.05):
    arrivee_eau("G", 0, 0.95)
ob("rdc-chute-cuisines", "Chute des cuisines, dans l’angle du garage", "equipement", usage=dict(technique=True))
tuyau("G", "laque", [(9.47, 0.53, cG), (9.47, 0.53, 0.0)], 0.052, 14)
cylindre("G", "laque", (9.47, 0.53, 0.55), (9.47, 0.53, 0.75), 0.060, 14)
cylindre("G", "noir", (9.41, 0.53, 0.65), (9.40, 0.53, 0.65), 0.040, 12)
ob("rdc-tableau-electrique", "Tableau électrique et baie réseau", "equipement", usage=dict(technique=True))
with place(3, 4.30, 6.20):
    tableau_elec("G", 0, 0.65)
ob("rdc-vases", "Vases d’expansion chauffage et sanitaire", "equipement")
vase("G", 0.66, 4.76, 1.72, 0.17, "rouge", [(0.48, 4.76, 1.38), (0.48, 4.47, 1.38), (0.48, 4.47, 2.38), (0.48, 4.28, 2.38), (1.0, 4.28, 2.38)])
vase("G", 0.66, 5.28, 1.72, 0.17, "blanc", [(0.48, 5.28, 1.38), (0.48, 5.86, 1.38), (0.70, 5.98, 1.38)])
solid("G", 0.45, 4.55, 0.86, 5.49, 1.2, 2.0)  # à hauteur de visage : on ne passe pas dessous
ob("rdc-vmc", "Ventilation double flux du logement 1", "equipement", usage=dict(technique=True))
centrale_vmc("G", 0.45, 4.62, 2.02)
for y0, x1 in ((5.44, 2.885), (5.29, 3.03), (5.14, 3.175), (4.99, 3.32)):  # air neuf et rejet vers la souche, soufflage et reprise vers le 1er
    tuyau("G", "isolant", [(0.90, y0, 2.37), (0.90, y0, 2.575), (x1, y0, 2.575), (x1, 5.68, 2.575)], 0.064, 12, 0.13)
ob("rdc-reseaux-plafond", "Nourrices isolées sous plafond", "equipement")
for i, y in enumerate((4.28, 4.38)):
    tuyau("G", "isolant", [(1.0, y, 2.38 + i * 0.065), (3.10, y, 2.38 + i * 0.065), (3.10, 5.68, 2.38 + i * 0.065)], 0.028, 8, 0.10)
tuyau("G", "isolant", [(3.63, 6.36, 2.42), (3.63, 6.36, 2.50), (2.445, 6.36, 2.50)], 0.028, 8, 0.08)

# ---------------------------------------------------------------- garage du rez-de-chaussée
r = STA["P3"]
ob("rdc-voiture-3", "Voiture 3, compacte (gabarit 4,25 × 1,80 m)", "vehicule", usage=dict(voitures=1))
voiture("G", (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 0, pi / 2, r[3] - r[1], r[2] - r[0], 1.53, "auto3")
ob("rdc-bac-laver", "Bac à laver, eau chaude et froide : mains, outils, chaînes et bottes", "sanitaire")
with place(0, 4.46, DP - g_):
    bac_laver("G", 0)
ob("rdc-recharge-velos", "Recharge des batteries de vélos, sur console en acier, sous détecteur de fumée", "equipement")
with place(0, 5.16, DP - g_):
    for x in (0.0, 0.61):
        for y in (-0.47, -0.04):
            rbox("G", "noir", (x, y, 0), (x + 0.03, y + 0.03, 0.88), 0.003, 1)
    rbox("G", "inox", (0, -0.48, 0.88), (0.64, 0, 0.91), 0.004)
    rbox("G", "bac", (0.01, -0.46, 0.30), (0.63, -0.01, 0.32), 0.003, 1)
    for i in range(3):
        x = 0.040 + i * 0.20
        rbox("G", "noir", (x, -0.43, 0.91), (x + 0.085, -0.13, 1.00), 0.014)
        rbox("G", "joint", (x + 0.095, -0.24, 0.91), (x + 0.150, -0.12, 0.95), 0.006)
        box("G", "ledvert" if i < 2 else "signal", (x + 0.030, -0.4308, 0.965), (x + 0.055, -0.430, 0.972), skip="NTBEW", lm=0.2)
        sweep("G", "noir", [(x + 0.122, -0.12, 0.933), (x + 0.130, -0.05, 0.95), (0.320, -0.03, 1.10)], 0.004, 5)
    for x, m in ((0.16, "blanc"), (0.46, "bleu")):
        casque("G", x, -0.24, 0.32, m, 0.3 - x)
    solid("G", 0, -0.48, 0.64, 0, 0, 1.0)
ob("rdc-outils-neige", "Pelles à neige, balai et outils de jardin", "mobilier", usage=dict(rangement=True))
with place(2, 5.85, 4.05):
    outils_muraux("G", 0, 0.50)
ob("rdc-fraise-neige", "Fraise à neige", "equipement")
with place(0, 8.82, 6.60):
    fraise_a_neige("G", 0)
ob("rdc-etagere-metal-1", "Rayonnage haut au-dessus du capot", "mobilier", usage=dict(rangement=True))
with place(0, 6.10, 6.60):
    for h in (1.78, 2.20):
        box("G", "chene", (0, -0.55, h), (2.60, 0, h + 0.03), skip="N")
        for x in (0.10, 1.29, 2.48):
            box("G", "noir", (x, -0.52, h - 0.05), (x + 0.03, 0, h), skip="N", lm=0.3)
    solid("G", 0, -0.55, 2.6, 0, 1.75, 2.6)
ob("rdc-cartons", "Bacs et cartons de saison", "decoration")
for x, h, s, q in ((6.40, 1.81, 0.95, 0.1), (6.95, 1.81, 0.85, 1.65), (7.95, 1.81, 0.95, 0.05), (6.60, 2.23, 0.55, 0.2), (8.35, 2.23, 0.55, 0.0)):
    ph("G", "cardboard_box_01", (x, 6.32, h), q, s)
for x, m in ((7.45, "laquev"), (7.30, "bleu")):
    rbox("G", m, (x - 0.22, 6.12, 1.81 if m == "laquev" else 2.23), (x + 0.22, 6.52, 2.08 if m == "laquev" else 2.50), 0.02)


@gen
def pneus(x, y, z, n, axe="y"):
    """train de pneus sur support mural"""
    for i in range(n):
        a = y + i * 0.68
        cylindre("G", "caoutchouc", (x - 0.21, a, z + 0.32), (x, a, z + 0.32), 0.32, 20)
        cylindre("G", "joint", (x - 0.2125, a, z + 0.32), (x - 0.205, a, z + 0.32), 0.205, 20)
        cylindre("G", "inox", (x - 0.219, a, z + 0.32), (x - 0.205, a, z + 0.32), 0.045, 12)
        for q in np.linspace(0, 2 * pi, 6)[:5] + 0.4 * i:
            sweep("G", "inox", [(x - 0.217, a + 0.03 * math.cos(q), z + 0.32 + 0.03 * math.sin(q)), (x - 0.214, a + 0.20 * math.cos(q), z + 0.32 + 0.20 * math.sin(q))], 0.017, 5)
    for d in (-0.19, -0.03):
        barre("G", (x + d, y - 0.36, z), (x + d, y + (n - 1) * 0.68 + 0.36, z), "noir", 0.012)


ob("rdc-tri", "Bacs de tri, à côté de la porte du garage", "mobilier", usage=dict(rangement=True))
for i, m in enumerate(("jaune", "vert", "joint")):
    bac_tri("G", 5.90 + i * 0.235, 0.46, 0, m)
solid("G", 5.88, 0.45, 6.60, 0.74, 0, 0.6)
ob("rdc-extincteur-1", "Extincteur du garage", "equipement")
with place(3, W - g_, 0.98):
    extincteur("G", 0.62)
ob("rdc-extincteur-2", "Extincteur du garage sous terrasse", "equipement")
with place(0, 10.58, gy1 - ge):
    extincteur("G", 0.62)
ob("rdc-detecteur-fuite", "Détecteur de fuite relié à la coupure d’eau", "equipement")
detecteur_fuite("G", 1.34, 5.72, 0)
ob("rdc-pneus", "Pneus de saison sur supports muraux", "mobilier", usage=dict(rangement=True))
pneus(gx0 - g_, 1.35, 1.80, 4)
solid("G", W - g_ - 0.24, 0.9, W - g_, 3.75, 1.75, 2.5)
ob("rdc-preequipement-recharge", "Attente de recharge pour la troisième place", "equipement")
rbox("G", "blanc", (W - g_ - 0.05, 4.05, 1.10), (W - g_, 4.17, 1.26), 0.01)

# ---------------------------------------------------------------- garage sous terrasse (la voiture 2 est dans la cour : exterieur.py)
r = STA["P1"]
ob("rdc-voiture-1", "Voiture 1, citadine (gabarit 4,05 × 1,75 m)", "vehicule", usage=dict(voitures=1))
voiture("G", (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 0, -pi / 2, r[3] - r[1], r[2] - r[0], 1.47, "auto1", plies=True)
ob("rdc-borne-recharge", "Borne de recharge 7,4 kW", "equipement", usage=dict(recharge=1))
b_ = BAT["stationnement"]["borne"]
with place(2, (b_[0] + b_[2]) / 2 - 0.0, b_[1]):
    borne("G", 0)
ob("rdc-attente-borne-2", "Fourreau et protection réservés pour une seconde borne, en façade", "equipement")
rbox("X", "blanc", (12.26, -0.05, 1.10), (12.38, 0, 1.26), 0.01)
ob("rdc-etagere-metal-2", "Rayonnage du fond", "mobilier", usage=dict(rangement=True))
with place(0, 10.95, gy1 - ge):
    for h in (0.45, 0.95, 1.45, 1.95):
        box("G", "bac", (0.004, -0.355, h), (1.346, 0, h + 0.025), skip="N", lm=0.5)
    for x in (0.0, 1.32):
        for y in (-0.36, -0.03):
            box("G", "noir", (x, y, 0), (x + 0.03, y + 0.03, 2.0), skip="TB", lm=0.3)
    solid("G", 0, -0.36, 1.35, 0, 0, 2.0)
ob("rdc-bacs-garage", "Bacs, chaînes et produits de saison", "decoration")
rnd = random.Random(8)
for h in (0.475, 0.975, 1.475):
    x = 11.02
    while x < 12.02:
        w = min(rnd.uniform(0.26, 0.42), 12.27 - x)
        rbox("G", rnd.choice(["laquev", "bleu", "laque", "joint", "jaune"]), (x, gy1 - ge - 0.33, h), (x + w, gy1 - ge - 0.03, h + rnd.uniform(0.20, 0.34)), 0.015)
        x += w + rnd.uniform(0.02, 0.10)
ob("rdc-ratelier-planches", "Râtelier des planches et des longueurs, au-dessus de la voiture", "mobilier", usage=dict(rangement=True))
with place(1, W, 0.55):
    ratelier_long("G", 1.85, 3.50, 0.40, (0.0, 0.24), 4, "planches")
ob("rdc-ventilation-garages", "Grille de ventilation haute du garage, au-dessus de la porte ; la basse est dans les vantaux", "equipement")
with place(2, (GP[0][0] + GP[0][1]) / 2, ge):
    grille_air("G", 0, (GP[0][3] + gh) / 2 + 0.004, 1.20, 0.07, "bac")

# ---------------------------------------------------------------- atelier de bricolage du propriétaire
fx, fy = ATL["fraiseuse"]["origine"]
ob("rdc-fraiseuse", "Fraiseuse Ernault-Somua Z1C du propriétaire, à sa place supposée", "equipement", usage=dict(machine=1))
with place(0, fx, fy):
    fraiseuse("G", 0)
ob("rdc-etabli", "Établi de l’atelier, tiroirs et étau", "mobilier", usage=dict(rangement=True, atelier=1))
bx, by = ATL["etabli"][2], ATL["etabli"][3]
with place(3, bx, by):
    etabli("G", 0, by - ATL["etabli"][1], bx - ATL["etabli"][0])
ob("rdc-scie-onglet", "Scie à onglet, au bout de l’établi", "equipement", usage=dict(machine=1))
with place(3, bx, by):
    scie_onglet("G", 0.36, -0.22, 0.92)
ob("rdc-panneau-atelier", "Panneau d’outils à main", "mobilier", usage=dict(rangement=True))
with place(3, bx, by - 0.68):
    panneau_outils("G", 1.15, 1.70, 0.84)
ob("rdc-ratelier-barres", "Râtelier des barres et profilés, éclairage de l’établi dessous", "mobilier", usage=dict(rangement=True))
with place(3, bx, 3.42):
    ratelier_long("G", 2.10, 3.10, 0.27, (0.0, 0.14))
ob("rdc-compresseur", "Compresseur d’air, sous l’établi", "equipement")
with place(3, bx, by):
    compresseur("G", 0.99, -0.33, 0)
ob("rdc-caisse-bois", "Caisse de chutes de bois, dans l’angle derrière la fraiseuse", "decoration")
with place(3, bx, 5.02):
    ph("G", "wooden_crate_01", (0.30, -0.17, 0), 0, 0.7)
ob("rdc-perceuse", "Perceuse à colonne", "equipement", usage=dict(machine=1))
with place(3, bx, 3.88):
    perceuse_colonne("G", 0)
ob("rdc-touret", "Touret à meuler et à brosser, près de la porte", "equipement", usage=dict(machine=1))
with place(3, bx, 0.72):
    touret("G", 0)
ob("rdc-visserie", "Rayonnage de visserie et mallettes d’outils", "mobilier", usage=dict(rangement=True))
with place(1, tx0, 1.08):
    visserie("G", 0)
ob("rdc-aspiration-atelier", "Aspirateur d’atelier à cyclone", "equipement")
aspiration_copeaux("G", 14.86, 5.28, 0, ((14.72, 5.05, 1.25), (14.30, 4.86, 1.33), (14.06, 4.66, 1.10), (13.99, 4.62, 1.04)))
ob("rdc-caisse-outils", "Coffre à outils sur roulettes, sous l’établi", "decoration")
with place(3, bx, by):
    coffre_roulant("G", 1.72, -0.36, 0)
    ph("G", "metal_tool_chest", (1.72, -0.36, 0.13), 0)
ob("rdc-tableau-atelier", "Tableau électrique à clé de l’atelier, arrêt d’urgence et prise de puissance", "equipement")
with place(1, tx0, 0.50):
    tableau_elec("G", 0.55, 0.34, 0.48, 2, 0.10)
    arret_urgence("G", -0.10, 0, 1.32)
with place(0, 14.80, ty1):
    rbox("G", "rouge", (-0.045, -0.060, 1.05), (0.045, 0, 1.18), 0.010, 1)
    cylindre("G", "rouge", (0, -0.055, 1.10), (0, -0.105, 1.075), 0.032, 16)
    sweep("G", "noir", coude([(0, -0.10, 1.08), (-0.02, -0.15, 0.86), (-0.16, -0.17, 0.48), (-0.42, -0.19, 0.34), (-0.52, -0.26, 0.34)], 0.12), 0.011, 7)
ob("rdc-extincteur-3", "Extincteur de l’atelier", "equipement")
with place(1, tx0, 0.67):
    extincteur("G", 0.62)
ob("rdc-trousse-secours", "Armoire de premiers secours", "equipement")
with place(3, bx, 0.80):
    trousse_secours("G", 1.42)
ob("rdc-tenue-atelier", "Blouse et protections de l’atelier", "decoration")
with place(3, bx, 4.37):
    tenue("G", 0)
ob("rdc-tapis-atelier", "Tapis antifatigue et repérage au sol de la fraiseuse", "decoration")
for q in ((13.86, 0.98, 14.42, 3.20), (13.16, 3.38, 14.44, 4.10)):
    box("G", "caoutchouc", (*q[:2], 0), (*q[2:], 0.014), skip="B", lm=1)
for q in ((13.02, 3.28, 14.50, 3.33), (13.02, 3.33, 13.07, 4.16)):
    box("G", "jaune", (*q[:2], 0), (*q[2:], 0.002), skip="B", lm=0.8)
ob("rdc-tabouret-atelier", "Tabouret d’atelier", "mobilier")
tabouret("G", 14.12, 1.62, 0, "chene", 0.62)
ob("rdc-rayonnants-atelier", "Panneaux rayonnants électriques, à la demande", "equipement")
for y in (0.95, 2.15):
    rayonnant(13.55, y, 14.15, y + 1.0, th)
ob("rdc-extraction-atelier", "Extracteur d’air commandé, rejet par la grille haute de façade", "equipement")
bouche_vmc("G", 13.67, 0.55, th)
ob("rdc-detecteur-5", "Détecteur de chaleur interconnecté, atelier", "equipement")
detecteur("G", 14.62, 4.92, th)

# ---------------------------------------------------------------- sécurité et appareillage du niveau
for i, (x, y, z) in enumerate(((7.6, 3.0, cG), (3.0, 2.1, cG), (2.4, 4.75, cG), (11.2, 3.9, gh))):
    ob(f"rdc-detecteur-{i + 1}", f"Détecteur de fumée interconnecté {i + 1}", "equipement")
    detecteur("G", x, y, z)

appareillage("G", [("i", 1, 5.85, 1.80, 1.10, 2), ("i", 3, W - g_, 4.42, 1.10, 1), ("i", 1, W, 4.42, 1.10, 1), ("i", 1, 4.40, 5.51, 1.10, 1), ("p", 0, 5.48, DP - g_, 1.15, 3),
                    ("i", 1, tx0, 0.30, 1.10, 2), ("p", 3, tx1, 1.45, 1.06, 3), ("p", 3, tx1, 2.42, 1.06, 3), ("p", 3, tx1, 4.05, 1.10, 1), ("p", 0, 14.52, ty1, 1.30, 2)])
ob("rdc-wifi", "Point d’accès Wi-Fi des garages", "equipement")
point_wifi("G", (6.45, 3.10, cG))

# ---------------------------------------------------------------- abri à vélos (appentis existant)
ax0, ay0, ax1, ay1 = APP["rect"]
az = APP["z_sol"]
F("G", "ext-abri-tole", ax0, ay0, ax1, ay1, az)
ob("rdc-velos", "Vélos : dix-sept places semi-verticales", "vehicule", usage=dict(velos=17))
CV = ("bleu", "rouge", "laquev", "jaune", "blanc", "noir", "vert")
RH_ = lambda i: 0.25 * (i % 2)  # un vélo sur deux est surélevé : 84 cm entre deux guidons à la même hauteur
for i in range(11):
    velo("G", 0.62 + i * 0.42, -0.90, az + RH_(i), 68, CV[(i * 3) % 7], 1, i not in (3, 7, 10))
for i in range(6):
    velo("G", 0.62 + i * 0.42, -2.96, az + RH_(i), 68, CV[(i * 2 + 1) % 7], -1, i not in (2, 5))
solid("G", 0.36, -1.24, 5.04, 0, az, 1.9)
solid("G", 0.36, ay0, 2.96, -2.62, az, 1.9)
ob("rdc-supports-velos", "Supports des vélos", "mobilier")
support_velos("G", 0.36, 5.10, -0.30, az, 1.28, 7)
support_velos("G", 0.36, 2.98, -3.60, az, 1.28, 4)
for i in range(1, 11, 2):
    rehausse_velo("G", 0.62 + i * 0.42, -0.90, az)
for i in range(1, 6, 2):
    rehausse_velo("G", 0.62 + i * 0.42, -2.96, az, sens=-1)
ob("rdc-luges", "Luges et raquettes", "decoration", usage=dict(rangement=True))
for i, m in enumerate(("rouge", "bleu", "jaune")):
    x = 3.22 + i * 0.30
    vs = np.array([(-0.13, 0, 0), (0.13, 0, 0), (0.13, 0, 0.86), (-0.13, 0, 0.86), (-0.10, -0.10, 0), (0.10, -0.10, 0), (0.10, -0.10, 0.80), (-0.10, -0.10, 0.80)])
    fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    add("G", m, xf(vs, (x, -3.42 - 0.02 * i, az + 0.02), pi, rx=0.28), plein(vs, fs))
solid("G", 3.05, -3.82, 4.05, -2.95, az, 1.0)
ob("rdc-entretien-velos", "Poste d’entretien des vélos : établi, étau, étagère et pompe à pied", "mobilier", usage=dict(rangement=True))
with place(2, ax1 - 0.13, ay0 + 0.06):
    etabli("G", az, w=1.30, p=0.56, h=0.92, tiroirs=(0.06, 0.56), etau=1.08)
    box("G", "chene", (0.05, -0.24, az + 1.42), (1.25, -0.002, az + 1.445), skip="N", lm=0.5)
    for x in (0.14, 1.12):
        box("G", "noir", (x, -0.22, az + 1.36), (x + 0.025, -0.002, az + 1.42), skip="N", lm=0.3)
    for i, m in enumerate(("bac", "bleu", "laquev")):
        rbox("G", m, (0.12 + i * 0.36, -0.22, az + 1.446), (0.42 + i * 0.36, -0.03, az + 1.446 + (0.17, 0.12, 0.15)[i]), 0.008, 1)
x, y = ax1 - 0.17, -3.05  # pompe à pied, contre la paroi est
rbox("G", "noir", (x - 0.05, y - 0.13, az), (x + 0.05, y + 0.13, az + 0.018), 0.006, 1)
cylindre("G", "acier", (x, y, az + 0.018), (x, y, az + 0.52), 0.019, 12)
cylindre("G", "inox", (x, y, az + 0.52), (x, y, az + 0.64), 0.006, 8)
cylindre("G", "noir", (x, y - 0.12, az + 0.64), (x, y + 0.12, az + 0.64), 0.014, 10)
cylindre("G", "blanc", (x - 0.022, y, az + 0.10), (x - 0.040, y, az + 0.10), 0.033, 14)
sweep("G", "caoutchouc", [(x, y + 0.02, az + 0.05), (x - 0.03, y + 0.10, az + 0.10), (x - 0.03, y + 0.07, az + 0.42), (x - 0.02, y + 0.02, az + 0.60)], 0.007, 6)
