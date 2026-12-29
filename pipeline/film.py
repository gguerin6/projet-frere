"""Film de la visite, tiré des vues à 360 degrés déjà calculées : ni modèle 3D, ni Blender, quelques minutes de calcul et moins d'un gigaoctet de mémoire.

Usage : python pipeline/film.py --planche               début, milieu et fin de chaque plan, avec sa phrase. À regarder avant de lancer le film
        python pipeline/film.py                         le film, 1920 x 1080, 30 images par seconde, muet : moins de 60 Mo, moins de dix minutes à quatre fils
        python pipeline/film.py --format telephone      le même debout, 1080 x 1920, cadré pour un téléphone ; 4k : 3840 x 2160 ; essai : 1280 x 720
        python pipeline/film.py n1-sejour n2-salon      ces plans seulement, dans cet ordre
        python pipeline/film.py --instants 2,31.5       ces instants du film, en images fixes ; --extrait 30,36 : ces secondes seulement
        --tours <dossier>  vues lues ailleurs que dans core/lighting/tours ; --fils 4 ; --crf 19 ; --duree 105 ; --sortie <fichier> (sinon .cache/film/)

- L'appareil est celui d'un photographe d'architecture sur son trépied : il pivote lentement, part et s'arrête en douceur. Il ne se déplace pas : une vue à 360 degrés
  n'a pas de relief, un vrai travelling ferait glisser les meubles devant les murs. Le champ se resserre de trois degrés pendant le plan, rien de plus.
- Verticales droites : pour montrer le sol ou le toit, le cadre se décale (décentrement), l'appareil ne penche jamais. La maison, vue de la cour, se découvre ainsi de haut en bas.
- Champ vertical de 55 à 62 degrés, 70 à 78 debout : au-delà, une lampe ou une table s'étire au bord de l'image ; en deçà, une vue de 2 048 points par face manque de détail
  pour 1 080 lignes.
- Netteté : chaque vue est d'abord déroulée sur un cylindre, plus finement que ses faces (Lanczos), puis chaque point du film est la moyenne de quatre points de ce ruban.
  Les murs unis y sont lissés : la compression des vues y laisse des paliers que l'on verrait glisser avec l'image.
- vue="soir" : la vue du soir ; "jour-hiver", "jour-soir", "hiver-nuit" : le même cadre, de l'été à la neige, du jour au soir (nuit : le soir sous la neige). Le plan est sauté si la vue manque ; les autres s'étirent, la durée totale reste.
- Le grain est le même partout : il unit des vues calculées une à une, et cache les paliers de la vidéo elle-même.
- Ni nom, ni adresse, ni musique ; une piste sonore muette, sans laquelle certaines messageries refusent un film.
"""
import argparse
import concurrent.futures
import itertools
import json
import math
import os
import shutil
import subprocess
import sys
import threading
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"  # avant numpy : le travail se partage par image, dans film()
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
sys.path.insert(0, RACINE + "/pipeline")
import cube360  # noqa: E402

FORMATS = {"film": (1920, 1080), "telephone": (1080, 1920), "4k": (3840, 2160), "essai": (1280, 720)}
_p = argparse.ArgumentParser()
_p.add_argument("plans", nargs="*")
_p.add_argument("--format", default="film", choices=FORMATS)
_p.add_argument("--tours", default=RACINE + "/core/lighting/tours")
_p.add_argument("--sortie", default="")
_p.add_argument("--duree", type=float, default=0)
_p.add_argument("--fils", type=int, default=4)
_p.add_argument("--crf", type=float, default=19)
_p.add_argument("--planche", action="store_true")
_p.add_argument("--instants", default="")
_p.add_argument("--extrait", default="")
ARGS = _p.parse_args()
cv2.setNumThreads(1)
W, H = FORMATS[ARGS.format]
if ARGS.planche:
    W, H = (960, 540) if W > H else (450, 800)
DEBOUT, U = H > W, min(W, H) / 1080  # U : unité des textes et du grain
IPS, FONDU, CARTON, DUREE, SOIR = 30, 0.8, 8.0, 105.0, 7.0  # images par seconde ; en secondes : fondu enchaîné, carton de fin, film entier, et ce que le soir y ajoute
TITRE_S = 4.2  # secondes pendant lesquelles le titre reste, dès la première image : c'est elle qu'une messagerie montre avant la lecture
DOUCEUR = 0.26  # part de chaque plan prise par le départ, et autant par l'arrêt
OBTURATEUR = 0.3  # flou de bougé, part de l'intervalle entre deux images : assez pour que des barreaux ne scintillent pas, trop peu pour ramollir
PALIER = 1.5 / 255  # en deçà de cet écart, une variation du mur est un palier de compression, pas une matière (lisse)
NETTETE = 0.25  # accentuation du ruban : rend ce que la moyenne de quatre points adoucit
GRAIN = 0.004
POINTS = [(-0.375, 0.125, -0.125), (0.125, 0.375, -0.375), (0.375, -0.125, 0.125), (-0.125, -0.375, 0.375)]  # dans un point du film : décalages en largeur, en hauteur, dans le temps
if W * H > 4e6:
    POINTS = [(0, 0, 0)]  # en 4K, l'image est plus fine que les vues : rien à moyenner
