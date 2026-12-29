"""Murs de moellons jointoyés à la chaux, dessinés pierre par pierre, comme les monterait un maçon : lits irréguliers, joints croisés, grosses pierres sur deux lits, éclats, cales.
- moellon       : le mur ouest du salon du 2e, 5,95 x 2,67 m, posé une seule fois ; ses pierres de bout sont plus grosses ;
- pierre        : murs du rez-de-chaussée et façades, 4,80 m de côté, raccordable dans les deux sens ;
- pierre_voisin : maisons voisines, même taille, pierre plus grise et joints salis.
Chaque pierre reçoit ses propres morceaux de roche, tournés et retournés, pris dans les photos rock_wall_10 et stone_wall_04 (Poly Haven, CC0) avec le relief mesuré qui les accompagne.
La couleur moyenne reste celle de l'ancienne image : la lumière déjà calculée vaut toujours.

Usage : python assets/textures/genere_moellons.py [moellon] [pierre] [pierre_voisin] [2.5]   (tous par défaut, 1 à 3 min chacun ; un nombre : mm par point, pour un essai)
Écrit projet_<nom>/Diffuse.jpg, nor_gl.jpg (pentes vraies, à employer à la force 1) et, sauf pour les voisins, relief.png (16 bits, 1 000 par mm, nu du mur à 20 mm ; lu par relief(), pipeline/matieres.py).
"""
import math
import os
import sys
import time

import cv2
import numpy as np
from PIL import Image

ICI = os.environ.get("MOELLONS_SORTIE") or os.path.dirname(os.path.abspath(__file__))
PHOTOS = os.path.dirname(os.path.abspath(__file__))
JEUX = dict(  # graine, largeur et hauteur en mm, mm par point (images, puis carte de hauteur ; 0 : aucune, vu de loin), raccordable, réglages
    moellon=(1798, 5950, 2670, 1.0, 2.5, False, dict(prises=((2850, 2370, 151, 80),))),  # double prise à 30 cm du sol (appareillage, niveau_n2.py) : à déplacer avec elle
    pierre=(1480, 4800, 4800, 1.5625, 4.0, True, dict(rares=0.0, ecart=0.055)),
    pierre_voisin=(1907, 4800, 4800, 2.34375, 0, True, dict(rares=0.0, ecart=0.060, gris=1.0, moyenne=(0.405, 0.372, 0.318))),
)
MOYENNE = (0.4440, 0.3750, 0.2853)  # couleur linéaire moyenne de l'ancienne image
LM, LX, HM, HX = 120, 550, 80, 285  # longueur et hauteur des pierres, en mm
# faces de pierre dans les photos (x0, y0, x1, y1), sans terre ni herbe ; au-delà de 1024, elles se raccordent
ROCHES = dict(rock_wall_10=[(372, 26, 640, 106), (858, 30, 1050, 118), (640, 6, 790, 58), (128, 150, 270, 204), (292, 210, 440, 262), (264, 340, 430, 436), (452, 358, 548, 444), (40, 384, 208, 498), (4, 308, 84, 384), (300, 474, 520, 520), (640, 124, 800, 174), (526, 212, 722, 292),
         (756, 198, 1072, 294), (704, 326, 846, 378), (880, 336, 990, 380), (588, 392, 738, 464), (618, 484, 900, 536), (618, 484, 770, 574), (4, 544, 190, 606), (200, 526, 348, 556), (236, 590, 356, 700), (384, 548, 580, 604), (384, 638, 598, 690), (290, 806, 478, 870),
         (186, 738, 276, 822), (6, 900, 142, 1006), (152, 948, 234, 1016), (806, 556, 1020, 688), (700, 612, 818, 674), (690, 752, 824, 872), (852, 735, 1050, 900), (540, 886, 740, 958), (878, 934, 956, 1010), (612, 700, 696, 770)],
    stone_wall_04=[(228, 8, 382, 66), (408, 12, 540, 78), (568, 8, 740, 72), (6, 248, 156, 312), (186, 256, 296, 310), (496, 258, 634, 318), (188, 338, 358, 414), (402, 356, 572, 432), (722, 330, 868, 406), (894, 342, 1018, 412),
         (180, 444, 356, 494), (378, 454, 508, 494), (452, 514, 582, 584), (18, 590, 180, 668), (210, 598, 312, 666), (632, 608, 730, 680), (762, 612, 888, 676), (60, 690, 192, 758), (228, 696, 348, 754), (30, 862, 174, 926),
         (210, 858, 344, 912), (366, 854, 502, 928), (540, 856, 768, 926), (798, 864, 926, 926), (174, 946, 290, 1006), (526, 956, 630, 1004)])
