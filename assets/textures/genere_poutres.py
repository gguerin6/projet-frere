"""Épicéa massif des pannes et de la faîtière des combles : 13 faces de poutre de 22 cm, longues de 2,90 m, qui se raccordent bout à bout (0,7 mm par point).
Dessinées comme les lames du lambris (genere_bois.py), une fois et demie plus grand : une grosse pièce est prise plus près du cœur de l'arbre, ses nœuds sont plus gros,
et elle se fend un peu en séchant. Même couleur moyenne que hinoki_planks, que cette image remplace : la lumière déjà calculée reste juste.
Usage : python assets/textures/genere_poutres.py [1024]   (une minute ; un nombre : essai plus petit)
"""
import os
import sys

import numpy as np
from PIL import Image

import genere_bois as B

S, RANGS, F = 2.9, 13, 1.5  # taille du motif en m (échelle de la matière panne), faces par image (fil(), niveau_combles.py), agrandissement du dessin
MOY = np.array(B.MOY["lambris"], "f4")


class Poutre(B.Piece):
    """face d'une pièce qui contient le cœur ; le dessin se referme sur lui-même dans la longueur"""

    def coeur(s, d: float, y0: float, pente: float, onde: float) -> np.ndarray:
        X = s.y - 0.6 * y0 - s.ligne(500, onde * 1.2)
        return np.sqrt(X * X + (58 + 0.4 * d + pente * s.L / 6.3 * np.sin(2 * np.pi * s.z / s.L) + s.ligne(240, onde * 0.7)) ** 2)


def gerces(p: Poutre, D: np.ndarray, h: np.ndarray) -> None:
    """fentes de séchage : de un à trois traits fins, dans le fil, vers le milieu de la face"""
    g = p.rng
    for _ in range(g.integers(1, 4)):
        long, l = g.uniform(110, 420), g.uniform(0.22, 0.50)
        z = g.uniform(0.6 * long, p.L - 0.6 * long)
        t = np.clip(1 - (2 * (p.z - z) / long) ** 2, 0, 1) ** 0.7 * np.clip(0.75 + p.ligne(9, 0.35), 0, 1.2)
        m = np.exp(-0.5 * ((p.y - g.normal(0, 0.17 * p.l) - 0.008 * g.normal() * (p.z - z) - p.ligne(130, 0.9) - p.ligne(16, 0.12)) / (l * t + 0.05)) ** 2) * (t > 0.02)
        D += 1.25 * m
        h -= 0.45 * m


def face(g: np.random.Generator, n: int, N: int) -> tuple:
    """une rangée de l'image : couleur linéaire, relief en mm, rugosité ; refaite tant qu'un nœud ou une fente tombe au raccord"""
    mm = S * 1000 / N
    while True:
        p = Poutre(g, S * 1000 / F, n * mm / F, mm / F, mm / F / 2)
        D, T, h = B.epicea(p)
        gerces(p, D, h)
        if np.abs(D[:, 0] - D[:, -1]).mean() < 1.6 * np.median(np.abs(np.diff(D, axis=1)).mean(0)):
            break
    c = B.moyenne(B.peint(D, T, np.array((0.79, 1.0, 1.20), "f4")), n, N)
    c *= (MOY / c.mean((0, 1), dtype="f8") * g.uniform(0.96, 1.04)).astype("f4")
    return c, B.moyenne(h * F, n, N), B.moyenne(0.66 + 0.10 * D, n, N)


def main(N: int = 4096) -> None:
    g, X = np.random.default_rng(1798), np.round(np.arange(RANGS + 1) * N / RANGS).astype(int)
    C, V, R = np.empty((N, N, 3), "u1"), np.empty((N, N, 3), "u1"), np.empty((N, N), "u1")
    octet = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype("u1")  # noqa: E731
    for a, b in zip(X, X[1:]):
        c, h, r = face(g, b - a, N)
        C[a:b] = octet(np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055))
        k = 2 * S * 1000 / N
        v = np.stack([(np.roll(h, 1, 1) - np.roll(h, -1, 1)) / k, np.gradient(h, axis=0) * 2 / k, np.ones_like(h)], -1)  # normales OpenGL
        V[a:b] = octet(v / np.linalg.norm(v, axis=-1, keepdims=True) * 0.5 + 0.5)
        R[a:b] = octet(r)
    d = B.R + "projet_panne"
    os.makedirs(d, exist_ok=True)
    Image.fromarray(C).save(d + "/Diffuse.jpg", quality=91)
    Image.fromarray(V).save(d + "/nor_gl.jpg", quality=90)
    Image.fromarray(R).resize((N // 2, N // 2), Image.BOX).save(d + "/Rough.jpg", quality=82)
    print("panne", N, {f: os.path.getsize(f"{d}/{f}.jpg") >> 10 for f in ("Diffuse", "nor_gl", "Rough")}, "Ko")


if __name__ == "__main__":
    main(*(int(f) for f in sys.argv[1:2]))
