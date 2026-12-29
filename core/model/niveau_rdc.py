"""Rez-de-chaussée : atelier de bricolage et local technique sous la maison, garage pour deux voitures sous la terrasse, local vélos et skis dans l’appentis."""
from equipements import *
from atelier import *
from gros_oeuvre import *
from vehicules import voiture

TIRAGES = random.getstate()  # le fil du bois des étages suivants dépend du nombre de tirages : voir la dernière ligne du fichier

STA = {v["id"]: v["rect"] for v in BAT["stationnement"]["voitures"]}
APP = BAT["appentis"]
ax0, ay0, ax1, ay1 = APP["rect"]
az = APP["z_sol"]
ea = 0.06  # de la peau extérieure à la face intérieure des parois de l’appentis
LOC = BAT["local_evolutif"]
ATL = BAT["atelier"]
gx0, gx1 = GAR["x"]
gy0, gy1 = GAR["y"]
ge, gh = GAR["murs"], GAR["plafond"]
tx0, ty0, tx1, tn = ATL["rect"]  # tn : mur du local technique, contre lequel travaille le bois
ty1 = ATL["retour"][3]
th = ATL["plafond"]


# ---------------------------------------------------------------- gros œuvre
coque("G", S=SG, E=PG, jamb="betonmur")
ob("rdc-mur-est", "Mur est, face intérieure", "mur-exterieur")
wall("G", W - g_, ge, W, gy1 - ge, 0, gh, op=PG, neg=None, pos=[(ge, gy1 - ge, "mur")], ends=None, jamb=None, cap=False, coll=False)
for c in ("rdc-cloison-technique", "rdc-cloison-technique-est"):
    cloison(c)
_k = dict(z0=0, z1=gh, ends=None, jamb="betonmur")
ob("rdc-garages-murs", "Murs du garage sous la terrasse, face intérieure", "mur-exterieur")
wall("G", gx0, gy0, gx1, gy0 + ge, op=GP, neg=None, pos=[(gx0, gx1 - ge, "mur")], **_k)
wall("G", gx0, gy1 - ge, gx1, gy1, neg=[(gx0, gx1 - ge, "mur")], pos=None, **_k)
wall("G", gx1 - ge, gy0 + ge, gx1, gy1 - ge, neg="mur", pos=None, **_k)
ob("rdc-garages-poutre", "Poutre béton supposée au droit du trumeau", "structure")
bx0, bx1 = GAR["poutre"]["x"]
box("G", "mur", (bx0, ge, GAR["poutre"]["sous_face"]), (bx1, gy1 - ge, gh), skip="TNS", grp="plaf", lm=1)
sols("G", extra=[("rdc-sol-atelier", (W - g_, PG[0][0], W, PG[0][1])), ("rdc-sol-atelier", (SG[0][0], 0.0, SG[0][1], g_)), *(("rdc-sol", (q[0], 0.0, q[1], ge)) for q in GP)])
plafonds("G")
F("G", "rdc-sol-atelier", 0.3, 0.0, W, DP - g_)
F("G", "rdc-sol", gx0 - g_, 0.0, gx1 - ge, gy1 - ge)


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
                for u0, u1, z0, z1 in ((p, q, 0.002, 0.02), (p, q, h - 0.02, h - 0.002), (a + 0.001 if k + i == 0 else p - 0.006, p, 0.002, h - 0.002), *([(q, b - 0.001, 0.002, h - 0.002)] if i + k == 2 else [])):
                    box("G", "joint", (u0, y - 0.006, z0), (u1, y + 0.006, z1), lm=0.2)  # joints : aucun jour autour des vantaux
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


ob("rdc-porte-garage", "Porte vitrée de l’atelier, au rythme de la porte existante", "porte")
porte_atelier("pg", SG[0][0], SG[0][1], SG[0][3], 0.07)
ob("rdc-garage-porte-1", "Porte existante du garage, à l’ouest", "porte")
porte_garage("ph", GP[0][0], GP[0][1], GP[0][3], 0.05, True)
ob("rdc-garage-porte-2", "Porte existante du garage, à l’est", "porte")
porte_garage("pi", GP[1][0], GP[1][1], GP[1][3], 0.05, True)
ob("rdc-porte-atelier-technique", "Porte du local technique", "porte")
door("G", "g2", "y", 4.45, 5.38, 4.35, 0, 2.04, 0, -86, open0=False, style="blanc")
ob("rdc-porte-passage-garages", "Porte coupe-feu entre l’atelier et le garage", "porte")
box("G", "betonmur", (W - g_ + 0.10, PG[0][0], 0), (W, PG[0][0] + 0.001, 0.01), lm=0.1)
door("G", "g4", "y", PG[0][0] + 0.05, PG[0][1] - 0.05, W - g_ + 0.06, 0, 2.0, 1, -86, open0=False, style="bac")
part("vantail")  # ferme-porte à glissière, côté atelier : une porte coupe-feu se referme seule. Corps et bras suivent le vantail, la glissière tient à la traverse
x, y = W - g_ + 0.006, PG[0][1] - 0.05
with dyn("g4", "G", dyns["g4"]["pivot"], -86, False):
    rbox("G", "acier", (x - 0.050, y - 0.345, 1.898), (x, y - 0.065, 1.960), 0.007)
    rbox("G", "acier", (x - 0.040, y - 0.335, 1.965), (x - 0.020, y - 0.105, 1.975), 0.003)
    cylindre("G", "acier", (x - 0.024, y - 0.120, 1.955), (x - 0.024, y - 0.120, 1.998), 0.009, 12)
part(None)
rbox("G", "acier", (x - 0.033, y - 0.480, 1.996), (x - 0.002, y - 0.060, 2.024), 0.003)


@gen
def reglette(x, y, L, p, z=cG, axe="x"):
    """luminaire linéaire de plafond"""
    d = (L / 2, 0.05) if axe == "x" else (0.05, L / 2)
    light("area", (x, y, z - 0.07), (L, 0.12) if axe == "x" else (0.12, L), p)  # même teinte que toute la maison ; le tube que l'on voit (lampe) a sa propre clarté, celle d'un vrai
    box("G", "bac", (x - d[0], y - d[1], z - 0.03), (x + d[0], y + d[1], z), skip="T", lm=0.3, grp="plaf")
    box("G", "lampe", (x - d[0] + 0.02, y - d[1] + 0.01, z - 0.045), (x + d[0] - 0.02, y + d[1] - 0.01, z - 0.03), skip="T", lm=0.3, grp="plaf")


