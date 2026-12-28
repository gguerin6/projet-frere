"""Pierres des pièces d'eau et des cuisines, dessinées ici, sans source extérieure :
- veinee  : plaque de quartzite crème aux veines sable et or, d'un seul tenant (crédences, 3 m de motif) ;
- claire  : pierre calcaire en grandes dalles de 120 × 60, joints fins ton sur ton (murs et sols des pièces d'eau, 2,4 m de motif).
Usage : python assets/textures/genere_pierres.py [veinee] [claire] [1536]   (toutes par défaut ; un nombre : essai plus petit)
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/assets/textures/"


def champ(rng: np.random.Generator, n: int, a: float, b: float, pente: float = 2.0, etire: tuple = (1.0, 1.0)) -> np.ndarray:
    """bruit sans raccord, d'écart type 1 : détails entre a et b (en motifs par côté) ; etire : allongement selon x et y.
    Même dessin à toutes les tailles, sauf le grain le plus fin"""
    rng, k = rng.spawn(1)[0], int(3 * b / min(etire)) + 2
    k = k if k < 1100 else n // 2
    fy, fx = np.meshgrid(np.arange(-k, k), np.arange(k), indexing="ij")
    f = np.hypot(fx * etire[0], fy * etire[1])
    s = np.where(f > 0, np.maximum(f, 1e-9) ** (-pente / 2 - 0.5), 0) * (1 - np.exp(-((f / a) ** 4))) * np.exp(-((f / b) ** 2))
    s = s * np.exp(2j * np.pi * rng.random(f.shape)) * rng.rayleigh(1, f.shape)
    m = min(k, n // 2)
    t = np.zeros((n, n // 2 + 1), "c8")
    t[np.arange(-m, m), :m] = s[k - m : k + m, :m]
    z = np.fft.irfft2(t, (n, n))
    return ((z - z.mean()) / z.std()).astype("f4")


def deforme(a: np.ndarray, dx: np.ndarray, dy: np.ndarray) -> np.ndarray:
    n = len(a)
    y, x = np.mgrid[0:n, 0:n].astype("f4")
    return map_coordinates(a, [(y + dy * n) % n, (x + dx * n) % n], order=1, mode="grid-wrap")


def lin(h: str) -> np.ndarray:
    c = np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)]) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def mele(c: np.ndarray, teinte: str, part: np.ndarray) -> np.ndarray:
    p = np.clip(part, 0, 1)[..., None]
    return c * (1 - p) + lin(teinte) * p


def ecrit(nom: str, c: np.ndarray, relief: np.ndarray, force: float, taille: float) -> None:
    """couleur et normales (OpenGL) ; relief en mm, taille du motif en m"""
    d = R + nom
    os.makedirs(d, exist_ok=True)
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    Image.fromarray((np.clip(s, 0, 1) * 255 + 0.5).astype("u1")).save(d + "/Diffuse.jpg", quality=92)
    pas = taille * 1000 / len(relief)
    gx = (np.roll(relief, -1, 1) - np.roll(relief, 1, 1)) / (2 * pas) * force
    gy = (np.roll(relief, 1, 0) - np.roll(relief, -1, 0)) / (2 * pas) * force
    v = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    Image.fromarray(((v * 0.5 + 0.5) * 255 + 0.5).astype("u1")).save(d + "/nor_gl.jpg", quality=92)
    print(nom, "moyenne linéaire", c.reshape(-1, 3).mean(0).round(3))


def filon(rng, n: int, axe: tuple, ecart: float, large: np.ndarray, phase: float) -> tuple:
    """veines qui traversent la plaque selon axe (entiers : aucun raccord) : distance au filet et distance à son halo, plus calme, en largeurs de veine,
    puis part gardée (nulle là où une veine se refermerait en boucle)"""
    y, x = np.mgrid[0:n, 0:n].astype("f4") / n
    e, fin = ecart * champ(rng, n, 1.0, 6, 3.0), ecart * 0.055 * champ(rng, n, 8, 60, 2.2)
    f = axe[0] * x + axe[1] * y + phase + e
    gx, gy = axe[0] + (np.roll(e, -2, 1) - np.roll(e, 2, 1)) * n / 4, axe[1] + (np.roll(e, -2, 0) - np.roll(e, 2, 0)) * n / 4
    h, g = np.hypot(*axe), np.hypot(gx, gy)
    sens = (gx * axe[0] + gy * axe[1]) / (h * np.maximum(g, 1e-6))
    dist = lambda q: np.abs((q + 0.5) % 1 - 0.5) / np.maximum(g, 0.6 * h) / large
    return dist(f + fin), dist(f + 0.35 * fin), np.clip((g / h - 0.40) / 0.45, 0, 1) * np.clip((sens - 0.1) / 0.5, 0, 1)


def veinee(n: int = 4096, graine: int = 7) -> None:
    rng = np.random.default_rng(graine)
    c = np.ones((n, n, 3), "f4") * lin("#e6ddce").astype("f4")
    c = mele(c, "#f1ebe0", 0.40 + 0.28 * champ(rng, n, 1.2, 14, 2.4))
    c = mele(c, "#d0c0a5", 0.13 + 0.13 * champ(rng, n, 1.5, 22, 2.2, (0.6, 1.5)))
    # grandes veines en biais : un halo sable, un cœur plus soutenu, un filet sombre par endroits
    force = np.clip(0.68 + 0.45 * champ(rng, n, 1.5, 7, 2.6), 0, 1.25)
    d, halo, q = filon(rng, n, (1, 2), 0.15, 0.010 * np.exp(0.55 * champ(rng, n, 2, 14, 2.4)), 0.13)
    force = force * q
    c = mele(c, "#ccb890", force * 0.66 * np.exp(-((halo / 3.4) ** 1.25)))
    c = mele(c, "#a88c5f", force * 0.72 * np.exp(-((d / 0.70) ** 1.5)))
    c = mele(c, "#6c5a45", force * 0.66 * np.exp(-((d / 0.15) ** 2)) * np.clip(0.5 + champ(rng, n, 4, 40, 2.0), 0, 1))
    # veines secondaires : même sens, plus fines, elles s'éteignent ; une seule famille les croise, à peine visible
    for k, (axe, e, l, t, p) in enumerate((((1, 3), 0.17, 0.0032, "#ae9468", 0.72), ((2, 3), 0.16, 0.0020, "#93806a", 0.62), ((1, 1), 0.12, 0.0016, "#a68d64", 0.56), ((-1, 3), 0.18, 0.0014, "#9d8b70", 0.34))):
        d, halo, q = filon(rng, n, axe, e, l * np.exp(0.5 * champ(rng, n, 3, 30, 2.2)), 0.29 * k)
        m = np.clip(0.15 + 0.70 * champ(rng, n, 1.6, 8, 2.6), 0, 1) * q
        c = mele(c, "#dccfb8", 0.45 * p * m * np.exp(-((halo / 5) ** 1.3)))
        c = mele(c, t, p * m * np.exp(-(d**1.6)))
    c *= (1 + 0.010 * champ(rng, n, 90, 900, 1.0))[..., None]
    ecrit("projet_quartzite", c, 0.02 * champ(rng, n, 2, 40, 2.4), 1.0, 3.0)


def claire(n: int = 4096) -> None:
    """dalles de 120 × 60 posées à joints décalés d'une demi-dalle ; chacune est taillée ailleurs dans la carrière"""
    rng = np.random.default_rng(17)
    fond = np.ones((n, n, 3), "f4") * lin("#d6cab6").astype("f4")
    # lits de la pierre, presque horizontaux, à peine marqués, puis nuages
    onde = 0.014 * champ(rng, n, 1, 6, 2.8)
    lits = deforme(champ(rng, n, 1, 9, 1.6, (1.0, 0.10)), 0 * onde, onde)
    fins = deforme(champ(rng, n, 2, 30, 1.2, (1.0, 0.09)), 0 * onde, onde)
    fond = mele(fond, "#e6dccb", 0.45 + 0.24 * lits)
    fond = mele(fond, "#c3b297", 0.10 + 0.10 * fins)
    fond = mele(fond, "#cdbfa8", 0.16 * champ(rng, n, 2, 20, 2.2))
    # coquilles et grains, très discrets
    g = champ(rng, n, 120, 700, 0.6)
    fond = mele(fond, "#efe7d9", 0.22 * np.clip(g - 1.5, 0, 1))
    fond = mele(fond, "#a08d72", 0.30 * np.clip(-g - 1.9, 0, 1))
    c, relief = np.empty_like(fond), np.zeros((n, n), "f4")
    H, L = n // 4, n // 2
    j = max(1, round(0.0018 / 2.4 * n / 2))  # demi-joint
    for r in range(4):
        for k in range(2):
            x0 = (k * L + (r % 2) * L // 2) % n
            dx, dy = rng.integers(0, n, 2)
            b = np.roll(fond, (-dy, -dx), (0, 1))[:H, :L]
            if rng.random() < 0.5:
                b = b[::-1, ::-1]
            b = b * (1 + rng.uniform(-0.045, 0.045)) * (1 + np.array([1, 0, -1]) * rng.uniform(-0.012, 0.012))
            x = (np.arange(L) + x0) % n
            c[r * H : (r + 1) * H][:, x] = b
    y, x = np.mgrid[0:n, 0:n]
    r = y // H
    u, v = (x - (r % 2) * L // 2) % L, y % H
    d = np.minimum(np.minimum(u, L - 1 - u), np.minimum(v, H - 1 - v)).astype("f4")
    joint = d < j
    c[joint] = lin("#bdb09b") * (1 + 0.05 * champ(rng, n, 60, 600, 1.0)[joint][:, None])
    relief = np.where(joint, -0.7, np.minimum(0, (d - 3 * j) * 0.04)) + 0.015 * champ(rng, n, 30, 400, 1.4)
    ecrit("projet_calcaire", c, relief.astype("f4"), 1.0, 2.4)


if __name__ == "__main__":
    taille = [int(f) for f in sys.argv[1:] if f.isdigit()] or [3072]
    for f in [f for f in sys.argv[1:] if not f.isdigit()] or ("veinee", "claire"):
        globals()[f](taille[0])