CLARTE = np.array([0.2126, 0.7152, 0.0722], "f4")
PAPIER = np.array([0.969, 0.957, 0.933], "f4")  # couleurs de la visite : --paper
ENCRE = np.array([0.1039, 0.1587, 0.1461], "f4")  # et --ink, un peu assombrie, arrondie à des valeurs entières de la vidéo : sinon le carton de fin se marbre

AIRE = round(json.load(open(RACINE + "/core/generated/calques.json", encoding="utf-8"))["aires"]["n2-sejour-cuisine"][0])
TITRE, SOUS_TITRE = "Une maison de montagne", "Le projet, pièce par pièce"
FIN = ("Ce n’est encore qu’un projet.", "Aujourd’hui, la maison n’a que ses murs, son toit et ses dalles.", "Images calculées, décembre 2026.")
# lieu (core/data/tours.json) ; cap : direction de départ et de fin, en degrés, 0 au nord et 90 à l'ouest ; bas : degrés sous l'horizon ; champ : angle vertical (deux valeurs : départ, fin) ;
# s : secondes, avant mise à la durée du film ; debout : ce qui change pour le téléphone, qui voit moins large : l'appareil y tourne un peu plus
PLANS = [
    dict(lieu="ext-cour", cap=(32, 12), bas=(-36, -6), champ=59, s=12, texte="La maison existe déjà. À l’intérieur, tout est à faire.", debout=dict(cap=(25, 20), bas=(-39, -20), champ=(76, 78))),
    dict(lieu="n1-repas", cap=(140, 112), bas=9, champ=(58, 55), s=9, texte="Au 1er, un premier logement : on entre par la terrasse.", debout=dict(cap=(130, 104), bas=12, champ=(72, 69))),
    dict(lieu="n1-sejour", cap=(232, 203), bas=9, champ=(58, 55), s=9, texte="Le séjour s’ouvre au sud, sur le balcon.", debout=dict(cap=(220, 186), bas=12, champ=(72, 69))),
    dict(lieu="n1-chambre1", cap=(95, 121), bas=14, champ=(60, 57), s=8, texte="La grande chambre a sa porte-fenêtre.", debout=dict(cap=(106, 140), bas=16, champ=(72, 69))),
    dict(lieu="n2-cuisine", cap=(126, 103), bas=8, champ=(58, 55), s=9, texte=f"Au 2e, une seule grande pièce de {AIRE} mètres carrés.", debout=dict(cap=(122, 94), bas=11, champ=(72, 69))),
    dict(lieu="n2-repas", cap=(284, 256), bas=8, champ=(58, 55), s=9, texte="La table, entre l’escalier et les fenêtres.", debout=dict(cap=(282, 248), bas=12, champ=(72, 69))),
    dict(lieu="n2-salon", cap=(204, 176), bas=9, champ=(58, 55), s=9, texte="Le salon, contre le mur de pierre.", debout=dict(cap=(206, 172), bas=12, champ=(72, 69))),
    dict(lieu="n2-salle-bain", cap=(26, 0), bas=16, champ=(62, 60), s=8, texte="La baignoire, sous la fenêtre.", debout=dict(cap=(18, -14), bas=18, champ=(74, 72))),
    dict(lieu="combles-chambre2", cap=(188, 163), bas=12, champ=(60, 57), s=9, texte="Sous le toit, trois chambres.", debout=dict(cap=(190, 168), bas=13, champ=(72, 69))),
    dict(lieu="rdc-atelier-bois", cap=(318, 289), bas=8, champ=(58, 55), s=9, texte="En bas, un atelier pour le métal et le bois.", debout=dict(cap=(320, 288), bas=11, champ=(72, 69))),
    dict(lieu="ext-terrasse", vue="jour-hiver", cap=(148, 176), bas=4, champ=(58, 55), s=13, texte="Et la terrasse, face à la vallée, l’été comme l’hiver.", debout=dict(cap=(146, 180), bas=6, champ=(72, 69))),
    dict(lieu="ext-cour", vue="hiver-nuit", cap=(12, 32), bas=(-6, -36), champ=59, s=13, texte="Le soir, la maison s’allume.", debout=dict(cap=(20, 25), bas=(-20, -39), champ=(78, 76))),
    dict(lieu="n2-salon", vue="soir", cap=(188, 164), bas=9, champ=(58, 55), s=8, texte="Au salon, on baisse la lumière.", debout=dict(cap=(192, 166), bas=12, champ=(72, 69))),
]