for i, (x, y, L, p, z, *axe) in enumerate(((6.55, 1.55, 1.8, 44, th), (7.25, 4.90, 2.0, 46, th), (2.4, 1.25, 2.0, 42, th), (2.45, 3.02, 2.6, 48, th), (2.15, 4.68, 1.4, 34, cG), (5.1, 5.2, 0.9, 18, th), (8.62, 2.45, 2.2, 46, th, "y"), (11.10, 2.50, 2.0, 34, gh, "y"), (13.67, 2.50, 2.0, 34, gh, "y"),
                                            (3.0, -1.95, 1.8, 62, 2.295), (4.95, -1.95, 0.6, 24, 2.295), (11.20, 5.05, 1.2, 20, gh), (9.31, 2.45, 2.2, 20, 2.095, "y"), (5.05, 2.35, 1.4, 34, th, "y"))):
    ob(f"rdc-luminaire-{i + 1}", f"Réglette lumineuse {i + 1}", "eclairage")
    reglette(x, y, L, p, z, *axe)

# ---------------------------------------------------------------- fond de l’atelier, à l’ouest : un rayonnage au mur, le milieu vide
ob("rdc-attentes-local", "Eau et évacuation en attente, au mur du local technique", "equipement")
ax, ay = LOC["attentes"]["eau_evacuation"]
rbox("G", "blanc", (ax - 0.12, ay - 0.08, 0.42), (ax + 0.14, ay - 0.001, 0.74), 0.01)
for d, m in ((-0.06, "bleu"), (0.02, "rouge")):
    cylindre("G", "laiton", (ax + d, ay - 0.08, 0.64), (ax + d, ay - 0.13, 0.64), 0.013, 8)
    barre("G", (ax + d - 0.022, ay - 0.125, 0.665), (ax + d + 0.022, ay - 0.125, 0.665), m, 0.007)
cylindre("G", "bac", (ax + 0.09, ay - 0.08, 0.52), (ax + 0.09, ay - 0.105, 0.52), 0.024, 12)
ob("rdc-ventilation-local", "Aération haute de l’atelier, grille intérieure", "equipement")
with place(2, 5.95, g_):  # en face de la grille de façade ; l’air entre sous la porte
    grille_air("G", 0, 2.41, 0.24, 0.20, "bac")
ob("rdc-etagere-metal-1", "Rayonnage de l’atelier, quatre niveaux", "mobilier", usage=dict(rangement=True))
with place(1, 0.45, 0.60):
    for x in (0.0, 1.285, 2.57):
        for y in (-0.50, -0.03):
            box("G", "noir", (x, y, 0), (x + 0.03, y + 0.03, 2.12), skip="B", lm=0.5)
    for h in (0.14, 0.80, 1.44, 2.06):
        box("G", "chene", (0.03, -0.47, h), (2.57, -0.002, h + 0.025))
        for y in (-0.4955, -0.0305):
            box("G", "noir", (0.0305, y, h - 0.0305), (2.5705, y + 0.025, h + 0.0245), lm=0.5)
    solid("G", 0, -0.50, 2.60, 0, 0, 2.3)
ob("rdc-cartons", "Bacs et cartons de saison", "decoration")
for y, h, s, q in ((0.95, 1.465, 0.95, 1.65), (2.30, 1.465, 0.85, 0.05), (1.35, 2.085, 0.95, 1.60), (2.55, 0.825, 0.95, 1.50)):
    ph("G", "cardboard_box_01", (0.71, y, h), q, s)
for y, h, m in ((1.02, 0.825, "laquev"), (1.50, 0.825, "bleu")):
    bac_plastique("G", m, 0.50, y - 0.22, 0.90, y + 0.22, h, 0.27, "bac")
    colle("G", "caisse0" if m == "bleu" else "caisse1", (0.8925, y, h + 0.125), 0.150, (0, 1, 0))


@gen
def pneus(x, y, n):
    """roues montées sur jante, empilées à plat : flancs arrondis, jante visible sur le dessus"""
    for i in range(n):
        S = [(0.322, 0.055)] + [p for h in (0.072, 0.102, 0.132) for p in ((0.322, h - 0.004), (0.315, h - 0.0025), (0.315, h + 0.0025), (0.322, h + 0.004))] + [(0.322, 0.155)]  # trois rainures dans la bande de roulement
        lathe("G", "caoutchouc", [(0.20, 0.004), (0.285, 0.0), (0.315, 0.022), *S, (0.315, 0.188), (0.285, 0.210), (0.205, 0.206), (0.200, 0.165)], (x, y, i * 0.212), 32)
        for k in range(44 if FIN else 22):  # pavés d'épaule, comme sur tout pneu d'hiver
            for h0, h1 in ((0.018, 0.058), (0.146, 0.186)):
                q = (k + 0.5 * (h0 > 0.1)) * 2 * pi / (44 if FIN else 22) + i * 0.7
                d = 0.052 if FIN else 0.095
                P = [(x + r_ * math.cos(q + a), y + r_ * math.sin(q + a), i * 0.212 + h) for r_, h in ((0.314, h0), (0.314, h1), (0.3255, h1 - 0.004), (0.3255, h0 + 0.004)) for a in (-d, d)]
                add("G", "caoutchouc", P, plein(P, [(0, 1, 3, 2), (4, 5, 7, 6), (2, 3, 5, 4), (6, 7, 1, 0), (0, 2, 4, 6), (1, 7, 5, 3)]), ang=30)
    z = (n - 1) * 0.212
    lathe("G", "joint", [(0.200, 0.118), (0.0001, 0.118)], (x, y, z), 32)
    tourne("G", "inox", [(0.203, 0.186), (0.2015, 0.192), (0.194, 0.190), (0.190, 0.118), (0.199, 0.118), (0.203, 0.186)], (x, y, z), (0, 0, 1), 36)  # bord de jante : un anneau, le voile reste visible
    for q in np.linspace(0, 2 * pi, 6)[:5] + 0.3:
        sweep("G", "inox", [(x + 0.03 * math.cos(q), y + 0.03 * math.sin(q), z + 0.176), (x + 0.192 * math.cos(q), y + 0.192 * math.sin(q), z + 0.168)], 0.019, 6)
    lathe("G", "inox", [(0.052, 0.120), (0.052, 0.186), (0.044, 0.192), (0.0001, 0.192)], (x, y, z), 20)