s2l = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
l2s = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


# ---------------------------------------------------------------- la pose
def lits(rng: np.random.Generator, H: float, tore: bool) -> np.ndarray:
    """hauteurs des lits, en mm ; jamais deux pareilles, ni deux minces, de suite"""
    while True:
        h: list = []
        while sum(h) < H - 60:
            q = float(rng.choice([rng.normal(112, 12), rng.normal(165, 16), rng.normal(218, 20)], p=[0.17, 0.45, 0.38]))
            if h and (abs(q - h[-1]) < 22 or max(q, h[-1]) < 140):
                continue
            h.append(float(np.clip(q, 92, 262)))
        e = H / sum(h)
        if not tore or (abs(e - 1) < 0.05 and abs(h[0] - h[-1]) > 22 and max(h[0], h[-1]) > 140):
            return np.array(h) * (e if tore else 1)


def coupe(rng: np.random.Generator, a: float, b: float, h: float, voisins: list) -> list:
    """partage de a à b en pierres : joints croisés avec ceux des lits voisins (6,5 cm au moins si possible), longueurs en rapport avec la hauteur ; le meilleur de 260 tirages"""
    if b - a < 1.95 * LM:
        return [a, b]
    best, meilleur, J = -1e18, [a, b], np.array(voisins or [-1e9])
    for _ in range(260):
        x, X = a, [a]
        while True:
            l = np.clip(h * np.exp(rng.normal(np.log(1.85), 0.42)), max(LM, 0.95 * h), LX)
            if b - x - l < max(LM, 0.9 * h):
                break
            x += l
            X.append(x)
        l = np.diff([*X, b])
        q = l / h
        s = -0.06 * np.maximum(0, l - LX).sum() - 6 * np.maximum(0, 0.95 - q).sum() - 1.2 * np.maximum(0, q - 3.4).sum() - 0.4 * (np.log(q / 1.9) ** 2).sum()
        if len(l) > 1:  # deux voisines de même longueur : trop régulier ; joint au-dessus d'un joint : coup de sabre
            s -= 1.3 * np.mean(np.abs(np.diff(l)) < 35) + 7 * np.maximum(0, 1 - np.abs(np.array(X[1:])[:, None] - J[None]).min(1) / 65).sum()
        s /= math.sqrt(len(l))
        if s > best:
            best, meilleur = s, [*X, b]
    return meilleur


