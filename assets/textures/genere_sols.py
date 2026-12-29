"""Textures dessinées pour le projet (raccordables) : herbe d'alpage, terre plantée, enrobé, béton taloché. Les murs de pierre : genere_moellons.py.

Usage : python assets/textures/genere_sols.py [herbe] [terre] [enrobe] [beton]   (toutes par défaut, environ 40 s)
Écrit projet_<nom>/Diffuse.jpg et nor_gl.jpg, lus comme les autres textures par le modèle et par l'application.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as flou

ICI = os.path.dirname(os.path.abspath(__file__))
N, S = 1024, 2  # taille finale, suréchantillonnage
M = N * S


def bruit(rng: np.random.Generator, sigma: float) -> np.ndarray:
    """bruit lissé raccordable, moyenne 0, écart type 1"""
    b = flou(rng.standard_normal((M // 4, M // 4)), sigma / 4, mode="wrap")
    b = np.asarray(Image.fromarray(np.pad(b, 2, mode="wrap").astype("f4")).resize((M + 16, M + 16), Image.BICUBIC))[8:-8, 8:-8]
    return (b - b.mean()) / b.std()


def pose(d: list, forme: str, boite: np.ndarray, teinte: tuple, h: int, **k) -> None:
    """dessine une forme et ses copies de l'autre côté des bords : la texture se raccorde"""
    x0, y0, x1, y1 = boite.min(0).tolist() + boite.max(0).tolist()
    for dx in [0] + ([M] if x0 < 0 else []) + ([-M] if x1 >= M else []):
        for dy in [0] + ([M] if y0 < 0 else []) + ([-M] if y1 >= M else []):
            p = [(u + dx, v + dy) for u, v in boite.tolist()]
            getattr(d[0], forme)(p, fill=teinte, **k)
            getattr(d[1], forme)(p, fill=h, **k)


def ecrit(nom: str, couleur: Image.Image, relief: Image.Image, force: float, lisse: float = 1.0) -> None:
    os.makedirs(f"{ICI}/{nom}", exist_ok=True)
    c = np.asarray(couleur, float)
    bas = np.stack([flou(c[..., k], M / 14, mode="wrap") for k in range(3)], 2)
    c = c - 0.75 * (bas - bas.mean((0, 1)))  # sans grandes taches : la répétition ne se voit pas
    Image.fromarray(np.clip(c, 0, 255).astype("u1")).resize((N, N), Image.LANCZOS).save(f"{ICI}/{nom}/Diffuse.jpg", quality=90)
    h = flou(np.asarray(relief, float) / 255, lisse, mode="wrap")
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * force, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * force
    v = np.stack([-gx, gy, np.ones_like(h)], 2)  # convention OpenGL : vert vers le haut de l'image
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    Image.fromarray(((v * 0.5 + 0.5) * 255).astype("u1")).resize((N, N), Image.LANCZOS).save(f"{ICI}/{nom}/nor_gl.jpg", quality=90)
    print(nom, "couleur moyenne", np.round(c.mean((0, 1))))


def toile(fond: tuple) -> tuple:
    a, b = Image.new("RGB", (M, M), fond), Image.new("L", (M, M), 0)
    return a, b, [ImageDraw.Draw(a), ImageDraw.Draw(b)]


def herbe() -> None:
    """brins de 3 à 7 cm sur 1,6 m de côté, prairie d'altitude avec un peu de paille"""
    rng = np.random.default_rng(1798)
    a, b, d = toile((52, 52, 30))
    touffe, sec = bruit(rng, 50), bruit(rng, 90)
    n = 120_000
    X, Y = rng.random((2, n)) * M
    T = rng.random(n) * 2 * np.pi
    L = rng.uniform(34, 92, n)
    for i in range(n):
        u = i / n
        cx, cy, t, l = X[i], Y[i], T[i], L[i]
        q = touffe[int(cy), int(cx)]
        paille = rng.random() < 0.13 + 0.07 * sec[int(cy), int(cx)]
        base = np.array((158, 142, 92) if paille else (96, 112, 54), float)
        base = base * (0.50 + 0.62 * u) * (1 + 0.07 * q + rng.normal(0, 0.11)) + np.array((rng.normal(0, 7), rng.normal(0, 5), rng.normal(0, 4)))
        k = rng.normal(0, 0.35)
        p = np.array([(cx + np.cos(t + k * s) * l * s, cy + np.sin(t + k * s) * l * s) for s in (0, 0.5, 1)])
        pose(d, "line", p, tuple(np.clip(base, 0, 255).astype(int).tolist()), int(70 + 185 * u), width=3 if rng.random() < 0.55 else 2)
    ecrit("projet_herbe", a, b, 1.6, 1.2)


def terre() -> None:
    """terre de plate-bande : grain, mottes, petits cailloux, brindilles ; 1,2 m de côté"""
    rng = np.random.default_rng(17)
    g = 0.5 * bruit(rng, 5) + 0.5 * bruit(rng, 14) + 0.35 * bruit(rng, 40)
    c = np.clip(np.array((99, 80, 60)) * (1 + 0.17 * g[..., None]), 0, 255)
    a, b = Image.fromarray(c.astype("u1")), Image.fromarray(np.clip(95 + 28 * g, 0, 255).astype("u1"))
    d = [ImageDraw.Draw(a), ImageDraw.Draw(b)]
    for i in range(5200):
        r = 4 + 17 * rng.random() ** 5
        x, y = rng.random(2) * M
        t = np.sort(rng.random(7)) * 2 * np.pi
        p = np.stack([x + r * np.cos(t) * rng.uniform(0.8, 1.3), y + r * np.sin(t)], 1)
        v = rng.uniform(86, 158)
        pose(d, "polygon", p, (int(v), int(v * 0.93), int(v * 0.84)), int(150 + 90 * rng.random()))
    for i in range(1500):
        x, y = rng.random(2) * M
        t, l = rng.random() * 2 * np.pi, rng.uniform(20, 80)
        v = rng.uniform(90, 150)
        pose(d, "line", np.array([(x, y), (x + l * np.cos(t), y + l * np.sin(t))]), (int(v), int(v * 0.86), int(v * 0.62)), 190, width=3)
    ecrit("projet_terre", a, b, 2.2, 1.6)