ob("rdc-pneus", "Pneus de saison, empilés dans l’angle du garage", "mobilier", usage=dict(rangement=True))
pneus(14.74, 5.14, 4)
solid("G", 14.41, 4.81, 15.07, 5.47, 0, 0.86)

# ---------------------------------------------------------------- local technique
# Tous les tuyaux rejoignent la colonne : dix au sud, sur deux rangs (aller dessous, retour dessus), sept étagés au mur nord, cinq du module en éventail. Manchon noir : chauffage ; gris : eau.
a, b, c, d = BAT["plan"]["gaine_technique"]["rdc"]
yb, yl = 6.20, 6.53  # axe des ballons ; lignes du mur nord
ZL = dict(pa=2.545, c1=2.480, pr=2.415, f1=2.355, f2=2.300, c2=2.245, bo=2.190)  # aller des ballons, eau chaude 1, retour, eau froide 1 et 2, eau chaude 2, bouclage : la plus longue en haut, aucune n'en croise une autre


def ligne(x: float, k: str, seule: bool = True) -> tuple:
    """du dessus d'un ballon à la ligne k du mur nord, puis jusqu'à la colonne ; sinon jusqu'à la ligne commune aux deux ballons"""
    return (x, yb, ZL[k]), (x, yl, ZL[k]), *(((a + 0.012, yl, ZL[k]),) if seule else ())


for i, x in enumerate((0.90, 1.73)):
    ob(f"rdc-ballon-eau-{i + 1}", f"Ballon d’eau chaude 300 L, logement {i + 1}", "equipement", usage=dict(technique=True))
    ballon("G", x, yb, 0, 0.345, 1.86, "blanc", ((-0.165, "rouge", 0.024, "isolant", *ligne(x - 0.165, "pa", i == 0)), (-0.055, "rouge", 0.018, "manchon", *ligne(x - 0.055, f"c{i + 1}")),
                                                 (0.055, "bleu" if i else "", 0.015, "manchon", *ligne(x + 0.055, "bo")), (0.165, "bleu", 0.024, "isolant", *ligne(x + 0.165, "pr", i == 0))), mur=6.60)
    q, h = (1.22, 1.41)[i], ZL[f"f{i + 1}"]
    groupe_securite("G", q, 5.97, 1.28, (1, -1)[i], [(a + 0.012, yl, h), (q, yl, h), (q, 5.97, h)], [((1.16, 1.47)[i], 6.013, 0.32)])
ob("rdc-siphon-sol", "Siphon de sol, entonnoir des deux groupes de sécurité", "equipement")
entonnoir("G", 1.315, 5.97, 1.155)
ob("rdc-ballon-tampon", "Ballon tampon de chauffage", "equipement", usage=dict(technique=True))
ballon("G", 2.445, 6.275, 0, 0.27, 1.30, "laque", tuple((dx, "bleu", 0.026, "isolant", (2.445 + dx, 6.275, h), (a + 0.012, 6.275, h)) for dx, h in ((-0.085, 1.70), (0.085, 1.61))))
ob("rdc-module-hydraulique", "Module hydraulique de la pompe à chaleur", "equipement", usage=dict(technique=True))
with place(0, 3.45, 6.60):
    module_hydraulique("G", 0, sorties=((0.09, 2.08, "rouge"), (0.19, 2.17, "rouge"), (0.29, 2.26, "bleu")), xg=c - 3.45)
ob("rdc-liaisons-pac", "Liaisons isolées de la pompe à chaleur, de la colonne technique au module", "equipement")
for i in range(2):
    isole("G", [(3.84 + i * 0.10, 6.36, 1.750), (3.84 + i * 0.10, 6.36, 2.355 + i * 0.10), (c - 0.012, 6.36, 2.355 + i * 0.10)], 0.03, ("rouge", "bleu")[i], 0.09, 0.10)
    collerette("G", (c, 6.36, 2.355 + i * 0.10), (1, 0, 0), 0.03)
ob("rdc-gaine-technique", "Colonne technique principale", "cloison")
box("G", "mur", (a, b, 0), (c, d, cG), skip="NTB", lm=1)
rbox("G", "blanc", (a + 0.06, b - 0.012, 0.35), (c - 0.06, b, 2.05), 0.004)
barre("G", (c - 0.10, b - 0.03, 1.10), (c - 0.10, b - 0.03, 1.22))
rbox("G", "blanc", (2.862, b - 0.004, 2.312), (3.388, b, 2.478), 0.002, 1)  # platines, là où les tuyaux entrent
rbox("G", "blanc", (a - 0.004, yl - 0.038, 2.160), (a, yl + 0.038, 2.583), 0.002, 1)
for h in (1.61, 1.70):
    collerette("G", (a, 6.275, h), (-1, 0, 0), 0.026)
solid("G", a, b, c, d, 0, cG)
ob("rdc-panoplie", "Circulateurs, vannes et compteurs par logement", "equipement", usage=dict(technique=True))
with place(2, 2.60, 4.05):
    pompes("G", 0, 1.80, 3)
ob("rdc-arrivee-eau", "Arrivée d’eau : compteur, filtre, puis une vanne et un compteur par logement", "equipement", usage=dict(technique=True))
with place(2, 3.70, 4.05):
    arrivee_eau("G", 0, 0.95)
ob("rdc-chute-cuisines", "Chute des cuisines, dans l’angle de l’atelier", "equipement", usage=dict(technique=True))
tuyau("G", "laque", [(9.47, 0.53, cG), (9.47, 0.53, 0.0)], 0.052, 14)
cylindre("G", "laque", (9.47, 0.53, 0.55), (9.47, 0.53, 0.75), 0.060, 14)
cylindre("G", "noir", (9.41, 0.53, 0.65), (9.40, 0.53, 0.65), 0.040, 12)
ob("rdc-evacuation-evier", "Évacuation de l’évier du 1er, apparente sous le plafond de l’atelier", "equipement")
pente = lambda y: 2.420 + 0.0158 * (y - 0.66)  # 1,6 % : dans les 10 cm du faux plafond, il n'en resterait que 0,4
tuyau("G", "laque", [(9.47, 6.50, th), (9.47, 6.50, pente(6.50)), (9.47, 0.70, pente(0.70)), (9.47, 0.56, 2.27)], 0.0315, 14, 0.06, 6, 0.6)
collerette("G", (9.47, 6.50, th), (0, 0, -1), 0.0315)
bague("G", "laque", (9.47, 0.53, 2.29), (0, 0, 1), 0.052, 0.16, 0.005)
for y in (0.98, 1.50, 2.10, 2.98, 3.60, 4.20, 4.80, 5.40, 6.00):
    collier("G", (9.47, y, pente(y)), (0, 1, 0), 0.0315, (9.55, y, pente(y)))