def pose(rng: np.random.Generator, L: float, H: float, tore: bool) -> np.ndarray:
    """les quatre coins de chaque pierre, joints compris, en mm : bas gauche, bas droit, haut droit, haut gauche"""
    h = lits(rng, H, tore)
    K, Y, t, P = len(h), np.r_[0, np.cumsum(h)], np.arange(1, 6), L if tore else 1.35 * L
    A = rng.normal(0, 1, (K + 1, 5, 2)) / t[None, :, None] ** 0.9
    if tore:
        A[K] = A[0]
    onde = [0.075 * min(h[(k - 1) % K], h[k % K]) for k in range(K + 1)]  # un lit n'est jamais de niveau d'un bout à l'autre
    lit = lambda k, x: Y[k] + onde[k] * float((A[k, :, 0] * np.cos(2 * np.pi * t * x / P) + A[k, :, 1] * np.sin(2 * np.pi * t * x / P)).sum())
    R, prises, dessous, premier, tours = [], [], [], [], (-L, 0, L) if tore else (0,)
    for k in range(K):
        libre = k + 1 < K
        if tore and not prises:
            o = max(rng.uniform(0, L, 60), key=lambda o: min([abs((o - d + L / 2) % L - L / 2) for d in dessous] or [0]))
            vides = [(o, o + L)]
        elif tore:
            vides = [(prises[i][1], prises[(i + 1) % len(prises)][0] + L * (i == len(prises) - 1)) for i in range(len(prises))]
        else:
            bords = [(0, 0.0), *prises, (L, 0)]
            vides = [(p[1], q[0]) for p, q in zip(bords, bords[1:])]
        J, neuves = [v for q in prises for v in q], []
        for a, b in vides:
            if b - a < 20:
                continue
            X = coupe(rng, a, b, h[k], [d + e for d in dessous + (premier if tore and not libre else []) for e in tours])
            J += X
            for p, q in zip(X, X[1:]):
                w, bout = q - p, not tore and (p < 1 or q > L - 1)
                grande = libre and h[k] + h[k + 1] <= HX + 25 and 0.9 * (h[k] + h[k + 1]) < w
                if grande and rng.random() < (0.9 if bout else 0.42) and all(abs(p - r) > 200 and abs(q - r) > 200 for n in neuves for r in n):
                    R.append((k, k + 2, p, q, 0, 1))  # grosse pierre, haute de deux lits
                    o = p % L if tore else p
                    neuves.append((o, o + w))
                elif h[k] > 178 and w > 150 and not bout and rng.random() < 0.24:  # deux ou trois pierres superposées
                    f, u = float(np.clip(rng.normal(0.5, 0.08), HM / h[k], 1 - HM / h[k])), rng.random() < 0.5
                    for c, d, s in ((0, f, u), (f, 1, not u)):
                        g = p + w * rng.uniform(0.38, 0.62)
                        R += [(k, k + 1, p, g, c, d), (k, k + 1, g, q, c, d)] if w > 340 or (w > 262 and s) else [(k, k + 1, p, q, c, d)]
                else:
                    R.append((k, k + 1, p, q, 0, 1))
        dessous = [v % L if tore else v for v in J]
        premier = premier or dessous
        prises = sorted(neuves)
    Q = []
    for k0, k1, p, q, c, d in R:
        a0, a1, b0, b1 = lit(k0, p), lit(k1, p), lit(k0, q), lit(k1, q)
        Q.append([(p, a0 + (a1 - a0) * c), (q, b0 + (b1 - b0) * c), (q, b0 + (b1 - b0) * d), (p, a0 + (a1 - a0) * d)])
    return np.array(Q)


# ---------------------------------------------------------------- la matière
def champ(rng: np.random.Generator, forme: tuple, pas: float, court: float, grand: float, pente: float = 2.0) -> np.ndarray:
    """bruit sans raccord, écart type 1, longueurs d'onde de court à grand (mm) ; forme en points, pas en mm par point. Même dessin à toutes les finesses, sauf le grain"""
    g, p = np.random.default_rng(int(rng.integers(1 << 62))), max(pas, court / 2.6)
    n = [max(8, round(f * pas / p)) for f in forme]
    s = np.fft.rfft2(g.standard_normal(n, dtype="f4"))
    f = np.hypot(np.fft.fftfreq(n[0], p)[:, None], np.fft.rfftfreq(n[1], p)[None]).astype("f4")
    f[0, 0] = 1
    e = f ** (-pente / 2 - 0.5) * (1 - np.exp(-((f * grand) ** 4))) * np.exp(-((f * court * 0.8) ** 4))
    e[0, 0] = 0
    z = np.fft.irfft2(s * e, n).astype("f4")
    z = (z - z.mean()) / z.std()
    if n != list(forme):
        y, x = (((np.arange(f) + 0.5) * m / f + 3.5).astype("f4") for f, m in zip(forme, n))
        z = cv2.remap(np.pad(z, 4, mode="wrap"), *np.meshgrid(x, y), cv2.INTER_CUBIC)
    return z


