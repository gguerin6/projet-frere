"""Paysage réel vu de la maison, dessiné pour le fond de l'application : un panorama d'été et un d'hiver. Sans Blender, sans connexion.

Données : assets/paysage/donnees.npz (relief, forêts, bâtiments et routes de l'IGN, voir paysage_donnees.py). Couleurs, essences au pied près et
fenêtres des maisons sont supposées. Méthode : pour chaque azimut, le profil du terrain, arbres et bâtiments compris, est parcouru de près en
loin ; chaque pixel montre le premier point aussi haut que lui.
Usage : python pipeline/paysage.py [--apercu]   (2 minutes ; --apercu : petite image rapide dans .cache)
"""
import json
import math
import os
import sys
import time

import cv2
import numpy as np
from scipy.ndimage import map_coordinates, spline_filter

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R + "/pipeline")
from sortie import PAYSAGE
from paysage_donnees import AZ, CX, CY, PAS, PRES, RAYONS

APERCU = "--apercu" in sys.argv
LARG, HAUT, SUR = (2048, 600, 1) if APERCU else (6144, 1792, 2)
# hauteur angulaire des lignes : la bande utile garde toute la finesse, zénith et sol sont comprimés (même loi que dans standalone/src/app.js)
LIGNES = ((0.0, 0.10, 0.92, 1.0), (90.0, 50.0, -35.0, -90.0))
OEIL = 5.5  # hauteur de l'œil au-dessus du sol du garage : 1er étage et terrasse
SOL = json.load(open(R + "/core/data/building.json", encoding="utf-8"))["georeference"]["origine_altitude"]
_a, _e = math.radians(22), math.radians(33)  # même soleil que la lumière précalculée (pipeline/scene.py)
SOLEIL = np.array([math.sin(_a) * math.cos(_e), -math.cos(_a) * math.cos(_e), math.sin(_e)], "f4")
ENVIRONS = 112.0  # demi-côté de l'emprise modélisée (core/model/environs.py) : ses bâtiments ne sont pas redessinés
cv2.setNumThreads(2)
f4 = np.float32
rng = np.random.default_rng(1798)

D = np.load(R + "/assets/paysage/donnees.npz")
presq, loin = D["pres"].astype("f8"), D["loin"].astype("f8")
da = 2 * np.pi / AZ
_ca, _sa = np.cos(da * np.arange(AZ)), np.sin(da * np.arange(AZ))


def _boucle(a: np.ndarray) -> np.ndarray:
    """grille polaire prolongée de 4 azimuts de chaque côté : l'interpolation fait le tour"""
    return np.concatenate([a[:, -4:], a, a[:, :4]], 1)


_dr, _dt = np.gradient(loin, RAYONS, axis=0), (np.roll(loin, -1, 1) - np.roll(loin, 1, 1)) / (2 * da * RAYONS[:, None])
G_LOIN = [_boucle(_dr * _ca - _dt * _sa), _boucle(_dr * _sa + _dt * _ca)]
Z_LOIN = spline_filter(_boucle(loin), order=3)
G_PRES = list(np.gradient(presq, PAS))[::-1]


def bruit_periodique(n: int, beta: float) -> np.ndarray:
    """champ aléatoire fractal périodique, valeurs réparties entre 0 et 1"""
    fx, fy = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n))
    f = np.hypot(fx, fy)
    f[0, 0] = 1
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * f ** -beta * (f > 1.5 / n)).real
    return np.clip((a - a.mean()) / a.std() * 0.22 + 0.5, 0, 1).astype(f4)


TUILE = bruit_periodique(1024, 1.25)
HASARD = rng.random((512, 512, 4)).astype(f4)