ob("rdc-tableau-electrique", "Tableau électrique et baie réseau", "equipement", usage=dict(technique=True))
with place(3, 4.30, 6.20):
    tableau_elec("G", 0, 0.65, modules=True)
ob("rdc-vases", "Vases d’expansion chauffage et sanitaire", "equipement")
vase("G", 0.66, 4.76, 1.72, 0.17, "rouge", [(0.48, 4.76, 1.38), (0.48, 4.76, 0.857), (0.48, 4.18, 0.857), (0.87, 4.18, 0.857)])  # sur le collecteur du chauffage
vase("G", 0.66, 5.28, 1.72, 0.17, "blanc", [(0.48, 5.28, 1.38), (0.48, 5.28, 0.32), (0.48, 5.98, 0.32), (0.64, 6.05, 0.32)])  # au bas du ballon 1
for y, z, axe in ((4.76, 0.97, (0, 0, 1)), (4.46, 0.857, (0, 1, 0)), (5.28, 1.16, (0, 0, 1)), (5.28, 0.50, (0, 0, 1)), (5.62, 0.32, (0, 1, 0))):
    collier("G", (0.48, y, z), axe, 0.009, (0.45, y, z))
solid("G", 0.45, 4.55, 0.86, 5.49, 1.2, 2.0)  # à hauteur de visage : on ne passe pas dessous
ob("rdc-vmc", "Ventilation double flux du logement 1", "equipement", usage=dict(technique=True))
centrale_vmc("G", 0.45, 4.62, 2.02, portes=True, condensats=[(0.535, 5.53, 2.02), (0.535, 5.53, 1.74), (0.535, 5.60, 1.74), (0.535, 5.60, 1.84), (0.535, 5.67, 1.84), (0.535, 5.67, 0.10),
                                                             (0.49, 5.76, 0.095), (0.49, 6.572, 0.085), (1.268, 6.572, 0.065), (1.268, 5.985, 0.050), (1.268, 5.985, 0.004)])  # par le pied des murs, jusqu'au siphon de sol
for z in (0.42, 1.36):
    collier("G", (0.535, 5.67, z), (0, 0, 1), 0.016, (0.45, 5.67, z))
for y0, x1 in ((5.44, 2.885), (5.29, 3.03), (5.14, 3.175), (4.99, 3.32)):  # air neuf et rejet, soufflage et reprise vers le 1er
    gaine_air("G", [(0.90, y0, 2.38), (0.90, y0, 2.575), (x1, y0, 2.575), (x1, 5.68, 2.575)])
for x in (1.45, 2.05):
    box("G", "bac", (x - 0.018, 4.885, 2.470), (x + 0.018, 5.545, 2.5055), lm=0.3)
    for y in (4.90, 5.53):
        barre("G", (x, y, 2.462), (x, y, cG), "acier", 0.004, 6)
ob("rdc-reseaux-plafond", "Tuyaux isolés sous plafond, vers la colonne technique", "equipement")
NAPPE = [(3.54, 3.64, 4.17, 4.17, 3.345, 0.020, "manchon"), (2.585, 2.515, 4.215, 4.215, 3.235, 0.026, "isolant")]  # x de l'aller et du retour, y du départ, puis virage (y, x), rayon, manchon : les virages s'emboîtent
NAPPE += [(2.3625 - 0.6 * i, 2.2375 - 0.6 * i, 4.18, 4.325 + 0.11 * i, 3.125 - 0.11 * i, 0.024, "isolant") for i in range(3)]
for xa, xr, y0, y1, x1, r, m in NAPPE:
    for x, h, k in ((xa, 2.36, "bleu" if m == "manchon" else "rouge"), (xr, 2.43, "bleu")):
        isole("G", [(x, y0, 2.28), (x, y0, h), *([(x, y1, h)] if y1 > y0 else []), (x1, y1, h), (x1, b + 0.012, h)], r, m=m)
        bague("G", k, (x1, 5.40, h), (0, 1, 0), r, 0.034)
        bague("G", "acier", (x1, 4.86, h), (0, 1, 0), r, 0.020, 0.003)
        for q in (2.02, 2.72):
            if min(xa, xr) < q < x1 and y1 > 4.17:
                bague("G", "acier", (q, y1, h), (1, 0, 0), r, 0.020, 0.003)
for q, y0 in ((2.72, 4.05), (2.02, 4.05)):  # consoles au mur
    box("G", "bac", (q - 0.018, y0, 2.298), (q + 0.018, 4.60, 2.333), skip="S", lm=0.3)
    rbox("G", "bac", (q - 0.030, y0, 2.240), (q + 0.030, y0 + 0.006, 2.390), 0.002, 1)
box("G", "bac", (2.795, 4.842, 2.298), (3.425, 4.878, 2.333), lm=0.3)
for q in (2.812, 3.408):
    barre("G", (q, 4.86, 2.288), (q, 4.86, cG), "acier", 0.004, 6)
for q, z0 in ((1.14, 2.375), (2.10, 2.150)):  # rails du mur nord
    box("G", "bac", (q - 0.018, 6.578, z0), (q + 0.018, 6.60, 2.590), skip="N", lm=0.3)
    for k, x0, r in (("pa", 0.735, 0.024), ("c1", 0.845, 0.018), ("pr", 1.065, 0.024), ("f1", 1.22, 0.018), ("f2", 1.41, 0.018), ("c2", 1.675, 0.018), ("bo", 1.785, 0.015)):
        if x0 < q:
            collier("G", (q, yl, ZL[k]), (1, 0, 0), r, (q, 6.578, ZL[k]))