# ---------- la vue, déroulée sur un cylindre ----------
def sur_face(x: np.ndarray, y: np.ndarray, z: np.ndarray, i: int) -> tuple:
    """direction (est, nord, haut) -> abscisse, ordonnée vers le bas et profondeur sur la face i de cube360.py"""
    return ((y, -z, x), (-y, -z, -x), (x, -y, z), (x, y, -z), (x, -z, -y), (-x, -z, y))[i]


def hors_face(i: int, s: np.ndarray, t: np.ndarray) -> tuple:
    """l'inverse : point de la face i -> direction"""
    u = np.ones_like(s)
    return ((u, s, -t), (-u, -s, -t), (s, -t, u), (s, t, -u), (s, -u, -t), (-s, u, -t))[i]


def aplomb(a: np.ndarray, force: float) -> np.ndarray:
    """valeurs sur 8 bits -> 16 bits, teintes remises d'aplomb : l'inverse de etale (tours.py)"""
    a = a.astype("f4") / 255
    if force:
        y = (a @ np.array([0.299, 0.587, 0.114], "f4"))[..., None]
        d = a - y
        a = y + d / (1 + force - force * np.maximum(d / (1.0001 - y), -d / (y + 0.0001)).max(-1, keepdims=True).clip(0, 1))
    return (a.clip(0, 1) * 65535 + 0.5).astype("u2")