def roches() -> list:
    """morceaux des photos : couleur ramenée à 1 en moyenne, et relief fin en mm, retrouvé depuis la carte de normales"""
    P = []
    for photo, L in ROCHES.items():
        lis = lambda f: np.asarray(Image.open(f"{PHOTOS}/{photo}/{f}.jpg").convert("RGB"), "f4") / 255
        c, n = s2l(lis("Diffuse")).astype("f4"), lis("nor_gl") * 2 - 1
        z = np.maximum(n[..., 2], 0.25)
        gx, gy = -n[..., 0] / z, n[..., 1] / z  # pentes, y vers le bas
        u, v = np.meshgrid(*[np.fft.fftfreq(1024) * 2 * np.pi] * 2)
        d = u * u + v * v
        d[0, 0] = 1
        h = (np.fft.ifft2((-1j * u * np.fft.fft2(gx - gx.mean()) - 1j * v * np.fft.fft2(gy - gy.mean())) / d).real * 1.45).astype("f4")
        h -= cv2.GaussianBlur(np.pad(h, 96, mode="wrap"), (0, 0), 22)[96:-96, 96:-96]
        c, h = np.concatenate([c, c[:, :200]], 1), np.concatenate([h, h[:, :200]], 1)
        for x0, y0, x1, y1 in L:
            a, r = c[y0:y1, x0:x1].copy(), h[y0:y1, x0:x1].copy()
            l = a.mean(2)
            if photo == "stone_wall_04":  # terre restée dans un angle : reprise avec le grain de la même pierre
                m = cv2.dilate((cv2.GaussianBlur(l, (0, 0), 1.5) < 0.72 * np.median(l)).astype("u1"), np.ones((7, 7), "u1")) > 0
                a[m], r[m] = a[~m][np.random.default_rng(len(P)).integers((~m).sum(), size=m.sum())], np.median(r[~m])
                l = a.mean(2)
            a = a * (l.mean() / cv2.GaussianBlur(l, (0, 0), 26, borderType=cv2.BORDER_REFLECT_101))[..., None] ** 0.6  # sans l'ombre que la vraie pierre portait sur ses bords
            P.append((a / a.mean((0, 1)), r - r.mean()))
    return P