def br(x: np.ndarray, y: np.ndarray, taille: float) -> np.ndarray:
    """bruit dont les plus grandes taches mesurent environ « taille » mètres"""
    k = 200.0 / taille
    return cv2.remap(TUILE, np.mod(x * k, 1024).astype(f4), np.mod(y * k, 1024).astype(f4), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


def pente_douce(a: float, b: float, v: np.ndarray) -> np.ndarray:
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def relief(x: np.ndarray, y: np.ndarray, r: np.ndarray, a: np.ndarray, quoi: str) -> list[np.ndarray]:
    """altitude (« z ») ou pentes est et nord (« g ») du sol"""
    proche = r < PRES * 0.98
    u, v = (x - CX + PRES) / PAS, (y - CY + PRES) / PAS
    ir, ia = np.interp(r, RAYONS, np.arange(len(RAYONS))), np.mod(a, 2 * np.pi) / da + 4
    w = pente_douce(255, 312, r)
    out = []
    for P, L_ in [(presq, Z_LOIN)] if quoi == "z" else list(zip(G_PRES, G_LOIN)):
        o = map_coordinates(L_, [ir, ia], order=3 if quoi == "z" else 1, prefilter=False, mode="nearest", output=np.float64)
        if proche.any():
            q = map_coordinates(P, [v, u], order=1, mode="nearest", output=np.float64)
            o = q * (1 - w) + o * w
        out.append(o)
    return out


# ---------------------------------------------------------------- arbres
PRES_V, LOIN_V = D["pres_v"], D["loin_v"]
_noyau = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
PRES_D = cv2.dilate((PRES_V % 8 % 7 > 0).astype("u1"), _noyau)  # arbres et 4 m autour
#           sombres mélèzes pins  feuillus
RAYON = np.array([0, 2.6, 2.7, 2.9, 3.5, 3.0, 3.0, 0], f4)
TAILLE = np.array([0, 20.0, 18.0, 14.0, 10.5, 14, 14, 0], f4)
GALBE = np.array([1, 1.05, 1.25, 1.9, 2.3, 1.5, 1.5, 1], f4)
MAILLE = 5.6


def vegetation(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """code de végétation : essence + 8 si la forêt est claire ; 0 au-delà des données"""
    i, j = np.floor((y + 1800) / 2).astype(np.int32), np.floor((x + 1800) / 2).astype(np.int32)
    ok = (i >= 0) & (j >= 0) & (i < PRES_V.shape[0]) & (j < PRES_V.shape[0])
    c = np.where(ok, PRES_V[np.clip(i, 0, PRES_V.shape[0] - 1), np.clip(j, 0, PRES_V.shape[0] - 1)], 0)
    i, j = np.floor((y + 12000) / 15).astype(np.int32), np.floor((x + 12000) / 15).astype(np.int32)
    n = LOIN_V.shape[0]
    ko = (i >= 0) & (j >= 0) & (i < n) & (j < n) & ~ok
    return np.where(ko, LOIN_V[np.clip(i, 0, n - 1), np.clip(j, 0, n - 1)], c)


def arbres(x: np.ndarray, y: np.ndarray) -> tuple:
    """hauteur de feuillage au point (x, y), et l'arbre qui la donne : essence, taille, teinte, écart à l'axe"""
    ci, cj = np.floor(x / MAILLE).astype(np.int64), np.floor(y / MAILLE).astype(np.int64)
    h = np.zeros(x.shape, f4)
    e, H_, t, ax, ay = np.zeros(x.shape, "u1"), np.ones(x.shape, f4), np.zeros(x.shape, f4), np.zeros(x.shape, f4), np.zeros(x.shape, f4)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            q = HASARD[(ci + di) & 511, (cj + dj) & 511]
            px, py = (ci + di + 0.15 + 0.7 * q[..., 0]) * MAILLE, (cj + dj + 0.15 + 0.7 * q[..., 1]) * MAILLE
            c = vegetation(px, py)
            k = c & 7
            T_ = TAILLE[k] * (0.55 + 0.7 * q[..., 2])
            d = np.hypot(x - px, y - py) / np.maximum(RAYON[k] * (0.75 + 0.45 * q[..., 2]), 0.1)
            hh = np.where((q[..., 3] < np.where(c > 7, 0.34, 0.93)) & (d < 1) & (T_ > 0), T_ * (1 - np.minimum(d, 1) ** GALBE[k]), 0)
            m = hh > h
            h = np.where(m, hh, h).astype(f4)
            e, H_, t = np.where(m, k, e), np.where(m, T_, H_).astype(f4), np.where(m, q[..., 3], t).astype(f4)
            ax, ay = np.where(m, x - px, ax).astype(f4), np.where(m, y - py, ay).astype(f4)
    return h, e.astype("u1"), H_, t, ax, ay


# ---------------------------------------------------------------- bâtiments et voies
def batiments() -> tuple:
    B, P = [], []
    for b in json.loads(str(D["bati"])):
        c = np.array(b["c"], f4)
        (cx, cy), (w, h), ang = cv2.minAreaRect(c)
        if max(abs(cx - CX), abs(cy - CY)) <= ENVIRONS or cv2.contourArea(c) < 12:
            continue
        if w < h:
            w, h, ang = h, w, ang + 90
        z = map_coordinates(presq, [[(cy - CY + PRES) / PAS], [(cx - CX + PRES) / PAS]], order=1, mode="nearest")[0] if max(abs(cx), abs(cy)) < 300 else relief(np.array([cx]), np.array([cy]), np.array([math.hypot(cx - CX, cy - CY)]), np.array([math.atan2(cy - CY, cx - CX)]), "z")[0][0]
        sol = b["sol"] or z
        bas = b["bas"] or sol + (b["h"] or 5.0)
        if bas - z < 2.2:
            bas = z + max(2.4, b["h"] or 3.0)
        haut = max(b["haut"] or 0, bas + min(3.2, 0.42 * h / 2) if h > 4 else bas + 0.3)
        P.append((cx, cy, math.cos(math.radians(ang)), math.sin(math.radians(ang)), w / 2, h / 2 + 0.3, bas, min(haut, bas + 4.5), sol))
        B.append(c)
    return B, np.array(P, f4)


BATI, PB = batiments()
CARTES = []  # (demi-côté, maille, bâtiments, voies)
for demi, pas in ((360.0, 0.25), (1520.0, 0.8)):
    n = round(2 * demi / pas)
    ib, iv = np.zeros((n, n), np.int16), np.zeros((n, n), "u1")
    for v in sorted(json.loads(str(D["voies"])), key=lambda q: q["l"]):
        terre = v["n"] in ("Sentier", "Chemin", "Route empierrée", "Escalier")
        largeur = v["l"] or {"Sentier": 0.9, "Escalier": 1.2, "Chemin": 2.4, "Route empierrée": 3.0}.get(v["n"], 4.0)
        cv2.polylines(iv, [np.round((np.array(v["p"], f4) + demi) / pas * 16).astype(np.int32)], False, 2 if terre else 1, max(1, round(largeur / pas)), shift=4)
    for i, c in enumerate(BATI):
        q = np.round((c + demi) / pas * 16).astype(np.int32)
        cv2.fillPoly(ib, [q], i + 1, shift=4)
    CARTES.append((demi, pas, ib, iv))


def carte(x: np.ndarray, y: np.ndarray, r: np.ndarray, k: int) -> np.ndarray:
    """identifiant de bâtiment (k=2) ou nature de voie (k=3) au point (x, y)"""
    out = np.zeros(x.shape, np.int16)
    for (demi, pas, *C), m in zip(CARTES, (r < 340, (r >= 340) & (r < 1480))):
        if m.any():
            out[m] = C[k - 2][np.floor((y[m] + demi) / pas).astype(np.int32), np.floor((x[m] + demi) / pas).astype(np.int32)]
    return out


def toit(x: np.ndarray, y: np.ndarray, i: np.ndarray) -> np.ndarray:
    p = PB[i - 1]
    v = np.abs(-(x - p[..., 0]) * p[..., 3] + (y - p[..., 1]) * p[..., 2])
    return p[..., 6] + (p[..., 7] - p[..., 6]) * (1 - np.minimum(1, v / p[..., 5]))


# ---------------------------------------------------------------- ciel
def ciel(d: np.ndarray, hiver: bool) -> np.ndarray:
    """couleur linéaire du ciel dans les directions d (…, 3)"""
    z = np.clip(d[..., 2], 0, 1)
    g = np.arccos(np.clip(d @ SOLEIL, -1, 1))[..., None]
    t = (1 - np.exp(-z * 3.4))[..., None] / (1 - math.exp(-3.4))
    bas, haut = (np.array([0.50, 0.61, 0.76]), np.array([0.075, 0.150, 0.330])) if hiver else (np.array([0.46, 0.60, 0.78]), np.array([0.060, 0.140, 0.340]))
    c = bas + (haut - bas) * t
    c = c + np.array([1.0, 0.94, 0.82]) * (1.6 * np.exp(-g / 0.035) + 0.26 * np.exp(-g / 0.20) + 0.12 * np.exp(-g / 0.75))
    p = d[..., :2] / (z[..., None] + 0.16)
    u, v = p[..., 0] * 0.91 + p[..., 1] * 0.41, (-p[..., 0] * 0.41 + p[..., 1] * 0.91) * 2.6
    q = br(u, v, 5.0) * 0.75 + br(u * 1.7 + 3, v * 1.2, 1.3) * 0.25
    voile = (pente_douce(0.50, 0.86, q) * pente_douce(0.02, 0.22, z) * 0.42)[..., None]
    return c * (1 - voile) + (np.array([0.80, 0.84, 0.90]) + 0.5 * np.exp(-g / 0.5)) * voile


# ---------------------------------------------------------------- couleurs du sol, des arbres et des maisons
C = lambda *v: np.array(v, f4)
FEUILLAGE = {False: np.stack([C(0, 0, 0), C(0.030, 0.050, 0.020), C(0.082, 0.120, 0.030), C(0.045, 0.066, 0.026), C(0.078, 0.112, 0.030), C(0.05, 0.07, 0.025), C(0.05, 0.07, 0.025), C(0.10, 0.12, 0.05)]),
             True: np.stack([C(0, 0, 0), C(0.030, 0.042, 0.026), C(0.130, 0.098, 0.066), C(0.042, 0.056, 0.030), C(0.125, 0.105, 0.085), C(0.05, 0.05, 0.04), C(0.05, 0.05, 0.04), C(0.13, 0.11, 0.08)])}
MURS = np.stack([C(0.56, 0.50, 0.40), C(0.60, 0.56, 0.49), C(0.50, 0.40, 0.29), C(0.21, 0.125, 0.07), C(0.47, 0.44, 0.40), C(0.62, 0.52, 0.38)])
TOITS = np.stack([C(0.27, 0.27, 0.275), C(0.175, 0.175, 0.19), C(0.38, 0.385, 0.385), C(0.49, 0.485, 0.46)])  # tôles grises : sur la photographie aérienne, 68 toits sur 73 autour de la maison


def melange(a: np.ndarray, b: np.ndarray, k: np.ndarray) -> np.ndarray:
    return a + (b - a) * k[..., None]


def eclaire(alb: np.ndarray, n: np.ndarray, ombre: np.ndarray, voute: np.ndarray, hiver: bool) -> np.ndarray:
    """lumière reçue : soleil et ciel ; en hiver, la neige éclaire aussi par le bas"""
    s = np.maximum(0, n @ SOLEIL) * ombre
    a = voute * (0.55 + 0.45 * n[..., 2])
    return alb * (s[..., None] * C(2.55, 2.32, 1.95) + a[..., None] * (C(0.62, 0.74, 0.95) if not hiver else C(0.85, 0.98, 1.22)))


def sol_nu(q: dict, hiver: bool) -> tuple[np.ndarray, np.ndarray]:
    """couleur propre (sans lumière) et normale du sol en chaque point : prés, pelouse d'altitude, roche, routes, neige"""
    x, y, z, r = q["x"], q["y"], q["z"], q["r"]
    pente = np.hypot(q["gx"], q["gy"])
    grand, moyen, petit = br(x, y, 1500), br(x + 91, y, 260), br(x, y + 57, 34)
    n = np.stack([-q["gx"], -q["gy"], np.ones_like(x)], -1)
    n += np.stack([br(x, y, 120) - 0.5, br(x + 37, y + 11, 120) - 0.5, np.zeros_like(x)], -1) * (0.25 + 1.5 * pente_douce(0.5, 1.1, pente))[..., None]
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    # prairies, puis pelouse d'altitude, éboulis et rochers
    sol = melange(np.broadcast_to(C(0.130, 0.165, 0.045), (*x.shape, 3)), C(0.215, 0.195, 0.085), np.clip(grand * 0.8 + moyen * 0.7 - 0.35, 0, 1))
    sol = melange(sol, C(0.225, 0.195, 0.105), pente_douce(1850, 2350, z + (moyen - 0.5) * 300))
    pierre = melange(np.broadcast_to(C(0.340, 0.315, 0.275), (*x.shape, 3)), C(0.245, 0.225, 0.20), moyen)
    rouge = pente_douce(-700, -1700, y + (grand - 0.5) * 900) * (1 - pente_douce(1850, 2050, z))  # pélites rouges des gorges du Cians, au sud
    pierre = melange(pierre, C(0.250, 0.105, 0.080), rouge)
    roche = pente_douce(0.72, 1.10, pente + (moyen - 0.5) * 0.7 + (petit - 0.5) * 0.35 + rouge * 0.22)
    roche = np.maximum(roche, pente_douce(2250, 2650, z + (moyen - 0.5) * 500) * 0.8)
    fin = 1 - pente_douce(60, 260, r)
    grain = 1 + (petit - 0.5) * 0.45 + ((br(x, y, 5.0) - 0.5) * 0.8 + (br(x + 5, y, 0.9) - 0.5) * 0.9) * fin
    if hiver:
        neige_ = melange(np.broadcast_to(C(0.83, 0.85, 0.89), (*x.shape, 3)), pierre, roche * pente_douce(0.95, 1.5, pente + (petit - 0.5) * 0.6) * 0.85)
        sol = neige_ * (1 + (petit - 0.5) * 0.06 + (br(x, y, 6.0) - 0.5) * 0.10 * fin)[..., None]
        n = n + np.stack([br(x, y, 9.0) - 0.5, br(x + 7, y, 9.0) - 0.5, np.zeros_like(x)], -1) * (0.30 * fin)[..., None]
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
    else:
        sol = melange(sol * grain[..., None], pierre * (0.82 + 0.36 * petit)[..., None], roche)
    vo = q["voie"]
    route = np.where((vo == 1)[..., None], C(0.62, 0.64, 0.68) * (0.75 + 0.3 * petit)[..., None] if hiver else C(0.150, 0.150, 0.155) * (0.92 + 0.16 * petit)[..., None], C(0.80, 0.82, 0.86) if hiver else C(0.265, 0.215, 0.150))
    sol = np.where((vo > 0)[..., None], route, sol)
    lande = (q["veg"] & 7) == 7
    sol = np.where(lande[..., None], melange(sol, FEUILLAGE[hiver][7] * 0.7, pente_douce(0.42, 0.6, br(x, y, 9.0)) * 0.8), sol)
    return sol, n


def colore(q: dict, hiver: bool) -> np.ndarray:
    """couleur linéaire de chaque point visible ; q : tableaux à une dimension"""
    x, y, z, r = q["x"], q["y"], q["z"], q["r"]
    sol, n = sol_nu(q, hiver)
    # ombre des arbres voisins sur le sol
    hs = SOLEIL[:2] / np.linalg.norm(SOLEIL[:2])
    omb = np.ones_like(x)
    pres = r < 2500
    for d, k in ((6.0, 0.55), (14.0, 0.45), (22.0, 0.70)):
        c = vegetation(x[pres] + hs[0] * d, y[pres] + hs[1] * d)
        omb[pres] = np.where((c & 7 > 0) & (c & 7 < 7) & (c < 8), np.minimum(omb[pres], k), omb[pres])
    coul = eclaire(sol, n, omb, np.ones_like(x), hiver)
    # arbres : cônes ou houppiers, plus sombres vers le pied
    a = q["arbre"] > 0
    if a.any():
        e, t = q["arbre"][a], q["teinte"][a]
        rel = np.clip((z[a] - q["sol"][a]) / q["taille"][a], 0, 1)
        proche = 1 - pente_douce(1900, 2900, r[a])
        w = np.stack([q["ax"][a], q["ay"][a]], -1) / RAYON[e][..., None]
        nn = np.concatenate([w * 0.95 * proche[..., None] + n[a][..., :2] * 0.6, np.full((*rel.shape, 1), 0.55, f4)], -1)
        nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        alb = FEUILLAGE[hiver][e] * (0.72 + 0.56 * t)[..., None] * (0.86 + 0.28 * br(x[a], y[a], 1.6))[..., None]
        if hiver:
            alb = melange(alb, C(0.80, 0.82, 0.86), np.clip((rel - 0.25) * 0.34 * (0.4 + 1.2 * br(x[a] + 3, y[a], 2.2)), 0, 0.5) * np.where(e == 2, 0.5, 1.0))
        coul[a] = eclaire(alb, nn, 0.35 + 0.65 * rel, 0.28 + 0.72 * rel**0.8, hiver)
    # maisons : murs percés de fenêtres, toits
    b = q["bat"] > 0
    if b.any():
        i = q["bat"][b] - 1
        p = PB[i]
        u, v = (x[b] - p[..., 0]) * p[..., 2] + (y[b] - p[..., 1]) * p[..., 3], -(x[b] - p[..., 0]) * p[..., 3] + (y[b] - p[..., 1]) * p[..., 2]
        zt = p[..., 6] + (p[..., 7] - p[..., 6]) * (1 - np.minimum(1, np.abs(v) / p[..., 5]))
        mur = z[b] < zt - 0.25
        pignon = np.abs(np.abs(u) - p[..., 4]) < np.abs(np.abs(v) - p[..., 5] + 0.3)
        nm = np.where(pignon[..., None], np.stack([np.sign(u) * p[..., 2], np.sign(u) * p[..., 3], 0 * u], -1), np.stack([-np.sign(v) * p[..., 3], np.sign(v) * p[..., 2], 0 * u], -1))
        long_ = np.where(pignon, v, u)
        fu, fz = np.mod(long_ / 2.9 + 0.5, 1), np.mod((z[b] - p[..., 8]) / 2.75, 1)
        fen = (np.abs(fu - 0.5) < 0.17) & (fz > 0.34) & (fz < 0.80) & (z[b] < p[..., 6] - 0.3)
        alb = np.where((i % 5 < 2)[..., None] & (z[b] > p[..., 8] + 2.8)[..., None], MURS[3], MURS[i % 6])  # étage bardé de bois une fois sur deux
        alb = np.where(fen[..., None], C(0.035, 0.045, 0.055), alb)
        inc = (p[..., 7] - p[..., 6]) / p[..., 5]
        nt = np.stack([-np.sign(v) * p[..., 3] * inc, np.sign(v) * p[..., 2] * inc, np.ones_like(u)], -1)
        nt /= np.linalg.norm(nt, axis=-1, keepdims=True)
        ab = np.where(mur[..., None], alb, C(0.83, 0.85, 0.89) if hiver else TOITS[i % 4])
        coul[b] = eclaire(ab, np.where(mur[..., None], nm, nt).astype(f4), np.ones_like(u), np.where(mur, 0.75, 1.0), hiver)
    return coul


# ---------------------------------------------------------------- dessin
def main() -> None:
    t0 = time.time()
    nl, nh = LARG * SUR, HAUT * SUR
    el = np.radians(np.interp((np.arange(nh) + 0.5) / nh, *LIGNES))
    tau = np.tan(np.clip(el, -1.56, 1.56))
    rr = np.geomspace(8.0, RAYONS[-1], 1500 if APERCU else 2900)
    rr[0] = 0.5
    chute = rr**2 * 0.87 / (2 * 6371000)
    img = {h: np.zeros((HAUT, LARG, 3), f4) for h in (False, True)}
    pas = 128 * SUR
    crete = []
    for c0 in range(0, nl, pas):
        th = ((np.arange(c0, c0 + pas) + 0.5) / nl - 0.5) * 2 * np.pi
        dx, dy = np.cos(th), -np.sin(th)
        a = np.broadcast_to(-th, (len(rr), pas))
        r = np.broadcast_to(rr[:, None], a.shape)
        x, y = CX + r * dx, CY + r * dy
        sol = relief(x, y, r, a, "z")[0]
        gx, gy = relief(x, y, r, a, "g")
        rugueux = pente_douce(0.45, 1.0, np.hypot(gx, gy)) * pente_douce(300, 1500, r)
        sol = sol + ((br(x, y, 420) - 0.5) * 30 + (br(x, y, 110) - 0.5) * 12) * rugueux
        # arbres un par un jusqu'à 2,8 km, puis masse de forêt
        veg = vegetation(x, y)
        h, ess, tai, tei, ax, ay = (np.zeros(x.shape, f4) for _ in range(6))
        ess = ess.astype("u1")
        tai += 1
        i, j = np.floor((y + 1800) / 2).astype(int), np.floor((x + 1800) / 2).astype(int)
        dedans = (i >= 0) & (j >= 0) & (i < PRES_D.shape[0]) & (j < PRES_D.shape[0])
        m = np.where(dedans, PRES_D[np.clip(i, 0, PRES_D.shape[0] - 1), np.clip(j, 0, PRES_D.shape[0] - 1)] > 0, (veg & 7 > 0) & (veg & 7 < 7)) & (r < 2800) & (r > 24)
        if m.any():
            for cible, v in zip((h, ess, tai, tei, ax, ay), arbres(x[m], y[m])):
                cible[m] = v
        k = veg & 7
        proche_ = r < 11900
        k = np.where(proche_, k, np.where((sol < 1950 + 300 * (br(x, y, 900) - 0.5)) & (br(x + 700, y, 1300) + 0.25 * np.sign(gy) > 0.5), 1, 0))
        m = (r >= 2800) & (k > 0) & (k < 7)
        if m.any():
            q = HASARD[np.floor(x[m] / 9).astype(np.int64) & 511, np.floor(y[m] / 9).astype(np.int64) & 511]
            T_ = TAILLE[k[m]]
            plein = q[..., 3] < np.where(veg[m] > 7, 0.45, 1.0)
            h[m], tai[m], tei[m], ess[m] = np.where(plein, T_ * (0.45 + 0.55 * q[..., 0]), 0), T_, q[..., 1], np.where(plein, k[m], 0)
        surf = sol + h
        bat = carte(x, y, r, 2)
        mb = bat > 0
        if mb.any():
            surf[mb] = np.maximum(toit(x[mb], y[mb], bat[mb]), sol[mb] + 2.0)
            ess[mb] = 0
        ang = (surf - chute[:, None] - SOL - OEIL) / r
        M = np.maximum.accumulate(ang, 0)
        crete.append(np.degrees(np.arctan(M[-1])))
        dec = np.arange(pas) * 200.0
        J_ = np.searchsorted((M + dec).T.ravel(), (tau[:, None] + dec).T.ravel()) - np.repeat(np.arange(pas) * len(rr), nh)
        J_ = J_.reshape(pas, nh).T
        visible = J_ < len(rr)
        li, co = np.nonzero(visible)
        j = J_[li, co]
        j0 = np.maximum(j - 1, 0)
        # point exact : intersection du rayon et du segment entre deux échantillons ; sur un mur ou un arbre, distance de l'obstacle
        z0, z1, r0, r1, tt = surf[j0, co] - SOL - OEIL, surf[j, co] - SOL - OEIL, rr[j0], rr[j], tau[li]
        s = (z1 - z0) / np.maximum(r1 - r0, 1e-6)
        rv = np.where(np.abs(tt - s) > 1e-9, (z0 - s * r0) / np.where(np.abs(tt - s) > 1e-9, tt - s, 1), r1)
        obst = (ess[j, co] > 0) | (bat[j, co] > 0)
        rv = np.where(obst | (j == 0), r1, np.clip(rv, r0, r1))
        q = dict(x=CX + rv * dx[co], y=CY + rv * dy[co], r=rv, z=rv * tt + SOL + OEIL + chute[j], sol=sol[j, co], gx=gx[j, co], gy=gy[j, co], veg=veg[j, co], arbre=ess[j, co], taille=tai[j, co], teinte=tei[j, co], ax=ax[j, co], ay=ay[j, co], bat=bat[j, co])
        q = {k_: (v.astype(f4) if v.dtype.kind == "f" else v)[:, None] for k_, v in q.items()}  # colonnes : cv2 refuse plus de 32 767 colonnes
        q["voie"] = carte(q["x"], q["y"], q["r"], 3)
        n_ = len(li)
        blocs = [slice(u, u + 30000) for u in range(0, n_, 30000)]
        d3 = np.stack([np.cos(el)[:, None] * dx, np.cos(el)[:, None] * dy, np.broadcast_to(np.sin(el)[:, None], (nh, pas))], -1).astype(f4)
        hz = np.stack([dx * 0.9995, dy * 0.9995, np.full(pas, 0.03)], -1).astype(f4)[None]
        for hiver, I in img.items():
            out = ciel(d3, hiver).astype(f4)
            brume = ciel(hz, hiver)[0].astype(f4)
            coul = np.concatenate([colore({k_: v[b] for k_, v in q.items()}, hiver)[:, 0] for b in blocs]) if n_ else np.zeros((0, 3))
            coul = coul * (0.60 if hiver else 0.80)
            voile = 1 - np.exp(-rv / (30000 if hiver else 34000))
            coul = coul + (brume[co] * 0.86 - coul) * voile[:, None]
            coul = np.where(coul > 0.55, 0.55 + 0.45 * (1 - np.exp(-(coul - 0.55) / 0.45)), coul)
            out[li, co] = coul
            out = out.reshape(HAUT, SUR, pas // SUR, SUR, 3).mean((1, 3))
            I[:, c0 // SUR : (c0 + pas) // SUR] = out
        if c0 // pas % 8 == 0:
            print(f"{(c0 + pas) / nl:4.0%}  {time.time() - t0:4.0f} s", flush=True)
    crete = np.concatenate(crete)
    for nom, u in (("sud", 0.75), ("est", 0.5), ("nord", 0.25), ("ouest", 0.0)):
        print(nom, "crête à", round(float(crete[int(u * nl) % nl]), 1), "°")
    dossier = R + ("/.cache/" if APERCU else "/assets/paysage/")
    for hiver, I in img.items():
        I = np.clip(I * PAYSAGE["hiver" if hiver else "ete"], 0, 1)
        s = np.where(I <= 0.0031308, I * 12.92, 1.055 * np.maximum(I, 1e-9) ** (1 / 2.4) - 0.055)
        s = np.clip(s * 255 + rng.random(s.shape[:2])[..., None] - 0.5, 0, 255).round().astype("u1")  # tramage : pas de bandes dans le ciel
        f = dossier + ("paysage_" if APERCU else "") + ("hiver" if hiver else "ete") + ".jpg"
        cv2.imencode(".jpg", s[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 86, cv2.IMWRITE_JPEG_PROGRESSIVE, 1])[1].tofile(f)
        print(f, os.path.getsize(f) >> 10, "Ko")
    print(round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