def bordee(F: list, force: float, i: int, m: int) -> np.ndarray:
    """la face i, bordée de m points pris sur ses voisines : le ruban passe de l'une à l'autre sans couture"""
    n = F[i].shape[0]
    g = np.empty((n + 2 * m, n + 2 * m, 3), "u2")
    for a in range(0, n, 256):
        g[m + a : m + min(a + 256, n), m:-m] = aplomb(F[i][a : a + 256], force)
    c = ((np.arange(n + 2 * m) + 0.5 - m) / n * 2 - 1).astype("f4")
    tout, avant, apres, coeur = np.s_[:], np.s_[:m], np.s_[-m:], np.s_[m:-m]
    for l, k in ((avant, tout), (apres, tout), (coeur, avant), (coeur, apres)):
        x, y, z = hors_face(i, *np.meshgrid(c[k], c[l]))
        for j in range(6):
            p, q, w = sur_face(x, y, z, j)
            la = w > np.maximum(np.maximum(abs(p), abs(q)), 1e-6) * 0.99999
            if j != i and la.any():
                w = np.maximum(w, 1e-6)
                v = cv2.remap(F[j], ((p / w + 1) / 2 * n - 0.5).astype("f4"), ((q / w + 1) / 2 * n - 0.5).astype("f4"), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                g[l, k][la] = aplomb(v[la], force)
    return g


def deroule(f: str, gauche: float, droite: float, haut: float, bas: float, fin: float) -> tuple:
    """la part utile d'une vue sur un cylindre : directions de gauche à droite (radians, vers l'ouest), tangente de la hauteur de haut en bas ; et ses points par radian :
    deux par point du film (fin), sans dépasser de beaucoup ce que les faces contiennent"""
    F, force = cube360.lit(f)
    n = F[0].shape[0]
    D = min(2.1 * fin, 0.9 * n)
    if D < 0.45 * n:  # planche, essai : faces réduites d'abord, sinon les détails fins papillotent
        F, n = [cv2.resize(a, (n // 2, n // 2), interpolation=cv2.INTER_AREA) for a in F], n // 2
    R = np.zeros((math.ceil((haut - bas) * D), math.ceil((gauche - droite) * D), 3), "u2")
    a, h, m = gauche - (np.arange(R.shape[1]) + 0.5) / D, (haut - (np.arange(R.shape[0]) + 0.5) / D).astype("f4")[:, None], 6
    for i in range(6):
        g = None
        for c in range(0, R.shape[1], 256):  # par morceaux : peu de mémoire à la fois
            x, y, z = np.broadcast_arrays(-np.sin(a[c : c + 256]).astype("f4")[None], np.cos(a[c : c + 256]).astype("f4")[None], h)
            p, q, w = sur_face(x, y, z, i)
            la = w >= np.maximum(np.maximum(abs(p), abs(q)), 1e-6)
            if la.any():
                g, w = bordee(F, force, i, m) if g is None else g, np.maximum(w, 1e-6)
                v = cv2.remap(g, ((p / w + 1) / 2 * n - 0.5 + m).astype("f4"), ((q / w + 1) / 2 * n - 0.5 + m).astype("f4"), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
                R[:, c : c + 256][la] = v[la]
    del F, g
    for k in (50, 150):  # de loin d'abord, puis de près, entre les plis d'un rideau et le long des arêtes
        lisse(R, round(D / k))
    return cv2.addWeighted(R, 1 + NETTETE, cv2.GaussianBlur(R, (0, 0), 0.75 * D / fin), -NETTETE, 0, R), D


def lisse(R: np.ndarray, r: int) -> None:
    """efface les paliers que la compression laisse dans les murs unis, hauts d'un ou deux niveaux sur 255 et larges comme la main : chaque point y rejoint la moyenne de ses voisins,
    à r points à la ronde. Là où l'image varie davantage, étoffe, pierre, arête, il ne bouge pas (filtre guidé par l'image elle-même)"""
    moyenne = lambda x: cv2.blur(x, (2 * r + 1, 2 * r + 1))
    avant = R[:0]
    for h in range(0, R.shape[0], 384):  # par bandes, qui débordent l'une sur l'autre : peu de mémoire à la fois
        x, k = np.concatenate([avant, R[h : h + 384 + 2 * r]]).astype("f4") / 65535, len(avant)
        avant = R[max(0, h + 384 - 2 * r) : h + 384].copy()
        m = moyenne(x)
        v = np.maximum(moyenne(x * x) - m * m, 0)
        v /= v + PALIER * PALIER  # part gardée de ce qui dépasse de la moyenne : 0 dans un mur uni, 1 dans une matière
        m *= 1 - v
        x = x * moyenne(v) + moyenne(m)
        R[h : h + 384] = (x[k : k + 384].clip(0, 1) * 65535 + 0.5).astype("u2")


# ---------- l'appareil ----------
def adoucit(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def glisse(t: float) -> float:
    """avance de 0 à 1 : la vitesse monte et descend en douceur, constante entre les deux"""
    t, r = min(max(t, 0.0), 1.0), DOUCEUR
    s = lambda q: r * (q**3 - q**4 / 2)
    return (s(t / r) if t < r else 1 - r - s((1 - t) / r) if t > 1 - r else t - r / 2) / (1 - r)


def regard(p: dict, t: float) -> tuple:
    """à la part t du plan : direction (radians), décalage du cadre vers le bas et demi-hauteur du champ (tangentes)"""
    u = glisse(t)
    f, g = (math.tan(math.radians(v / 2)) for v in p["champ"])
    a, b = (math.tan(math.radians(v)) for v in p["bas"])
    return math.radians(p["cap"][0] + (p["cap"][1] - p["cap"][0]) * u), a + (b - a) * u, f * (g / f) ** u


def prepare(p: dict) -> None:
    """rubans du plan, ce que l'appareil verra du début à la fin et rien d'autre, puis ses textes"""
    V = [regard(p, k / 24) for k in range(25)]
    demi = lambda f: math.atan(f * W / H) + 0.01
    g, d = max(a + demi(f) for a, _, f in V), min(a - demi(f) for a, _, f in V)
    h, b = (e * max((f - e * s) * (1 if f > e * s else math.cos(demi(f))) for _, s, f in V) + 0.01 * e for e in (1, -1))
    p["cadre"] = g, h
    p["rubans"] = [deroule(q, g, d, h, b, H / 2 / min(f for _, _, f in V)) for q in p["fichiers"]]
    prepare_textes(p)


TAMPONS = threading.local()


def tampon(nom: str, n: int = 0, genre: str = "f4") -> np.ndarray:
    """tableau de la taille du film, gardé d'une image à l'autre par chaque fil : en redemander un à chaque fois coûte plus cher que le calcul"""
    if not hasattr(TAMPONS, nom):
        setattr(TAMPONS, nom, np.empty((H, W, n) if n else (H, W), genre))
    return getattr(TAMPONS, nom)


def tire(p: dict, ruban: tuple, t: float, som: np.ndarray) -> np.ndarray:
    """image tirée d'un ruban à la part t du plan : moyenne de POINTS, pris un peu à côté l'un de l'autre et l'un après l'autre"""
    (R, D), (g, h) = ruban, p["cadre"]
    u, v, r = tampon("u"), tampon("v"), tampon("r", 3, "u2")
    som[:] = 0
    for dx, dy, dt in POINTS:
        a, s, f = regard(p, t + dt * OBTURATEUR / (IPS * p["dure"]))
        x = ((np.arange(W) + 0.5 + dx) * 2 - W) / H * f
        z = (1 - (np.arange(H) + 0.5 + dy) * 2 / H) * f - s
        u[:] = (g - a + np.arctan(x)) * D - 0.5
        np.multiply.outer((-D * z).astype("f4"), (1 / np.sqrt(1 + x * x)).astype("f4"), out=v)
        v += h * D - 0.5
        cv2.accumulate(cv2.remap(R, u, v, cv2.INTER_CUBIC, dst=r, borderMode=cv2.BORDER_REPLICATE), som)
    som *= 1 / 65535 / len(POINTS)
    return som


def projette(p: dict, t: float, som: np.ndarray) -> np.ndarray:
    """image du plan à la part t ; du jour au soir, les deux vues se fondent dans le même cadre, pendant que l'appareil avance"""
    nuit = adoucit((t - 0.2) / 0.4) if len(p["rubans"]) > 1 else 0
    tire(p, p["rubans"][int(nuit == 1)], t, som)
    if 0 < nuit < 1:
        cv2.addWeighted(som, 1 - nuit, tire(p, p["rubans"][1], t, tampon("nuit", 3)), nuit, 0, som)
    return som


# ---------- les textes ----------
def police(gras: bool, taille: float) -> object:
    """Instrument Sans, celle de la visite (licence OFL)"""
    return ImageFont.truetype(f"{RACINE}/assets/polices/InstrumentSans-{'Bold' if gras else 'Regular'}.ttf", round(taille * U))


def coupe(texte: str, fonte: object, large: float) -> list:
    """phrase coupée en aussi peu de lignes que la largeur le permet, de longueurs voisines et de préférence après une virgule ou un point"""
    mots = texte.replace(" :", "\u00a0:").split(" ")
    for n in range(len(mots)):
        L = [[" ".join(mots[a:b]) for a, b in zip((0, *c), (*c, len(mots)))] for c in itertools.combinations(range(1, len(mots)), n)]
        L = [q for q in L if max(map(fonte.getlength, q)) <= large]
        if L:
            return min(L, key=lambda q: max(map(fonte.getlength, q)) - 0.2 * large * sum(l[-1] in ",.:" for l in q[:-1]))


def dessine(blocs: list, large: float, ou: str) -> np.ndarray:
    """encre de blocs (texte, gras, taille, interligne) l'un sous l'autre, calés à gauche ; ou : bas, haut ou milieu de l'image"""
    x0, y0 = (0.075 if DEBOUT else 0.05) * W, (0.13 if DEBOUT and ou == "bas" else 0.085) * H  # sur un téléphone, la barre de lecture couvre le bas
    L = [(l, police(g, s), s * k * U) for t, g, s, k in blocs for l in coupe(t, police(g, s), large * W)]
    haut, m = sum(q[2] for q in L[1:]), Image.new("L", (W, H))
    y = dict(bas=H - y0 - haut, haut=y0 + 0.72 * blocs[0][2] * U, milieu=(H - haut) / 2)[ou]
    for i, (l, f, k) in enumerate(L):
        y += k * (i > 0)
        ImageDraw.Draw(m).text((x0, y), l, 255, f, anchor="ls")
    return np.asarray(m, "f4") / 255


def ombre(a: np.ndarray, p: dict, instants: tuple) -> dict:
    """texte prêt à poser : l'image s'assombrit doucement vers le bord où il est écrit, sans tache autour des lettres, juste assez pour qu'il se lise du début à la fin du plan ;
    lettres claires, ou foncées sur un fond clair partout"""
    y, x = np.where(a > 0)
    boite, e, doux = np.s_[y.min() : y.max(), x.min() : x.max()], 320 * U, lambda t: (lambda t: t * t * (3 - 2 * t))(np.clip(t, 0, 1))
    en_bas = y.mean() > H / 2
    zone = np.s_[max(0, int(y.min() - e)) if en_bas else 0 : H if en_bas else int(y.max() + e), 0 : min(W, int(x.max() + 900 * U))]
    L = [np.percentile(projette(p, t, tampon("autre", 3))[boite] @ CLARTE, (6, 90)) for t in instants]
    clair = max(float(q[1]) for q in L)
    if min(float(q[0]) for q in L) > 0.45 and clair > 0.72:  # neige, baignoire : clair partout, l'encre foncée s'y lit mieux, sans rien assombrir
        return dict(zone=boite, encre=a[boite][..., None], ombre=0.0, couleur=ENCRE)
    force = min(max(1 - 0.52 / max(clair, 0.01), 0.12), 0.55)  # contraste de 4 environ avec ce qu'il y a de plus clair derrière : ces lettres sont grandes et grasses
    lignes, colonnes = np.arange(H)[zone[0]], np.arange(W)[zone[1]]
    voile = doux(((lignes - y.min() + e) if en_bas else (y.max() + e - lignes)) / e)[:, None] * (1 - doux((colonnes - x.max() - 40 * U) / (860 * U)))[None]
    fin = np.minimum(cv2.GaussianBlur(a, (0, 0), 2.5 * U)[zone] * 1.3, 1)
    return dict(zone=zone, encre=a[zone][..., None], ombre=(1 - (1 - 0.35 * fin) * (1 - force * voile)).astype("f4")[..., None])


def prepare_textes(p: dict) -> None:
    """phrase du plan, et titre du film sur le premier"""
    p["phrase"] = ombre(dessine([(p["texte"], True, 54 if DEBOUT else 42, 1.3)], 0.85 if DEBOUT else 0.8, "bas"), p, np.linspace(p["parle"] / p["dure"], 0.9, 4))
    if p is FILM[0]:
        t = [(TITRE, True, 100, 1.06), (SOUS_TITRE, False, 48 if DEBOUT else 42, 1.95)]
        p["titre"] = ombre(dessine(t, 0.85 if DEBOUT else 0.4, "haut"), p, (0, 0.15, 0.3))


def pose(im: np.ndarray, q: dict, part: float) -> None:
    """texte posé sur l'image, à une part de sa force"""
    if part > 0:
        v = im[q["zone"]]
        v *= 1 - part * q["ombre"]
        v += (q.get("couleur", PAPIER) - v) * (q["encre"] * part)


def carton() -> np.ndarray:
    """carton de fin : trois lignes sur le vert sombre de la visite"""
    a = dessine([(FIN[0], True, 62, 1.2), (FIN[1], False, 42, 1.75), (FIN[2], False, 42, 1.75 if DEBOUT else 1.4)], 0.85, "milieu")[..., None]
    return ENCRE + (PAPIER - ENCRE) * a


# ---------- le montage ----------
def montage() -> tuple:
    """les plans dont la vue existe, avec leur première et leur dernière image ; et le nombre d'images du film"""
    lire = lambda f: json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    lieux, faites = {q["id"]: q["lieu"] for q in lire(RACINE + "/core/data/tours.json")["points"]}, {d: lire(f"{ARGS.tours}/{d}tours.json") for d in ("", "soir/", "hiver/", "soir-hiver/")}
    L = []
    for p in [p for k in ARGS.plans for p in PLANS if p["lieu"] == k] or PLANS:
        p = {**p, **(p["debout"] if DEBOUT else {})}
        dossiers = [{"jour": "", "soir": "soir/", "hiver": "hiver/", "nuit": "soir-hiver/"}[v] for v in p.get("vue", "jour").split("-")]
        p["fichiers"] = [f"{ARGS.tours}/{d}{p['lieu']}.webp" for d in dossiers]
        absente = not all(os.path.exists(f) for f in p["fichiers"])
        if absente or any(faites[d].get(p["lieu"], [None, None])[:2] != lieux[p["lieu"]] for d in dossiers):
            print("plan sauté,", "vue absente :" if absente else "vue prise d'un ancien lieu :", p["lieu"], p.get("vue", ""))
            continue
        for k in ("bas", "champ"):
            p[k] = p[k] if isinstance(p[k], tuple) else (p[k], p[k])
        L.append(p)
    if not L:
        raise SystemExit("aucune vue à filmer dans " + ARGS.tours)
    somme = sum(p["s"] for p in L)
    duree = ARGS.duree or (somme - FONDU * len(L) + CARTON if ARGS.plans else DUREE + SOIR * any(len(p["fichiers"]) > 1 for p in L))
    t = 0.0
    for p in L:
        p["dure"] = p["s"] * (duree - CARTON + FONDU * len(L)) / somme
        p["i0"], p["i1"] = round(t * IPS), round((t + p["dure"]) * IPS)
        p["parle"] = 0.45 * p["dure"] if len(p["fichiers"]) > 1 else FONDU + 0.4 if p is not L[0] else TITRE_S + 1.2  # la phrase vient quand la nuit tombe ; dès la fin du fondu ; après le titre
        t += p["dure"] - FONDU
        vite = abs(p["cap"][1] - p["cap"][0]) / p["dure"] / (1 - DOUCEUR)
        print(f"{p['i0'] / IPS:6.1f} s  {p['lieu'] + ' ' + p.get('vue', ''):26s}{p['dure']:5.1f} s   cap {p['cap'][0]:>3} à {p['cap'][1]:<3}  {vite:3.1f} degrés/s   {p['texte']}")
    return L, round((t + CARTON) * IPS)


FILM, TOTAL = montage()


def image(i: int, planche: bool = False) -> np.ndarray:
    """image numéro i du film, valeurs de 0 à 1 ; planche : sans fondus, textes à pleine force"""
    L = [p for p in FILM if p["i0"] <= i < p["i1"]]
    a = tampon("image", 3)
    if not L:
        a[:] = FIN_
        return a
    for j, p in enumerate(L[-1:] if planche else L):
        p["pret"].result()
        t, reste = (i - p["i0"]) / IPS, (p["i1"] - i) / IPS
        b = projette(p, (i - p["i0"]) / (p["i1"] - 1 - p["i0"]), tampon("autre", 3) if j else a)
        if "titre" in p:
            pose(b, p["titre"], 1 - adoucit((t - TITRE_S) / 0.7))
        pose(b, p["phrase"], float(t > p["parle"]) if planche else adoucit((t - p["parle"]) / 0.6) * adoucit((reste - FONDU - 0.1) / 0.6))
        if j:
            cv2.addWeighted(a, 1 - adoucit(t / FONDU), b, adoucit(t / FONDU), 0, a)
    if p is FILM[-1] and reste < FONDU and not planche:
        cv2.addWeighted(a, adoucit(reste / FONDU), FIN_, 1 - adoucit(reste / FONDU), 0, a)
    return a


# ---------- vers la vidéo ----------
def graine() -> np.ndarray:
    """réserve de grain, un peu plus grande que l'image : on y prend chaque fois un autre morceau"""
    g = cv2.GaussianBlur(np.random.default_rng(1).normal(0, 1, (H + 256, W + 256)).astype("f4"), (0, 0), max(0.55 * U, 0.35))
    return g / g.std()


def code(a: np.ndarray, i: int) -> bytes:
    """valeurs de 0 à 1 -> clarté et couleurs de la vidéo (BT.709, couleurs à demi-taille), avec le grain"""
    r = np.random.default_rng(i)
    (h, l), (s, t) = r.integers(0, 256, 2), r.choice((-1, 1), 2)
    y, g = cv2.transform(a, CLARTE[None], dst=tampon("v")), tampon("u")
    np.clip(y, 0, 1, y)
    np.subtract(1, y, g)
    g *= y
    g *= 2 * GRAIN
    g += 0.5 * GRAIN  # au plus fort dans les demi-teintes, moitié moindre dans les blancs et les noirs
    g *= GRAINE[h : h + H, l : l + W][::s, ::t]
    y += g
    y *= 219
    y += 16.5
    L = [np.clip(y, 16, 235, y).astype("u1").tobytes()]
    for k in ([-0.114572, -0.385428, 0.5], [0.5, -0.454153, -0.045847]):
        q = cv2.transform(a, np.array([k], "f4"), dst=g)
        q = (q[::2] + q[1::2]) * 0.5
        q = 0.5 * q[:, ::2] + 0.25 * (q[:, 1::2] + np.concatenate([q[:, :1], q[:, 1:-1:2]], 1))  # placées comme H.264 les attend, sur les colonnes paires
        L.append(np.clip(q * 224 + 128.5, 16, 240).astype("u1").tobytes())  # sans grain : la compression en ferait des taches roses et vertes
    return b"".join(L)


def film(f: str, debut: int, fin: int) -> None:
    """images de debut à fin, calculées par plusieurs fils et données dans l'ordre à ffmpeg ; le fichier ne prend son nom qu'une fois complet"""
    t0, neuf = time.time(), f[:-4] + ".neuf.mp4"
    debit = "12M" if W * H < 4e6 else "45M"
    ordre = f"""{shutil.which("ffmpeg")} -hide_banner -loglevel error -y -f rawvideo -pix_fmt yuv420p -s {W}x{H} -r {IPS} -i - -f lavfi -i anullsrc=channel_layout=stereo:sample_rate=48000
      -map 0:v -map 1:a -shortest -map_metadata -1 -c:v libx264 -preset slow -crf {ARGS.crf} -maxrate {debit} -bufsize {debit} -profile:v high -pix_fmt yuv420p -g {4 * IPS} -threads {ARGS.fils}
      -x264-params aq-mode=3:deblock=-1,-1:chroma-qp-offset=-2 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 64k -movflags +faststart"""
    sortie = subprocess.Popen([*ordre.split(), "-metadata", "title=" + TITRE, neuf], stdin=subprocess.PIPE)
    file, vus = [], debut
    try:
        with concurrent.futures.ThreadPoolExecutor(ARGS.fils) as ex:
            for i in range(debut, fin):
                for p in FILM:
                    if "pret" not in p and p["i0"] - 5 * IPS <= i < p["i1"] and p["i0"] < fin:  # cinq secondes d'avance : jamais plus de deux plans en mémoire
                        p["pret"] = ex.submit(prepare, p)
                file.append(ex.submit(lambda i: code(image(i), i), i))
                while len(file) > 3 * ARGS.fils or i == fin - 1 and file:
                    sortie.stdin.write(file.pop(0).result())
                    vus += 1
                    for p in FILM:
                        if p["i1"] == vus:
                            p.pop("rubans", None)
                    if (vus - debut) % (10 * IPS) == 0:
                        v = (vus - debut) / (time.time() - t0)
                        print(f"  {vus / IPS:4.0f} s sur {fin / IPS:.0f}, {v:.1f} images par seconde, encore {(fin - vus) / v / 60:.1f} min", flush=True)
        sortie.stdin.close()
        if sortie.wait():
            raise SystemExit("ffmpeg a échoué")
    except BaseException:
        sortie.kill()
        raise
    os.replace(neuf, f)
    print(f"FILM {f} : {(fin - debut) / IPS:.1f} s, {os.path.getsize(f) / 1e6:.1f} Mo, fait en {(time.time() - t0) / 60:.1f} min")


# ---------- pour regarder avant de lancer ----------
def garde(L: list) -> None:
    """ces plans prêts tout de suite, les autres oubliés"""
    for p in FILM:
        if p in L and "pret" not in p:
            p["pret"] = concurrent.futures.Future()
            p["pret"].set_result(prepare(p))
        elif p not in L and "pret" in p:
            p.pop("rubans"), p.pop("pret")


def huit_bits(a: np.ndarray) -> np.ndarray:
    return (a.clip(0, 1) * 255 + 0.5).astype("u1")


def planche(f: str) -> None:
    """trois images par plan, sous leur direction ; plusieurs feuilles si besoin"""
    w, h, par, rangs = (600, 338, 1, 5) if not DEBOUT else (288, 512, 2, 3)
    L, fonte = [], ImageFont.truetype(f"{RACINE}/assets/polices/InstrumentSans-Regular.ttf", 15)
    for p in FILM:
        garde([p])
        n, m = p["i1"] - p["i0"] - 1, round(FONDU * IPS)
        for k in (0 if "titre" in p else m + 15, n // 2, n - m):
            im = Image.fromarray(cv2.resize(huit_bits(image(p["i0"] + k, True)), (w, h), interpolation=cv2.INTER_AREA))
            a, s, _ = regard(p, k / n)
            ImageDraw.Draw(im).text((w - 8, 6), f"{p['lieu']} {p.get('vue', '')} {math.degrees(a):.0f}, bas {math.degrees(math.atan(s)):.0f}", (255, 90, 20), fonte, anchor="ra")
            L.append(np.asarray(im))
    L.append(cv2.resize(huit_bits(FIN_), (w, h), interpolation=cv2.INTER_AREA))
    L += [np.zeros_like(L[0])] * (-len(L) % (3 * par))
    L = [np.concatenate(L[i : i + 3 * par], 1) for i in range(0, len(L), 3 * par)]
    for i in range(0, len(L), rangs):
        g = f"{f[:-4]}-{i // rangs + 1}.jpg"
        Image.fromarray(np.concatenate(L[i : i + rangs])).save(g, quality=90)
        print(g)


if __name__ == "__main__":
    DOSSIER, NOM = RACINE + "/.cache/film/", {"film": ""}.get(ARGS.format, "-" + ARGS.format)
    os.makedirs(DOSSIER, exist_ok=True)
    FIN_ = carton()
    if ARGS.planche:
        planche(ARGS.sortie or DOSSIER + f"planche{NOM}.jpg")
    elif ARGS.instants:
        for t in map(float, ARGS.instants.split(",")):
            i = min(round(t * IPS), TOTAL - 1)
            garde([p for p in FILM if p["i0"] <= i < p["i1"]])
            Image.fromarray(huit_bits(image(i))).save(f := DOSSIER + f"instant{NOM}-{t:05.1f}.jpg", quality=94, subsampling=0)
            print(f)
    else:
        GRAINE = graine()
        a, b = (round(float(t) * IPS) for t in (ARGS.extrait or f"0,{TOTAL / IPS}").split(","))
        film(ARGS.sortie or DOSSIER + f"maison-de-montagne{NOM}{'-extrait' * bool(ARGS.extrait)}.mp4", a, min(b, TOTAL))