def roche(rng: np.random.Generator, B: list, w: float, h: float, X: np.ndarray, Y: np.ndarray, trouble: np.ndarray) -> tuple:
    """couleur et relief fin d'une pierre de w x h mm, faits d'un à quatre morceaux tournés, retournés et étirés au hasard, qui se fondent l'un dans l'autre ; X, Y : mm depuis son centre.
    Jamais de reflet en miroir, que l'œil repère aussitôt : chaque morceau ne sert que là où il a de la matière"""
    nx, ny = max(1, round(w / 210)), max(1, round(h / 105))
    som, poids = 0, 1e-6
    for j in range(ny):
        for k in range(nx):
            lw, lh = w / nx * (1.0 if nx == 1 else 1.35), h / ny * (1.0 if ny == 1 else 1.35)
            e = 9.0
            for _ in range(7):  # le moins étiré de quelques tirages : trop agrandi, un morceau paraîtrait flou à côté de ses voisins
                b = B[int(rng.integers(len(B)))]
                q = b[1].shape[1] < 1.7 * b[1].shape[0] and rng.random() < 0.3  # posé debout
                f = max(lw / b[1].shape[not q], lh / b[1].shape[q]) * 1.04  # mm par point de photo
                if f < e:
                    e, quart, (a, r) = f, q, b
                if e < 1.45:
                    break
            H, L = r.shape
            e = max(e, rng.uniform(1.0, 1.45))
            t = math.radians(rng.normal(0, 3)) + (math.pi / 2 if quart else 0) + (math.pi if rng.random() < 0.5 else 0)
            m = 1 if rng.random() < 0.5 else -1
            x, y = X - (k + 0.5 - nx / 2) * w / nx, Y - (j + 0.5 - ny / 2) * h / ny
            jx, jy = max(0, L - (lh if quart else lw) / e) / 2, max(0, H - (lw if quart else lh) / e) / 2
            u = ((x * math.cos(t) + y * math.sin(t)) * m / e + L / 2 + rng.uniform(-jx, jx)).astype("f4")
            v = ((-x * math.sin(t) + y * math.cos(t)) / e + H / 2 + rng.uniform(-jy, jy)).astype("f4")
            p = np.ones(x.shape, "f4")
            if nx * ny > 1:
                p = np.clip(np.minimum(np.minimum(u, L - 1 - u), np.minimum(v, H - 1 - v)) * e / 14 + 0.6, 0.02, 1)
                p = p * np.exp(-3.2 * ((x / (w / nx)) ** 2 + (y / (h / ny)) ** 2) + 0.9 * np.roll(trouble, 37 * (j * nx + k), 1)) ** 1.6
            f = dict(interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            som, poids = som + np.dstack([np.maximum(cv2.remap(a, u, v, **f), 0.02), cv2.remap(r, u, v, **f) * e / 1.45]) * p[..., None], poids + p
    som = som / poids[..., None]
    return som[..., :3], som[..., 3]


def moins(L: list, r: float) -> np.ndarray:
    """la plus petite de plusieurs distances, angles arrondis sur r mm"""
    L = np.stack(L)
    m = L.min(0)
    return m - r * np.log(np.exp(-(L - m) / r).sum(0))


# ---------------------------------------------------------------- le mur
def mur(graine: int, large: float, haut: float, pas: float, tore: bool, rares: float = 0.06, ecart: float = 0.062, gris: float = 0.0, moyenne: tuple = MOYENNE, prises: tuple = ()) -> tuple:
    """couleur linéaire et relief en mm. rares : part des pierres rouillées ou gris-bleu ; ecart : écart de clarté d'une pierre à l'autre, 12 % au plus ; gris : pierre plus froide, joints salis ;
    prises : plaques fixées au mur (milieu depuis le haut à gauche, largeur, hauteur), que le maçon entoure d'un carré de mortier dressé"""
    rng, (n, m), marge = np.random.default_rng(graine), (round(haut / pas), round(large / pas)), np.array((0, 0) if tore else (45, 55))
    Q = pose(rng, large + 2 * marge[0], haut + 2 * marge[1], tore) - marge  # le mur du salon continue derrière le sol, le plafond et les murs voisins
    Q[..., 1] = haut - Q[..., 1]  # y vers le bas, comme dans l'image
    N = lambda *a: champ(rng, (n, m), pas, *a)
    dx, dy = 7.0 * N(140, 700, 2.0), 4.5 * N(180, 900, 2.0)  # rien n'est tiré au cordeau
    n1, n2, n3, n4, ample = N(14, 60, 1.6), N(4, 16, 1.2), N(40, 260, 1.4), N(2.2, 9, 0.6), N(60, 320, 2.2)
    bord = N(7, 240, 2.4)  # contour des pierres : de lentes ondulations, puis de moins en moins fortes jusqu'au grain ; une seule taille d'onde ferait un feston
    B, Hs, dist = roches(), np.full((n, m), -1e3, "f4"), np.full((n, m), -1e3, "f4")
    niveau, col = np.zeros((n, m), "f4"), np.zeros((n, m, 3), "f4")

    def pierre(i: int, q: np.ndarray, cale: bool = False) -> None:
        g = np.random.default_rng([graine, i])
        w, h, b = float(np.linalg.norm(q[1] - q[0])), float(np.linalg.norm(q[3] - q[0])), 12 if cale else 42
        x0, x1, y0, y1 = (int(math.floor(v / pas)) for v in (q[:, 0].min() - b, q[:, 0].max() + b, q[:, 1].min() - b, q[:, 1].max() + b))
        if not tore:
            x0, x1, y0, y1 = max(x0, 0), min(x1, m), max(y0, 0), min(y1, n)
        if x1 - x0 < 4 or y1 - y0 < 4:
            return
        ix, iy = np.arange(x0, x1), np.arange(y0, y1)
        W = np.ix_(iy % n, ix % m)
        X, Y, E, c = (ix[None] + 0.5) * pas + dx[W], (iy[:, None] + 0.5) * pas + dy[W], [], q.mean(0)
        for k in range(4):  # quatre côtés, chacun en retrait d'un demi-joint, inégal d'un bout à l'autre
            a, e = q[k], q[(k + 1) % 4] - q[k]
            l = float(np.linalg.norm(e))
            u, (r0, r1) = e / l, g.uniform(0, 1.5, 2) if cale else g.uniform(5.2, 11.5, 2)
            E.append((X - a[0]) * u[1] - (Y - a[1]) * u[0] - r0 - (r1 - r0) * np.clip(((X - a[0]) * u[0] + (Y - a[1]) * u[1]) / l, 0, 1))
        cotes = list(E)
        for k in np.flatnonzero(g.random(4) < (0.6 if cale else 0.40)):  # coin abattu
            t = c - q[k]
            a = math.atan2(t[1], t[0]) + g.normal(0, 0.35)
            E.append((X - q[k][0]) * math.cos(a) + (Y - q[k][1]) * math.sin(a) - (g.uniform(0.15, 0.4) * h if cale else g.uniform(18, 18 + 0.17 * min(w, h))))
        net = 0.5 if cale else g.uniform(0.45, 1.25)  # taille plus ou moins soignée
        d = moins(E, 3.0 if cale else g.uniform(3, 8)) + net * (2.2 * bord[W] + 0.25 * n2[W])
        # face : plans d'éclatement autour d'un léger bombé, parfois creuse
        U, V, bosse, F = (X - c[0]) / (w / 2), (Y - c[1]) / (h / 2), g.uniform(1.0, 2.5 if cale else 7.5), []
        for k in range(int(g.integers(5, 10))):
            px, py = g.uniform(-0.95, 0.95, 2)
            F.append(bosse * (1 - px * px - py * py) + (g.normal(0, 1.5) - 2 * bosse * px) * (U - px) + (g.normal(0, 1.5) - 2 * bosse * py) * (V - py) + g.normal(0, 0.5))
        face = (moins(F, 0.55) - bosse * 0.6) * (-0.7 if g.random() < 0.22 else 1)
        face = face + (g.uniform(-4.5, -1) if cale else g.normal(0, 2.2)) + g.normal(0, 1.3) * U + g.normal(0, 1.3) * V + g.uniform(0.5, 1.3) * ample[W] + 0.45 * n1[W] + 0.22 * n2[W]
        photo, fin = roche(g, B, w, h, X - c[0], Y - c[1], n3[W])
        photo = photo ** g.uniform(0.60, 0.88)
        photo = photo + (photo.mean(2, keepdims=True) - photo) * g.uniform(0.30, 0.60)  # une seule carrière : moins de couleurs que dans la photo
        face = face + np.clip(fin * 0.45, -3.5, 3.5)
        for k in range(int(g.integers(0, 4))):  # éclats : l'arête s'est détachée en biseau, sur quelques centimètres
            j, r, f = int(g.integers(4)), g.uniform(30, 110), g.random()
            p, u = q[j] * (1 - f) + q[(j + 1) % 4] * f, (q[(j + 1) % 4] - q[j]) / np.linalg.norm(q[(j + 1) % 4] - q[j])
            face = np.minimum(face, face.mean() - g.uniform(2, 7) + cotes[j] * g.uniform(0.22, 0.55) + np.maximum(np.abs((X - p[0]) * u[0] + (Y - p[1]) * u[1]) - r * 0.55, 0) * 0.5 + 0.6 * n1[W])
        r = np.clip(9 + 3.2 * n3[W], 5, 15) * (0.5 if cale else 1)  # arête cassée sur 5 à 15 mm
        hs = face - 0.85 * r * np.clip(1 - d / r, 0, 1) ** 2.4 - 2.6 * np.maximum(-d, 0)
        # teinte propre à la pierre : du gris au blond, quelques pierres rouillées, quelques-unes gris-bleu
        base = np.array((1.0, 0.920, 0.815)) * (1 + float(np.clip(g.normal(0, ecart), -0.12, 0.12)) + (g.normal(0, 1) - 0.7 * gris) * np.array((0.013, -0.006, -0.032)) + g.normal(0, 0.002, 3))
        if (t := g.random()) < rares:
            base = base * ((1.03, 0.965, 0.90) if t < 0.55 * rares else (0.93, 0.955, 0.98))
        k = hs > Hs[W]
        col[W] = np.where(k[..., None], s2l(np.clip(base * 0.66, 0, 1)) * photo, col[W])
        dist[W] = np.maximum(dist[W], np.where(k, d, -1e3))
        if not cale:
            niveau[W] = np.where((X > q[:, 0].min()) & (X < q[:, 0].max()) & (Y > q[:, 1].min()) & (Y < q[:, 1].max()), float(np.mean(face)), niveau[W])
        Hs[W] = np.maximum(Hs[W], hs)

    for i, q in enumerate(Q):
        pierre(i, q)
    # cales : là où le joint s'élargit, le maçon glisse un éclat plutôt que de tout remplir de mortier
    k = max(1, round(4 / pas))
    vide, j = np.pad(cv2.resize(np.maximum(-dist, 0), (m // k, n // k), interpolation=cv2.INTER_AREA), 30, mode="wrap" if tore else "constant"), len(Q)
    val = lambda x, y: float(vide[int(np.clip(y / (k * pas) + 30, 0, vide.shape[0] - 1)), int(np.clip(x / (k * pas) + 30, 0, vide.shape[1] - 1))])
    for a, b in np.argwhere(((vide == cv2.dilate(vide, np.ones((13, 13), "u1"))) & (vide > 12.8))[30:-30, 30:-30]):
        x, y, v, g = (b + 0.5) * k * pas, (a + 0.5) * k * pas, float(vide[a + 30, b + 30]), np.random.default_rng([graine, 7, j])
        L = {t: [next((e for e in range(4, 60, 4) if val(x + s * e * math.cos(t), y + s * e * math.sin(t)) < 0.62 * v), 60) for s in (-1, 1)] for t in np.arange(0, math.pi, math.pi / 12)}
        t = max(L, key=lambda t: sum(L[t]))  # dans le sens où le vide est le plus long
        e = max(7.0, v - g.uniform(2.5, 4.5))
        (l0, l1), u, c, f = np.maximum(e, 0.86 * np.array(L[t])), np.array([math.cos(t), math.sin(t)]) * (1 if t <= math.pi / 2 else -1), np.array([x, y]), g.uniform(0.55, 1.0, 4)
        o, j = np.array([-u[1], u[0]]) * e, j + 1
        pierre(j, np.array([c - u * l0 + o * f[0], c + u * l1 + o * f[1], c + u * l1 - o * f[2], c - u * l0 - o * f[3]]), True)
    # mortier de chaux : 4 à 10 mm en retrait des pierres voisines, serré à la brosse, il remonte un peu contre elles
    p = cv2.GaussianBlur(np.pad(cv2.resize(niveau, (m // k, n // k), interpolation=cv2.INTER_AREA), 40, mode="wrap" if tore else "edge"), (0, 0), 30 / (k * pas))[40:-40, 40:-40]
    M = cv2.resize(p, (m, n), interpolation=cv2.INTER_CUBIC) - np.clip(7.0 + 1.9 * N(120, 600, 1.6), 4, 10) - 1.6
    M += 2.6 * np.exp(-np.maximum(-dist, 0) / 5.0) - 0.9 * np.maximum(dist - 7, 0) + 0.6 * n1 + 0.35 * n2 + 0.28 * n4
    e, H = np.clip((Hs - M) / 0.8 + 0.5, 0, 1)[..., None], np.maximum(Hs, M)  # part de pierre, relief
    nu = float(np.percentile(H, 97))  # les pierres les plus saillantes au nu du mur : ce qui y est fixé ne s'y enfonce pas
    for x, y, w, h in prises:
        d = np.hypot(np.maximum(np.abs((np.arange(m) + 0.5) * pas - x) - w / 2, 0)[None], np.maximum(np.abs((np.arange(n) + 0.5) * pas - y) - h / 2, 0)[:, None])
        k_ = np.clip((22 + 3 * n1 - d) / 9, 0, 1).astype("f4")
        H, e = H * (1 - k_) + (nu - 0.8 + 0.35 * n1 + 0.3 * n2 + 0.2 * n4) * k_, e * (1 - np.clip(3 * k_, 0, 1))[..., None]
    grain = np.clip(N(1.6, 5, 0.2), -2.5, 2.5)
    ton = 1 + 0.045 * N(150, 900, 1.8) + 0.03 * n3 + 0.025 * n1 + 0.055 * grain + 0.03 * n4  # chaux et sable du pays
    mortier = s2l(np.array((0.835, 0.790, 0.705)) * (1 - 0.05 * gris)) * ton[..., None] ** 1.6 * (1 + np.array((0.010, 0, -0.016)) * N(30, 200, 1.0)[..., None])
    if gris:
        mortier = mortier * (1 - 0.24 * gris * np.clip(0.4 + 0.8 * N(60, 500, 1.6), 0, 1))[..., None]  # mousse sèche et suie
    voile = np.clip(0.34 * np.exp(-np.maximum(dist, 0) / 9.0) * np.clip(0.75 + 0.6 * n3, 0, 1.4), 0, 0.5)[..., None]  # laitance restée sur le bord des pierres
    C = (col * (1 - voile) + mortier * 0.92 * voile) * (1 + 0.05 * n4 + 0.035 * n2 + 0.06 * grain)[..., None] * e + mortier * (1 - e)
    creux = np.clip(1 - 0.030 * np.maximum(cv2.GaussianBlur(H, (0, 0), 6 / pas) - H, 0) - 0.010 * np.maximum(cv2.GaussianBlur(H, (0, 0), 18 / pas) - H, 0), 0.70, 1)  # poussière et ombre au fond des joints
    C *= creux[..., None]
    for _ in range(5):
        C = np.clip(C * (np.array(moyenne) / C.reshape(-1, 3).mean(0)), 0, 0.95)
    print(f"{len(Q)} pierres, {j - len(Q)} cales, mortier {1 - float(e.mean()):.0%}, relief {np.percentile(H, 97) - np.percentile(H, 3):.0f} mm, couleur moyenne", C.reshape(-1, 3).mean(0).round(3), flush=True)
    return C, H - nu


def ecrit(nom: str, C: np.ndarray, H: np.ndarray, pas: float, tore: bool, fin: float) -> None:
    d = f"{ICI}/projet_{nom}"
    os.makedirs(d, exist_ok=True)
    Image.fromarray((l2s(C) * 255 + 0.5).astype("u1")).save(d + "/Diffuse.jpg", quality=89)
    q = np.pad(H, 1, mode="wrap" if tore else "edge")
    v = np.stack([(q[1:-1, :-2] - q[1:-1, 2:]) / (2 * pas), (q[2:, 1:-1] - q[:-2, 1:-1]) / (2 * pas), np.ones_like(H)], -1)  # convention OpenGL : vert vers le haut de l'image
    Image.fromarray(((v / np.linalg.norm(v, axis=-1, keepdims=True) * 0.5 + 0.5) * 255 + 0.5).astype("u1")).save(d + "/nor_gl.jpg", quality=89)
    if fin:  # carte de hauteur à la finesse du maillage, au dixième de mm : bien plus légère
        e = max(1.0, fin / pas)
        r = cv2.resize(H, (round(H.shape[1] / e), round(H.shape[0] / e)), interpolation=cv2.INTER_AREA)
        cv2.imwrite(d + "/relief.png", ((r.clip(-19, 20) + 20) * 10).round().astype("u2") * 100, [cv2.IMWRITE_PNG_COMPRESSION, 9])


if __name__ == "__main__":
    cv2.setNumThreads(2)
    essai = [float(f) for f in sys.argv[1:] if f[0].isdigit()]
    for f in [f for f in sys.argv[1:] if not f[0].isdigit()] or JEUX:
        t0, (g_, l_, h_, p_, fin_, tore_, k_) = time.time(), JEUX[f]
        p_ = essai[0] if essai else p_
        C_, H_ = mur(g_, l_, h_, p_, tore_, **k_)
        ecrit(f, C_, H_, p_, tore_, fin_)
        print(f, C_.shape[1], "x", C_.shape[0], "points,", round(time.time() - t0), "s", flush=True)