def enrobe() -> None:
    """enrobé 0/10 : granulats de 3 à 10 mm serrés dans le bitume ; 1,5 m de côté"""
    rng = np.random.default_rng(10)
    a, b, d = toile((66, 65, 64))
    use = bruit(rng, 60)
    for i in range(125_000):
        r = 2.2 + 5.0 * rng.random() ** 2.4
        x, y = rng.random(2) * M
        t = (np.arange(5) + rng.random(5) * 0.7) * 2 * np.pi / 5
        p = np.stack([x + r * np.cos(t), y + r * np.sin(t)], 1)
        v = np.clip(rng.normal(108, 20) + 4 * use[int(y), int(x)], 62, 178)
        pose(d, "polygon", p, (int(v * 1.01), int(v), int(v * 0.975)), int(120 + 120 * rng.random()))
    ecrit("projet_enrobe", a, b, 0.9, 1.4)


def beton() -> None:
    """dalle de béton lissée à l'hélicoptère, 4 m de côté en 2 048 points : grain fin, nuages de séchage, passes de lisseuse en arcs, quelques pores. Ni éclat ni granulat apparent :
    ils faisaient un granito, et le motif de 2 m se voyait. Même couleur moyenne qu'avant : la lumière calculée reste juste"""
    n, rng = 2048, np.random.default_rng(3)

    def b(s: float) -> np.ndarray:
        """bruit lissé raccordable, taches de s points (2 mm)"""
        k = max(1, int(s / 4))
        z = flou(rng.standard_normal((n // k, n // k)).astype("f4"), s / k, mode="wrap")
        if k > 1:
            z = np.asarray(Image.fromarray(np.pad(z, 4, mode="wrap")).resize((n + 8 * n // (n // k), n + 8 * n // (n // k)), Image.BICUBIC))
            o = (len(z) - n) // 2
            z = z[o : o + n, o : o + n]
        return (z - z.mean()) / z.std()

    nuage = b(128)
    bord = np.exp(-(((nuage - 0.35) / 0.10) ** 2))  # liseré plus sombre au bord d'une zone qui a séché plus tard
    passes = Image.new("L", (n, n), 128)
    d = ImageDraw.Draw(passes)
    for _ in range(170):  # lisseuse : faisceaux d'arcs presque parallèles
        cx, cy, r0, t0, l = *(rng.random(2) * n), rng.uniform(180, 420), rng.uniform(0, 360), rng.uniform(50, 150)
        for i in range(int(rng.integers(8, 22))):
            r, v = r0 + i * rng.uniform(3, 7), int(128 + rng.normal(0, 26))
            e0, w = rng.uniform(-3, 3), int(rng.integers(1, 4))
            for dx in (-n, 0, n):
                for dy in (-n, 0, n):
                    if -r < cx + dx < n + r and -r < cy + dy < n + r:
                        d.arc((cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r), t0 + e0, t0 + l, fill=v, width=w)
    passes = flou(np.asarray(passes, "f4") / 128 - 1, 1.1, mode="wrap")
    grain = flou(rng.standard_normal((n, n)).astype("f4"), 0.6, mode="wrap")
    grain /= grain.std()
    g = 0.016 * grain + 0.012 * b(3) + 0.013 * b(16) + 0.020 * b(64) + 0.030 * nuage - 0.022 * bord + 0.110 * passes
    c = np.array((160, 157, 151), "f4") * (1 + g[..., None] * np.array((1.0, 1.0, 1.06), "f4"))
    h = 150 + 260 * (0.10 * passes + 0.006 * grain + 0.012 * b(10))
    im, h = Image.fromarray(np.clip(c, 0, 255).astype("u1")), Image.fromarray(np.clip(h, 0, 255).astype("u1"))
    e = [ImageDraw.Draw(im), ImageDraw.Draw(h)]
    for _ in range(230):  # pores
        r = 0.7 + 1.5 * rng.random() ** 3
        x, y = rng.uniform(4, n - 4, 2)
        for q, v in zip(e, ((112, 109, 104), 95)):
            q.ellipse((x - r, y - r, x + r, y + r), fill=v)
    os.makedirs(f"{ICI}/projet_beton", exist_ok=True)
    a = np.asarray(im, "f4")
    im = Image.fromarray(np.clip(a * (np.array((158, 155, 149)) / a.mean((0, 1))), 0, 255).astype("u1"))
    im.save(f"{ICI}/projet_beton/Diffuse.jpg", quality=88)
    z = flou(np.asarray(h, "f4") / 255, 0.7, mode="wrap")
    v = np.stack([-(np.roll(z, -1, 1) - np.roll(z, 1, 1)) * 1.3, (np.roll(z, -1, 0) - np.roll(z, 1, 0)) * 1.3, np.ones_like(z)], 2)
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    Image.fromarray(((v * 0.5 + 0.5) * 255).astype("u1")).save(f"{ICI}/projet_beton/nor_gl.jpg", quality=86)
    print("projet_beton couleur moyenne", np.round(np.asarray(im, float).mean((0, 1))))


if __name__ == "__main__":
    for f in sys.argv[1:] or ("herbe", "terre", "enrobe", "beton"):
        globals()[f]()