# ---------------------------------------------------------------- garage sous la terrasse : une voiture par porte, portières des conducteurs côté milieu
for k, nom, sens, h, m, toile_ in (("P2", "Voiture au garage sous sa housse, porte ouest, en marche arrière (gabarit 4,40 × 1,82 m)", -1, 1.56, "auto2", "housse"), ("P3", "Voiture au garage, porte est, compacte (gabarit 4,25 × 1,80 m)", 1, 1.53, "auto3", "")):
    r = STA[k]
    ob(f"rdc-voiture-{k[1]}", nom, "vehicule", usage=dict(voitures=1))
    voiture("G", (r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 0, sens * pi / 2, r[3] - r[1], r[2] - r[0], h, m, housse=toile_)
for o, q in zip(dense_ob["G"], dense["G"]):  # au droit du rétroviseur, la housse s'appuie contre le mur au lieu d'y entrer de 2 cm
    if o == "rdc-voiture-2":
        q[1][:, 0] = np.maximum(q[1][:, 0], W + 0.003)
# ---------------------------------------------------------------- sous la maison : point d’eau, batteries, matériel de neige près de la porte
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
        fiche("G", (0.249 + 0.071 * i, -0.009, 1.15), (0, -1, 0), [(0.262 + 0.058 * i, -0.055, 1.02), (0.5 * (x + 0.122) + 0.5 * (0.275 + 0.045 * i), -0.050, 0.945), (x + 0.122, -0.085, 0.925), (x + 0.122, -0.122, 0.933)])
    for x, m in ((0.16, "blanc"), (0.46, "bleu")):
        casque("G", x, -0.24, 0.32, m, 0.3 - x)
    rbox("G", "inox", (-0.051, -0.480, 0.86), (-0.049, 0, 1.26), 0.0008, 1)  # joue contre les éclaboussures du bac à laver
    rbox("G", "inox", (-0.050, -0.480, 0.909), (0.022, 0, 0.911), 0.0008, 1)
    solid("G", 0, -0.48, 0.64, 0, 0, 1.0)
# matériel de neige et luges, au mur sud, à côté de la porte
ob("rdc-outils-neige", "Pelles à neige, balai et outils de jardin", "mobilier", usage=dict(rangement=True))
with place(2, 5.72, g_):
    outils_muraux("G", 0, 0.52)
ob("rdc-fraise-neige", "Fraise à neige", "equipement")
with place(2, 5.02, g_):
    fraise_a_neige("G", 0)
ob("rdc-luges", "Luges et raquettes", "decoration", usage=dict(rangement=True))
with place(2, 4.10, g_):  # debout contre le mur : une luge en bois, une en plastique, une paire de raquettes
    with penche((0.22, -0.30, 0.012), rx=pi / 2 - 0.13):
        luge_bois("G")
    with penche((0.665, -0.145, 0.425), rx=pi / 2 - 0.12):
        luge_plastique("G", "rouge")
    for i, x in enumerate((0.555, 0.775)):
        with penche((x, -0.045, 1.42 + 0.015 * i), rx=pi / 2, ry=0.03 - 0.07 * i):
            raquette("G", "bleu")
        cylindre("G", "noir", (x, 0, 1.655), (x, -0.075, 1.665), 0.005, 8)
solid("G", 3.10, g_, 4.06, g_ + 0.45, 0, 0.95)
ob("rdc-tri", "Bacs de tri, à côté de la porte de l’atelier", "mobilier", usage=dict(rangement=True))
for i, m in enumerate(("jaune", "vert", "joint")):
    bac_tri("G", 5.90 + i * 0.235, 0.46, 0, m)
solid("G", 5.88, 0.45, 6.60, 0.74, 0, 0.6)
ob("rdc-extincteur-1", "Extincteur du garage, près de la porte de la maison", "equipement")
with place(0, 10.45, gy1 - ge):
    extincteur("G", 0.62)
ob("rdc-extincteur-2", "Extincteur de l’atelier, près de la porte coupe-feu", "equipement")
with place(3, tx1, 4.30):  # à plus de 3 m des batteries en charge : on l’atteint même si l’une d’elles brûle
    extincteur("G", 0.50)
ob("rdc-detecteur-fuite", "Détecteur de fuite relié à la coupure d’eau", "equipement")
detecteur_fuite("G", 1.34, 5.72, 0)
ob("rdc-borne-recharge", "Borne de recharge, entre les deux voitures", "equipement", usage=dict(recharge=1))
b_ = BAT["stationnement"]["borne"]
with place(0, (b_[0] + b_[2]) / 2, b_[3]):
    borne("G", 0)
ob("rdc-attente-borne-2", "Fourreau et protection réservés pour une seconde borne, à côté de la première", "equipement")
rbox("G", "blanc", (b_[2] + 0.22, b_[3] - 0.05, 1.10), (b_[2] + 0.34, b_[3], 1.26), 0.01)
# ---------------------------------------------------------------- atelier de bricolage du propriétaire : le bois contre le local technique, le métal à l’est, le milieu libre
ob("rdc-tour-bois", "Tour à bois, 1 m entre pointes", "equipement", usage=dict(machine=1))
with place(0, ATL["tour_bois"]["rect"][0], ATL["tour_bois"]["rect"][3]):
    tour_bois("G", 0)
fiche("G", (2.2445, tn - 0.009, 1.10), (0, -1, 0), [(2.225, 3.915, 0.96), (2.20, 3.934, 0.72), (2.02, 3.936, 0.615), (1.55, 3.936, 0.60), (1.10, 3.934, 0.605), (0.92, 3.87, 0.62), (0.87, 3.76, 0.63)])
for x in (1.30, 1.70, 2.06):  # cavaliers
    rbox("G", "blanc", (x - 0.007, tn - 0.018, 0.592 + 0.02 * (x > 2)), (x + 0.007, tn, 0.612 + 0.02 * (x > 2)), 0.003, 1)
ob("rdc-outils-tour", "Gouges, planes et bédanes du tour, à portée de main", "mobilier", usage=dict(rangement=True))
with place(0, 2.06, tn):  # sous les planches, sans les toucher ; on les tire vers soi, sans les soulever
    outils_tour("G", 1.20, 0.42, 4)
ob("rdc-etabli-bois", "Établi de menuisier, contre le local technique", "mobilier")
_e = ATL["etabli_bois"]
with place(0, _e[0], _e[3]):
    etabli_menuisier("G", 0, _e[2] - _e[0], _e[3] - _e[1])
ob("rdc-ratelier-planches", "Râtelier des planches et des longueurs, au-dessus de l’établi et du tour", "mobilier", usage=dict(rangement=True))
with place(0, 0.75, tn):
    ratelier_long("G", 1.85, 3.25, 0.40, (0.0, 0.24), 4, "planches")
ob("rdc-ventilation-garages", "Aération haute du garage, grille intérieure", "equipement")
with place(2, (GP[0][0] + GP[0][1]) / 2, ge):  # derrière la grille de façade ; l’air entre par les grilles basses des portes
    grille_air("G", 0, 2.455, 0.60, 0.08, "bac")
fx, fy = ATL["fraiseuse"]["origine"]
ob("rdc-fraiseuse", "Fraiseuse Ernault-Somua Z1C du propriétaire, contre le mur nord", "equipement", usage=dict(machine=1))
with place(0, fx, fy):
    fraiseuse("G", 0)
ob("rdc-etabli", "Établi de l’atelier, tiroirs et étau", "mobilier", usage=dict(rangement=True, atelier=1))
bx, by = ATL["etabli"][2], ATL["etabli"][3]
with place(3, bx, by):
    etabli("G", 0, by - ATL["etabli"][1], bx - ATL["etabli"][0])
ob("rdc-scie-onglet", "Scie à onglet, au bout de l’établi", "equipement", usage=dict(machine=1))
with place(3, bx, by):
    scie_onglet("G", 0.36, -0.22, 0.92)
fiche("G", (tx1 - 0.009, 2.72, 1.06), (-1, 0, 0), [(9.49, 2.76, 0.950), (9.49, 2.90, 0.927), (9.485, 3.06, 0.927), (9.47, 3.20, 1.00), (9.40, 3.24, 1.20)])
ob("rdc-panneau-atelier", "Panneau d’outils à main", "mobilier", usage=dict(rangement=True))
with place(3, bx, by - 0.68):
    panneau_outils("G", 1.15, 1.70, 0.84)
ob("rdc-ratelier-barres", "Râtelier des barres et profilés, éclairage de l’établi dessous", "mobilier", usage=dict(rangement=True))
with place(3, bx, by + 0.07):
    ratelier_long("G", 2.10, 3.10, 0.27, (0.0, 0.14))
ob("rdc-compresseur", "Compresseur d’air, sous l’établi", "equipement")
with place(3, bx, by):
    compresseur("G", 0.99, -0.33, 0)
    lathe("G", "noir", [(0.026, 0), (0.026, 0.004), (0.022, 0.006), (0.0001, 0.005)], (1.04, -0.055, 0.92), 18)  # passe-câble dans le plateau
fiche("G", (tx1 - 0.009, 2.649, 1.06), (-1, 0, 0), [(9.505, 2.625, 0.985), (9.495, 2.61, 0.93), (9.49, 2.61, 0.80), (9.44, 2.64, 0.56), (9.36, 2.68, 0.50)])
ob("rdc-caisse-bois", "Caisse de chutes de bois, au pied du mur sud", "decoration")
with place(2, 1.95, ty0):
    ph("G", "wooden_crate_01", (0.30, -0.24, 0), 0, 0.7)
ob("rdc-perceuse", "Perceuse à colonne", "equipement", usage=dict(machine=1))
with place(3, bx, by + 0.53):
    perceuse_colonne("G", 0)
fiche("G", (tx1 - 0.009, 2.791, 1.06), (-1, 0, 0), [(9.505, 2.86, 0.955), (9.53, 3.05, 0.930), (9.535, 3.40, 0.932), (9.535, 3.64, 0.935), (9.53, 3.80, 1.02), (9.49, 3.93, 1.20), (9.47, 3.97, 1.33)])
ob("rdc-touret", "Touret à meuler et à brosser, près de la porte", "equipement", usage=dict(machine=1))
with place(3, bx, 1.04):
    touret("G", 0)
fiche("G", (tx1 - 0.009, 1.679, 1.06), (-1, 0, 0), [(9.50, 1.62, 0.955), (9.53, 1.48, 0.932), (9.53, 1.27, 0.945), (9.525, 1.08, 0.93), (9.45, 0.92, 0.94), (9.36, 0.86, 0.975)])
ob("rdc-visserie", "Rayonnage de visserie et mallettes d’outils", "mobilier", usage=dict(rangement=True))
with place(2, 2.95, ty0):
    visserie("G", 0)
ob("rdc-aspiration-atelier", "Aspirateur d’atelier à cyclone", "equipement")
aspiration_copeaux("G", 4.20, 3.60, 0)
fiche("G", (3.8955, tn - 0.009, 1.10), (0, -1, 0), [(3.92, 3.90, 1.00), (4.00, 3.84, 0.93), (4.09, 3.79, 0.97), (4.145, 3.735, 1.08)])
ob("rdc-caisse-outils", "Coffre à outils sur roulettes, sous l’établi", "decoration")
with place(3, bx, by):
    coffre_roulant("G", 1.72, -0.36, 0)
    ph("G", "metal_tool_chest", (1.72, -0.36, 0.13), 0)
ob("rdc-tableau-atelier", "Tableau électrique à clé de l’atelier, arrêt d’urgence et prise de puissance", "equipement")
with place(0, 8.76, ty1):
    tableau_elec("G", 0.55, 0.34, 0.48, 2, 0.10)
    arret_urgence("G", 0.42, 0, 1.32)
    rbox("G", "blanc", (0.14, -0.040, 1.825), (0.20, 0, th), 0.003, 1)
with place(0, fx + 2.255, ty1):
    rbox("G", "rouge", (-0.045, -0.060, 1.05), (0.045, 0, 1.18), 0.010, 1)
    cylindre("G", "rouge", (0, -0.055, 1.10), (0, -0.105, 1.075), 0.032, 16)
    sweep("G", "noir", coude([(0, -0.10, 1.08), (-0.02, -0.15, 0.86), (-0.16, -0.17, 0.48), (-0.42, -0.19, 0.34), (-0.52, -0.26, 0.34)], 0.12), 0.011, 7)
ob("rdc-extincteur-3", "Extincteur de l’atelier, à côté de la porte vitrée", "equipement")
with place(2, 9.00, ty0):
    extincteur("G", 0.45)
ob("rdc-trousse-secours", "Armoire de premiers secours", "equipement")
with place(3, bx, 1.12):
    trousse_secours("G", 1.42)
ob("rdc-tenue-atelier", "Blouse et protections de l’atelier", "decoration")
with place(1, 4.40, 5.56):
    tenue("G", 0)
ob("rdc-tapis-atelier", "Tapis antifatigue et repérage au sol de la fraiseuse", "decoration")
for q in ((bx - 1.24, by - 2.37, bx - 0.68, by - 0.15), (fx + 0.615, fy - 2.12, fx + 1.895, fy - 1.40)):
    tapis_pastilles("G", *q, 0)
for q in ((fx + 0.475, fy - 2.22, fx + 1.955, fy - 2.17), (fx + 0.475, fy - 2.17, fx + 0.525, fy - 1.34)):
    box("G", "jaune", (*q[:2], 0), (*q[2:], 0.002), skip="B", lm=0.8)
ob("rdc-tour-bois", "Tour à bois, 1 m entre pointes", "equipement")
copeaux("G", 1.32, 3.36, 0.62, 0.20, 0, 150, 5)  # copeaux du balustre en cours, sous le tour et devant
ob("rdc-etabli-bois", "Établi de menuisier, contre le local technique", "mobilier")
copeaux("G", 3.05, 2.98, 0.75, 0.30, 0, 74, 9)
with place(0, _e[0], _e[3]):
    copeaux("G", 0.98, -0.52, 0.22, 0.07, 0.921, 22, 3)
ob("rdc-tabouret-atelier", "Tabouret d’atelier", "mobilier")
tabouret("G", bx - 0.98, by - 1.73, 0.014, "chene", 0.606)  # posé sur le tapis
ob("rdc-rayonnants-atelier", "Panneaux rayonnants électriques, à la demande", "equipement")
for x, y in ((7.72, 1.35), (7.72, 2.55), (1.05, 1.65), (2.90, 1.65)):
    rayonnant(x, y, x + 0.60, y + 1.0, th)
ob("rdc-extraction-atelier", "Extracteur d’air commandé de l’atelier ; rejet par la grille de façade", "equipement")
bouche_vmc("G", 5.95, 0.80, th)
ob("rdc-detecteur-5", "Détecteur de fumée interconnecté, au-dessus des batteries", "equipement")
detecteur("G", 5.45, 6.05, th)

# ---------------------------------------------------------------- sécurité et appareillage du niveau
for i, (nom, x, y, z) in enumerate((("chaleur interconnecté, atelier, côté métal", 6.55, 2.35, th), ("chaleur interconnecté, atelier, côté bois", 2.4, 1.85, th), ("fumée interconnecté, local technique", 1.25, 4.68, cG), ("chaleur interconnecté, garage", 12.72, 2.6, gh))):
    ob(f"rdc-detecteur-{i + 1}", f"Détecteur de {nom}", "equipement")
    detecteur("G", x, y, z)

appareillage("G", [("i", 2, 6.52, g_, 1.10, 2), ("i", 3, W - g_, 4.42, 1.10, 1), ("i", 1, W, 4.42, 1.10, 1), ("i", 1, 4.40, 5.51, 1.10, 1), ("p", 0, 5.48, DP - g_, 1.15, 3),
                    ("i", 2, 12.32, ge, 1.28, 2), ("p", 0, 13.30, gy1 - ge, 1.10, 2), ("p", 3, tx1, by - 1.90, 1.06, 3), ("p", 3, tx1, by - 0.93, 1.06, 3), ("p", 0, 2.28, tn, 1.10, 2), ("p", 0, 3.86, tn, 1.10, 2), ("p", 0, 9.38, ty1, 1.10, 2),
                    ("i", 3, ax1 - ea - 0.055, -2.30, az + 1.10, 1, 0.0, True), ("p", 2, 4.90, ay0 + 0.138, az + 1.16, 2, 0.0, True)])  # local vélos et skis : sur un potelet et sur le fond de l’établi, jamais sur la tôle
rbox("G", "noir", (ax1 - ea - 0.055, -2.345, az + 0.006), (ax1 - ea - 0.015, -2.255, az + 1.17), 0.003, 1)  # potelet de l’interrupteur, alimenté par le sol
rbox("G", "noir", (ax1 - ea - 0.095, -2.365, az), (ax1 - ea - 0.012, -2.235, az + 0.006), 0.002, 1)
ob("rdc-appareillage", "Interrupteurs et prises, rez-de-chaussée", "equipement")
for p, u in ((((9.539, 1.861, 1.06), (9.539, 2.609, 1.06)), (1, 0, 0)), (((9.539, 2.831, 1.06), (9.539, 3.06, 1.06), (9.539, 3.06, th)), (1, 0, 0)), (((9.539, 4.42, 1.14), (9.539, 4.42, th)), (1, 0, 0)),
             (((9.38, ty1 - 0.011, 1.14), (9.38, ty1 - 0.011, th)), (0, 1, 0)), (((5.48, ty1 - 0.011, 1.19), (5.48, ty1 - 0.011, th)), (0, 1, 0)), (((fx + 2.255, ty1 - 0.011, 1.18), (fx + 2.255, ty1 - 0.011, 1.60), (8.76, ty1 - 0.011, 1.60)), (0, 1, 0))):
    tube_elec("G", p, u)  # tubes apparents sur les murs de pierre
ob("rdc-wifi", "Point d’accès Wi-Fi du garage et de l’atelier", "equipement")
point_wifi("G", (5.60, 3.10, th))

# ---------------------------------------------------------------- local vélos et skis (appentis existant) : vélos contre la maison, skis en face, banc au fond, établi près de la porte ; tout est posé, rien n’est fixé aux plaques
F("G", "ext-abri-tole", ax0, ay0, ax1, ay1, az)
CV = ("auto2", "laquev", "noirmat", "bleu", "auto3", "auto1", "rouge")  # peintures de cadre
NV, PV = 13, 0.388
ob("rdc-velos", "Vélos : treize places semi-verticales", "vehicule", usage=dict(velos=NV))
roues = []  # axe de chaque roue avant : une traverse par hauteur
for i in range(NV):  # un vélo sur deux est surélevé : 78 cm entre deux guidons à la même hauteur
    enfant = i in (0, 6, 12)  # vélos d'enfant, au guidon plus court, aux deux bouts et au milieu ; avancés pour toucher eux aussi leur traverse
    velo("G", ax0 + 0.37 + i * PV, -0.73 if enfant else -0.90, az + 0.25 * (i % 2), 68, CV[(i * 3) % 7], 1, not enfant)
    roues.append((ax0 + 0.37 + i * PV, az + 0.25 * (i % 2) + (0.78 if enfant else 1.0) * (0.345 + 1.12 * math.sin(math.radians(68)))))
solid("G", ax0 + ea, -1.24, ax1 - ea, 0, az, 1.9)
ob("rdc-supports-velos", "Supports des vélos", "mobilier")
support_velos("G", ax0 + 0.11, ax1 - 0.11, -0.132, az, roues)
for i in range(1, NV, 2):
    rehausse_velo("G", ax0 + 0.37 + i * PV, -0.90, az)
ob("rdc-ratelier-skis", "Râtelier : 13 paires de skis et 2 snowboards", "mobilier", usage=dict(skis=13, snowboards=2))
with place(2, 4.14, ay0 + ea + 0.05):
    ratelier("G", az, 2.50, 13, 2)
ob("rdc-seche-chaussures", "Séchoir à chaussures, 16 paires, air tiède sur minuterie", "equipement", usage=dict(chaussures=16))
with place(2, 1.55, ay0 + ea + 0.02):
    seche_chaussures("G", az, 1.20, 4, 4)
ob("rdc-banc", "Banc commun, patères et tablette à casques", "mobilier", usage=dict(places_banc=3))
with place(1, ax0 + ea, -2.92):
    banc_lattes("G", 0, -0.47, 1.50, -0.07, az)
    part("pateres", "patères et tablette", "mobilier")
    for x in (0.10, 1.36):  # deux montants posés au sol derrière le banc portent patères et tablette : la paroi reste libre, sans un trou
        rbox("G", "noir", (x, -0.056, az + 0.006), (x + 0.04, -0.016, az + 1.66), 0.003, 1)
        rbox("G", "noir", (x - 0.02, -0.13, az), (x + 0.06, -0.012, az + 0.006), 0.002, 1)
        box("G", "noir", (x + 0.005, -0.31, az + 1.635), (x + 0.035, -0.056, az + 1.66), skip="N", lm=0.4)
        barre("G", (x + 0.02, -0.285, az + 1.637), (x + 0.02, -0.050, az + 1.56), "noir", 0.007, 8)
    rbox("G", "chene", (0, -0.078, az + 1.44), (1.50, -0.056, az + 1.53), 0.004, 1)
    for i in range(6):
        cylindre("G", "noir", (0.125 + 0.25 * i, -0.076, az + 1.485), (0.125 + 0.25 * i, -0.131, az + 1.495), 0.008, 8)
    rbox("G", "chene", (0, -0.335, az + 1.66), (1.50, -0.057, az + 1.685), 0.004, 1)
    part("affaires", "casques et veste", "decoration")
    casque("G", 0.30, -0.195, az + 1.685, "blanc", 0.25)
    casque("G", 0.72, -0.195, az + 1.685, "bleu", -0.15)
    manteau("G", 1.125, -0.118, az + 1.500, "toilebleue", 0.70, 3)
    part(None)
ob("rdc-tapis-local", "Tapis gratte-neige, à la porte", "decoration")
tapis_pastilles("G", 4.62, -2.06, 5.50, -1.24, az)
ob("rdc-entretien-velos", "Poste d’entretien des vélos : établi, étau, étagère et pompe à pied", "mobilier", usage=dict(rangement=True))
with place(2, ax1 - 0.13, ay0 + 0.075):
    etabli("G", az, w=1.30, p=0.56, h=0.92, tiroirs=(0.06, 0.56), etau=1.08)
    for x in (0.10, 1.16):  # deux montants vissés à l'établi portent l'étagère, le fond et la prise : rien ne touche la tôle
        rbox("G", "noir", (x, -0.045, az + 0.80), (x + 0.04, -0.005, az + 1.60), 0.003, 1)
        box("G", "noir", (x + 0.007, -0.22, az + 1.39), (x + 0.033, -0.045, az + 1.42), skip="N", lm=0.3)
    rbox("G", "chene", (0.05, -0.063, az + 0.985), (1.25, -0.045, az + 1.33), 0.002, 1)
    box("G", "chene", (0.05, -0.24, az + 1.42), (1.25, -0.047, az + 1.445), lm=0.5)
    for i, m in enumerate(("bac", "bleu", "laquev")):
        bac_plastique("G", m, 0.12 + i * 0.36, -0.235, 0.42 + i * 0.36, -0.052, az + 1.446, (0.17, 0.12, 0.15)[i])
        colle("G", f"caisse{(2, 4, 3)[i]}", (0.27 + i * 0.36, -0.2292, az + 1.446 + (0.17, 0.12, 0.15)[i] * 0.42), 0.120)
x, y = ax1 - 0.17, -3.05  # pompe à pied, contre la paroi est
rbox("G", "noir", (x - 0.05, y - 0.13, az), (x + 0.05, y + 0.13, az + 0.018), 0.006, 1)
cylindre("G", "acier", (x, y, az + 0.018), (x, y, az + 0.52), 0.019, 12)
cylindre("G", "inox", (x, y, az + 0.52), (x, y, az + 0.64), 0.006, 8)
cylindre("G", "noir", (x, y - 0.12, az + 0.64), (x, y + 0.12, az + 0.64), 0.014, 10)
cylindre("G", "blanc", (x - 0.022, y, az + 0.10), (x - 0.040, y, az + 0.10), 0.033, 14)
sweep("G", "caoutchouc", [(x, y + 0.02, az + 0.05), (x - 0.03, y + 0.10, az + 0.10), (x - 0.03, y + 0.07, az + 0.42), (x - 0.02, y + 0.02, az + 0.60)], 0.007, 6)
# joints sciés de la dalle de l’atelier, 4 mm, au plus tous les 3 m : un béton de cette taille en a toujours
ob("rdc-sol-atelier", "Sol de l’atelier", "sol")
for x in (3.42, 6.46):
    box("G", "joint", (x - 0.002, 0.45, 0), (x + 0.002, tn if x < 4.35 else ty1, 0.0006), skip="BNSEW", lm=0.3)
box("G", "joint", (0.45, 2.20, 0), (tx1, 2.204, 0.0006), skip="BNSEW", lm=0.3)

random.setstate(TIRAGES)  # 254 tirages, le nombre d’avant les corrections de cette nuit : le bois des étages garde son fil, quoi que l’on change ici
for _ in range(254):
    random.random()
