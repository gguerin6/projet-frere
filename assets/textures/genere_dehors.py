"""Textures dessinées pour les abords (raccordables) : tôle nervurée des toits voisins, gravier des accotements.

Usage : python assets/textures/genere_dehors.py [bac] [gravier]   (les deux par défaut, environ 10 s)
Mêmes conventions que genere_sols.py, dont il reprend les outils.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as flou

from genere_sols import ICI, M, N, bruit, ecrit, pose, toile


def bac() -> None:
    """tôle nervurée grise, une nervure tous les 50 cm sur 2 m de côté, dans le sens de la pente ; neutre : la teinte vient de la matière. Relief en vraie grandeur"""
    rng = np.random.default_rng(50)
    x = (np.arange(M) + 0.5) / M * 2.0
    d = np.abs((x + 0.25) % 0.5 - 0.25)  # distance à la nervure la plus proche, en m
    h = 0.034 * np.clip((0.022 - d) / 0.011, 0, 1) + 0.0015 * np.exp(-(((d - 0.125) / 0.006) ** 2))  # nervure, et un pli de raidissement à mi-distance
    h = flou(h, 1.5, mode="wrap")
    g = (np.roll(h, -1) - np.roll(h, 1)) / (2 * 2.0 / M)
    v = np.stack([-np.broadcast_to(g, (M, M)), np.zeros((M, M)), np.ones((M, M))], 2)
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    coule = flou(rng.standard_normal((M // 4, M // 4)), (90, 2.2), mode="wrap")  # coulures dans la pente
    coule = np.asarray(Image.fromarray((coule / coule.std()).astype("f4")).resize((M, M), Image.BICUBIC))
    c = 158 * (1 + 0.035 * coule + 0.03 * bruit(rng, 120) + 0.012 * rng.standard_normal((M, M)))
    c = c * (1 - 0.16 * np.exp(-(((d - 0.026) / 0.005) ** 2)))  # poussière au pied des nervures
    y = np.arange(M) / M * 2.0
    c = c * (1 - 0.10 * np.exp(-(((y[:, None] - 0.9) / 0.004) ** 2)))  # recouvrement de deux feuilles
    os.makedirs(f"{ICI}/projet_bac", exist_ok=True)
    Image.fromarray(np.repeat(np.clip(c, 0, 255).astype("u1")[..., None], 3, 2)).resize((N, N), Image.LANCZOS).save(f"{ICI}/projet_bac/Diffuse.jpg", quality=88)
    Image.fromarray(((v * 0.5 + 0.5) * 255).astype("u1")).resize((N, N), Image.LANCZOS).save(f"{ICI}/projet_bac/nor_gl.jpg", quality=90)
    print("projet_bac")


def gravier() -> None:
    """gravier de bord de route : cailloux de 3 à 25 mm sur terre sèche, quelques brins de paille ; 1,5 m de côté"""
    rng = np.random.default_rng(23)
    g = 0.5 * bruit(rng, 6) + 0.4 * bruit(rng, 30)
    c = np.clip(np.array((112, 104, 90)) * (1 + 0.14 * g[..., None]), 0, 255)
    a, b = Image.fromarray(c.astype("u1")), Image.fromarray(np.clip(60 + 22 * g, 0, 255).astype("u1"))
    d = [ImageDraw.Draw(a), ImageDraw.Draw(b)]
    for i in range(30_000):
        r = 2.6 + 15 * rng.random() ** 5
        x, y = rng.random(2) * M
        k = int(rng.integers(5, 8))
        t = (np.arange(k) + rng.random(k) * 0.6) * 2 * np.pi / k
        e, f = rng.uniform(0.75, 1.25), rng.random() * np.pi
        q = np.stack([r * e * np.cos(t), r / e * np.sin(t)], 1) @ np.array(((np.cos(f), np.sin(f)), (-np.sin(f), np.cos(f))))
        v = np.clip(rng.normal(143, 19), 88, 206)
        w = rng.normal(0, 0.018)
        pose(d, "polygon", q + (x, y), (int(v * (1.02 + w)), int(v), int(v * (0.935 - w))), int(np.clip(105 + 7.5 * r + rng.normal(0, 18), 90, 250)))
    for i in range(420):
        x, y = rng.random(2) * M
        t, l, v = rng.random() * 2 * np.pi, rng.uniform(25, 80), rng.uniform(130, 172)
        pose(d, "line", np.array([(x, y), (x + l * np.cos(t), y + l * np.sin(t))]), (int(v), int(v * 0.90), int(v * 0.66)), 200, width=2)
    ecrit("projet_gravier", a, b, 1.7, 1.5)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("bac", "gravier"):
        globals()[f]()
