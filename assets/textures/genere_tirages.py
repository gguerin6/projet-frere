"""Deux tirages encadrés, dessinés ici depuis le relief déjà présent dans assets/paysage/donnees.npz (IGN, RGE ALTI, Licence Ouverte 2.0) :
- art4 : courbes de niveau claires sur vert sombre (salon du 2e) ;
- art5 : relief ombré gris chaud (chambre 2 des combles).
Aucun nom de lieu, aucune échelle : ce sont des images, pas des cartes. Même format et même passe-partout que art1 à art3.
Usage : python assets/textures/genere_tirages.py [courbes] [relief]
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/assets/"
sys.path.insert(0, R + "textures")
TAILLE, MARGE = (1536, 1024), 0.105
W, H = TAILLE[0] - 2 * round(MARGE * TAILLE[1]), TAILLE[1] - 2 * round(MARGE * TAILLE[1])  # image sans le passe-partout
B = 80  # pixels calculés en plus sur chaque bord, puis coupés : les lissages n'y laissent pas de liseré


def terrain(cx: float, cy: float, large: float, doux: float) -> tuple:
    """altitudes d'un cadre centré à (cx, cy) mètres de la maison (est, nord), large de `large` mètres, nord en haut, avec B pixels de plus sur chaque bord ;
    doux : lissage, m. Rend aussi le pas, m par pixel"""
    d = np.load(R + "paysage/donnees.npz")
    r_, z = d["rayons"], d["loin"].astype("f8")
    n = z.shape[1]
    z = spline_filter(np.c_[z[:, -4:], z, z[:, :5]], order=3)  # grille polaire refermée sur elle-même
    pas = large / W
    x, y = np.meshgrid(cx + (np.arange(-B, W + B) - W / 2 + 0.5) * pas, cy + (H / 2 - 0.5 - np.arange(-B, H + B)) * pas)
    r, a = np.hypot(x, y), np.arctan2(y, x) % (2 * np.pi)
    h = map_coordinates(z, [np.interp(r, r_, np.arange(len(r_))), a / (2 * np.pi) * n + 4], order=3, prefilter=False, mode="nearest")
    return gaussian_filter(h, doux / pas), pas


def lin(h: str) -> np.ndarray:
    return np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)], "f8") / 255


def ombre(h: np.ndarray, pas: float, azimut: float, haut: float, force: float) -> np.ndarray:
    """clarté d'un versant éclairé depuis l'azimut (degrés, nord = 0, est = 90) à la hauteur haut ; force : exagération du relief"""
    gy, gx = np.gradient(h * force, pas)
    n = np.stack([-gx, gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    a, b = np.radians(azimut), np.radians(haut)
    return n @ np.array([np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)])


def fini(c: np.ndarray, nom: str, graine: int) -> None:
    """grain du papier, passe-partout, enregistrement"""
    from genere_objets import encadre

    c = c[B:-B, B:-B]
    c = c + np.random.default_rng(graine).normal(0, 0.006, (*c.shape[:2], 1))
    encadre(Image.fromarray((c.clip(0, 1) * 255 + 0.5).astype("uint8")), TAILLE, MARGE).save(R + f"art/{nom}.png")
    print(nom, TAILLE)


def courbes() -> None:
    h, pas = terrain(200, 8600, 9900, 45)
    gy, gx = np.gradient(h)
    g = np.maximum(np.hypot(gx, gy), 0.35)  # mètres d'altitude par pixel ; sur un replat, la courbe ne s'élargit pas
    t = ((h - h.min()) / np.ptp(h)) ** 0.9
    c = lin("#33403a") + (lin("#5d6d61") - lin("#33403a")) * t[..., None]  # vallées sombres, crêtes à peine plus claires
    c = c * (1 + 0.16 * (ombre(h, pas, 315, 42, 1.0) - 0.67))[..., None]
    for ecart, demi, force in ((25, 0.42, 0.50), (125, 0.95, 0.92)):  # une courbe tous les 25 m, une sur cinq plus forte
        d = np.abs(h / ecart - np.round(h / ecart)) * ecart / g  # distance à la courbe, en pixels
        k = np.clip(demi + 0.5 - d, 0, 1) * force
        if ecart == 25:
            k = k * np.clip(1.25 - 0.55 * np.clip(g / 25 * 3.2 - 0.55, 0, 1), 0, 1)  # dans les falaises, les courbes fines s'effacent au lieu de se toucher
        c = c + (lin("#e9e1cf") - c) * k[..., None]
    fini(c, "art4", 4)


def relief() -> None:
    h, pas = terrain(300, 8900, 11800, 42)
    s = 0.62 * ombre(h, pas, 315, 38, 1.25) + 0.23 * ombre(h, pas, 270, 45, 1.25) + 0.15 * ombre(h, pas, 5, 50, 1.25)
    creux = np.clip((h - gaussian_filter(h, 420 / pas)) / 190, -1.2, 1.2)  # les fonds s'assombrissent, les crêtes prennent la lumière
    v = s + 0.10 * creux + 0.05 * (h - h.mean()) / h.std()
    a, b = np.percentile(v, 1), np.percentile(v, 99.5)
    v = ((v - a) / (b - a)).clip(0, 1) ** 0.92
    P = np.array([lin(q) for q in ("#574f48", "#857b71", "#b5aa9d", "#d9d1c5", "#f4efe6")])
    c = np.stack([np.interp(v, (0, 0.27, 0.55, 0.80, 1), P[:, i]) for i in range(3)], -1)
    fini(c, "art5", 5)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("courbes", "relief"):
        globals()[f]()
