"""Bois du projet, dessinés pièce par pièce comme ils sortent de l'arbre, sans source extérieure :
- parquet : 32 lames de chêne de 20 cm, longues de 1,20 à 2 m, chanfrein et joint compris (3,2 m de motif) ;
- chene   : placage de chêne de fil, 16 feuilles de 13 à 17 cm (2,4 m de motif, fil vertical) ;
- lambris : 26 lames d'épicéa de 11,5 cm, longues de 3 m, rainure en V comprise (3 m de motif).
Usage : python assets/textures/genere_bois.py [parquet] [chene] [lambris] [1024]   (toutes par défaut, trois à quatre minutes ; un nombre : essai plus petit)

Une lame est une coupe dans un tronc : ses veines sont les cernes, donc la distance au cœur de l'arbre. Au-dessus du cœur elles dessinent des flammes, de côté
des lignes ; un nœud les écarte. Couleurs moyennes de laminate_floor_02, oak_veneer_01 et hinoki_planks, que ces images remplacent : la lumière déjà calculée
reste juste. lames.json donne la place de chaque pièce dans l'image : poly (core/model/lib.py) pose les sols et les plafonds lame par lame.
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import fft

R = os.path.dirname(os.path.abspath(__file__)) + "/"
MOY = dict(parquet=(0.3310, 0.2195, 0.1272), chene=(0.3596, 0.2115, 0.0984), lambris=(0.3204, 0.1862, 0.0868))  # couleurs linéaires moyennes des trois photos
FONCE, NUANCE = np.array((0.86, 1.0, 1.14), "f4"), np.array((-0.69, -0.20, 0.70), "f4")  # deux axes mesurés sur ces photos : du clair au foncé, de l'orangé au gris


# ---------------------------------------------------------------- outils
def champ(rng: np.random.Generator, n: tuple, ly: float, lx: float) -> np.ndarray:
    """bruit lissé, raccordable, d'écart type 1 ; ly, lx : étendue d'une tache en points, en travers et le long du fil"""
    m, r = [], []
    for k, s in zip(n, (ly, lx)):
        m.append(max(8, round(k / max(1, s / 2.5))) if s > 5 and k > 8 else k)
        r.append(k / m[-1])
    q = (np.fft.fftfreq(m[0])[:, None] * ly / r[0]) ** 2 + (np.fft.rfftfreq(m[1])[None] * lx / r[1]) ** 2
    F = fft.rfft2(rng.standard_normal(m).astype("f4")) * np.exp(-2 * np.pi**2 * q).astype("f4")
    F[0, 0] = 0
    z = fft.irfft2(F, m).astype("f4")
    if tuple(m) != tuple(n):  # taches larges : calculées en petit, puis agrandies
        z = np.pad(z, 3, mode="wrap")
        z = np.asarray(Image.fromarray(z).resize((n[1], n[0]), Image.BICUBIC, box=(3, 3, 3 + m[1], 3 + m[0])))
    return z / z.std()


def pas(x: np.ndarray, a: float, b: float) -> np.ndarray:
    """de 0 en a à 1 en b, sans angle"""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def cernes(rng: np.random.Generator, r: np.ndarray, moy: float, ecart: float) -> tuple:
    """position dans le cerne (0 au printemps, 1 à la fin de l'été) à la distance r du cœur, en mm, et force de ce cerne ; les années ne se valent pas"""
    n = int(np.ptp(r) / moy * 1.8) + 8
    e = rng.normal(0, 1, n)
    for i in range(1, n):
        e[i] = 0.55 * e[i - 1] + 0.83 * e[i]  # les bonnes années se suivent
    b = float(r.min()) - moy + np.r_[0, np.cumsum(moy * np.exp(ecart * e - ecart**2 / 2))]
    i = np.clip(np.searchsorted(b, r.ravel(), side="right") - 1, 0, n - 1).reshape(r.shape)
    return ((r - b[i]) / (b[i + 1] - b[i])).astype("f4"), np.clip(rng.normal(1, ecart, n), 0.3, 1.9)[i].astype("f4")


class Piece:
    """une pièce de bois à plat : L le long du fil, l en travers, en mm ; pz, py : mm par point"""

    def __init__(s, rng: np.random.Generator, L: float, l: float, pz: float, py: float) -> None:
        s.rng, s.L, s.l, s.pz, s.py = rng, L, l, pz, py
        s.n = (round(l / py), round(L / pz))
        s.y = ((np.arange(s.n[0]) + 0.5) * py - l / 2)[:, None].astype("f4")
        s.z = ((np.arange(s.n[1]) + 0.5) * pz)[None].astype("f4")

    def b(s, ly: float, lz: float, force: float = 1.0) -> np.ndarray:
        return champ(s.rng, s.n, ly / s.py, lz / s.pz) * force

    def ligne(s, lz: float, force: float = 1.0) -> np.ndarray:
        """bruit qui ne varie que le long du fil"""
        return champ(s.rng, (1, s.n[1]), 1e-3, lz / s.pz) * force

    def coeur(s, d: float, y0: float, pente: float, onde: float) -> np.ndarray:
        """distance au cœur de l'arbre, qui passe à la profondeur d et de côté en y0 ; pente : le tronc s'amincit, la lame n'est pas dans l'axe"""
        X, Y = s.y - y0 - s.ligne(500, onde), d + pente * (s.z - s.L / 2) + s.ligne(240, onde * 0.55)
        return np.sqrt(X * X + Y * Y)

    def autour(s, q: tuple, ky: float, kz: float) -> tuple:
        """morceau de la pièce autour du nœud q, sur ky et kz rayons : (tranches, morceau)"""
        a, b = np.searchsorted(s.y[:, 0], (q[0] - ky * q[2], q[0] + ky * q[2])), np.searchsorted(s.z[0], (q[1] - kz * q[2], q[1] + kz * q[2]))
        p, S = object.__new__(Piece), (slice(*a), slice(*b))
        p.__dict__.update(s.__dict__, y=s.y[S[0]], z=s.z[:, S[1]], n=(int(a[1] - a[0]), int(b[1] - b[0])))
        return S, p

    def oval(s, q: tuple, ky: float = 1.0, kz: float = 1.0, p: float = 1.0) -> np.ndarray:
        """distance au centre du nœud q = (y, z, rayon, allongement, biais), en rayons"""
        y, z, a, e, b = q
        return np.sqrt((((s.y - y) - b * p * (s.z - z)) / (a * ky)) ** 2 + ((s.z - z) / (a * e * kz)) ** 2)


def peint(D: np.ndarray, T: np.ndarray, axe: np.ndarray = FONCE) -> np.ndarray:
    """couleur linéaire, à un facteur près : D assombrit comme le fait une teinte dans le bois, T grise ou réchauffe"""
    return np.exp(-D[..., None] * axe + T[..., None] * NUANCE)


def bords(p: Piece, long: tuple, bout: tuple) -> tuple:
    """chanfreins : (assombrissement, creux en mm). long, bout : (demi-joint, largeur du chanfrein, profondeur) en mm, au bord des rives et aux deux bouts"""
    f, h = np.ones(p.n, "f4"), np.zeros(p.n, "f4")
    for e, (j, c, prof) in ((p.l / 2 - np.abs(p.y), long), (np.minimum(p.z, p.L - p.z), bout)):
        e = np.broadcast_to(e, p.n)
        q = np.clip((e - j) / c, 0, 1)
        f = np.minimum(f, np.where(e < j, 0.10, 0.52 + 0.48 * pas(q, 0.0, 1.0)))
        h = np.minimum(h, np.where(e < j, -prof * 1.3, -prof * (1 - q)))
    return f, h


def moyenne(a: np.ndarray, h: int, w: int) -> np.ndarray:
    """réduction par la moyenne des surfaces"""
    if a.ndim == 3:
        return np.stack([moyenne(a[..., i], h, w) for i in range(a.shape[2])], 2)
    return np.asarray(Image.fromarray(np.ascontiguousarray(a).astype("f4")).resize((w, h), Image.BOX))


def ecrit(nom: str, c: np.ndarray, h: np.ndarray, r: np.ndarray, taille: float, lames: dict) -> None:
    """couleur linéaire, relief en mm (normales OpenGL), rugosité ; taille du motif en m"""
    d, mo = R + "projet_" + nom, np.array(MOY[nom], "f4")
    os.makedirs(d, exist_ok=True)
    moy = lambda: np.array([np.clip(c[..., i], 0, 1).mean(dtype="f8") for i in range(3)])  # noqa: E731  (en simple précision, la somme de 16 millions de points dérive de 5 %)
    c *= (mo / c.mean((0, 1), dtype="f8")).astype("f4")
    for _ in range(3):  # la moyenne se compte sur l'image enregistrée, valeurs bornées comprises
        c *= (mo / moy()).astype("f4")
    s = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    Image.fromarray((np.clip(s, 0, 1) * 255 + 0.5).astype("u1")).save(d + "/Diffuse.jpg", quality=91)
    k = taille * 1000 / len(h)
    v = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * k), (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * k), np.ones_like(h)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    Image.fromarray(((v * 0.5 + 0.5) * 255 + 0.5).astype("u1")).save(d + "/nor_gl.jpg", quality=90)
    Image.fromarray((np.clip(r, 0, 1) * 255 + 0.5).astype("u1")).resize((len(r) // 2,) * 2, Image.BOX).save(d + "/Rough.jpg", quality=82)
    with open(d + "/lames.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(lames, f, separators=(",", ":"))
    y = c @ np.array((0.2126, 0.7152, 0.0722), "f4")
    print(nom, c.shape[:2], "écart type de clarté", round(float(y.std() / y.mean()), 3), {f: os.path.getsize(f"{d}/{f}.jpg") >> 10 for f in ("Diffuse", "nor_gl", "Rough")}, "Ko", flush=True)


# ---------------------------------------------------------------- chêne
def chene_massif(p: Piece, sorte: str, noeuds: int) -> tuple:
    """lame de chêne : (assombrissement, nuance, creux en mm). sorte : dosse (flammes), faux (lignes en biais) ou quartier (lignes serrées)"""
    g = p.rng
    signe = lambda: g.choice((-1, 1))  # noqa: E731
    d, y0, pe = dict(dosse=(g.uniform(35, 130), g.normal(0, 32), signe() * g.uniform(0.008, 0.028)), faux=(g.uniform(40, 120), signe() * g.uniform(90, 190), signe() * g.uniform(0, 0.018)),
                     quartier=(g.uniform(0, 18), signe() * g.uniform(130, 300), g.uniform(-0.006, 0.006)))[sorte]
    r = p.coeur(d, y0, pe, g.uniform(3, 9)) + p.b(24, 150, g.uniform(1.0, 2.2)) + p.b(5, 30, 0.42) + p.b(1.2, 7, 0.13)
    N = []
    for _ in range(noeuds):
        a = float(np.clip(g.lognormal(1.85, 0.5), 2.2, 16))
        N.append((g.uniform(-p.l / 2 + a + 2, p.l / 2 - a - 2), g.uniform(60, p.L - 60), a, g.uniform(1.2, 2.0), g.uniform(-0.25, 0.25)))
    for q in N:
        S, m = p.autour(q, 8, 16)
        r[S] += signe() * q[2] * g.uniform(1.1, 1.9) * np.exp(-0.5 * m.oval(q, 1.9, 2.2, 0.3) ** 2)
    t, c = cernes(g, r, g.uniform(1.8, 3.2), 0.32)
    E = (1 - pas(t, 0.10, 0.66)) * pas(t, -0.02, 0.06) * c  # bois de printemps, poreux
    q = np.clip(0.24 + 0.60 * E, 0, 1.05)
    pores = pas(p.b(0.17, 3.2), 2.1 - 1.75 * q, 3.0 - 1.75 * q)  # tirets sombres, serrés dans le bois de printemps
    D = 0.155 * E + 0.34 * pores + 0.055 * t * c + p.b(0.42, 5.5, 0.046) + p.b(0.55, 22, 0.036) + p.b(1.7, 95, 0.030) + p.b(8, 170, 0.034) + p.b(34, 380, 0.046)
    T = p.b(20, 260, 0.022) + p.b(3, 120, 0.022) + 0.030 * E + 0.02 * pores
    h = -0.035 * pores - 0.022 * E
    if g.random() < 0.3:  # traînée minérale
        m = np.exp(-0.5 * ((p.y - g.uniform(-0.45, 0.45) * p.l - p.ligne(200, 2)) / g.uniform(1.5, 4)) ** 2 - 0.5 * ((p.z - g.uniform(0, p.L)) / g.uniform(60, 200)) ** 2) * (1 + p.b(0.8, 30, 0.6))
        D, T = D + 0.16 * m, T + 0.05 * m
    for k in N:
        S, m = p.autour(k, 9, 26)
        flou = m.b(3.2, 5, 0.17) + m.b(1.0, 1.6, 0.07)
        q = m.oval(k) + flou
        plein, cote = 1 - pas(q, 0.45, 1.22), (m.y - k[0]) - k[4] * (m.z - k[1])
        fente = np.exp(-0.5 * ((cote + m.b(1.5, 4, 0.5)) / (0.04 * k[2] + 0.2)) ** 2) * (1 - pas(q, 0.35, 0.85))
        coeur = 0.92 - 0.34 * np.clip(q, 0, 1.2) + m.b(0.7, 1.6, 0.09) + m.b(2.2, 2.6, 0.10) + 0.45 * fente
        aile = np.exp(-np.maximum(m.oval(k, 1.4, 3.2, 0.4) + 0.5 * flou - 0.40, 0) / 0.55) * (1 - plein)  # le bois fonce le long du fil, de part et d'autre
        D[S] = D[S] * (1 - 0.75 * plein) + plein * coeur + 0.27 * aile * (1 + m.b(1.0, 22, 0.35))
        T[S] += 0.012 * aile - 0.045 * plein
        h[S] -= 0.05 * plein * (0.4 + fente)
    return D, T, h


def parquet(N: int = 4096) -> None:
    """16 rangs de deux lames ; tout seul, le motif se raccorde et ses aboutages sont décalés de 30 cm au moins"""
    g, S, E = np.random.default_rng(1798), 3.2, 16
    H, mm = N // E, S * 1000 / N
    c, h, r, avant, lames = np.empty((N, N, 3), "f4"), np.empty((N, N), "f4"), np.empty((N, N), "f4"), (), []
    sortes = list(g.permutation(["dosse"] * 14 + ["faux"] * 11 + ["quartier"] * 7))
    loin = lambda a, b: abs((a - b + S / 2) % S - S / 2)  # noqa: E731
    for k in range(E):
        for _ in range(500):
            a = g.uniform(0, S)
            J = (a, (a + g.uniform(1.2, 2.0)) % S)
            if all(loin(u, v) > 0.32 for u in J for v in avant) and (k < E - 1 or all(loin(u, v) > 0.32 for u in J for v in premier)):  # noqa: F821
                break
        avant = J
        if k == 0:
            premier = J  # noqa: F841
        x = [round(q / S * N) for q in J]
        for x0, x1 in ((x[0], x[1]), (x[1], x[0])):
            n = (x1 - x0) % N
            p = Piece(g, n * mm, S * 1000 / E, mm, mm / 2)
            D, T, z = chene_massif(p, sortes.pop(), int(g.choice((0, 1, 2, 3), p=(0.48, 0.29, 0.16, 0.07))))
            D, T = D * g.uniform(0.80, 1.12) + np.clip(g.normal(0, 0.045), -0.08, 0.08), T + g.normal(0, 0.016)  # d'une lame à l'autre : clarté à 5 % près, contraste, nuance
            f, b = bords(p, (0.22, 1.35, 0.62), (0.25, 1.35, 0.62))
            i = (np.arange(n) + x0) % N
            c[k * H : (k + 1) * H, i] = moyenne(peint(D, T) * f[..., None], H, n)
            h[k * H : (k + 1) * H, i] = moyenne(z + b, H, n)
            r[k * H : (k + 1) * H, i] = moyenne(0.42 + g.normal(0, 0.05) + 0.10 * D + 0.25 * (1 - f), H, n)
            lames.append([E - 1 - k, round(x0 * S / N, 5), round(n * S / N, 5)])  # rang compté depuis le bas, comme les coordonnées de texture
    ecrit("parquet", c, h, r, S, dict(rang=S / E, lames=lames))


def chene(N: int = 3072) -> None:
    """placage de fil : chaque feuille est tranchée sur quartier dans la même bille ; à peine une nuance entre elles"""
    g, S = np.random.default_rng(11), 2.4
    mm, x, feuilles = S * 1000 / N, 0, []
    l = g.uniform(130, 170, 16)
    X = np.round(np.r_[0, np.cumsum(l / l.sum())] * N).astype(int)
    c, h, r = np.empty((N, N, 3), "f4"), np.empty((N, N), "f4"), np.empty((N, N), "f4")
    for x0, x1 in zip(X, X[1:]):
        p = Piece(g, S * 1000, (x1 - x0) * mm, mm, mm / 2)
        cote = g.choice((-1, 1))
        q = p.coeur(g.uniform(20, 70), cote * g.uniform(150, 260), 0.0, g.uniform(3, 7)) + p.b(30, 300, g.uniform(0.5, 1.1)) + p.b(6, 60, 0.22) + p.b(1.2, 14, 0.09)
        t, k = cernes(g, q, g.uniform(1.7, 2.5), 0.30)
        E = (1 - pas(t, 0.10, 0.66)) * pas(t, -0.02, 0.06) * k
        d = np.clip(0.22 + 0.55 * E, 0, 1)
        pores = pas(p.b(0.17, 4.2), 2.1 - 1.75 * d, 3.0 - 1.75 * d)
        maille = pas(p.b(3.2, 1.3) + 0.5 * p.b(14, 40), 2.1, 3.0)  # rayons du bois, coupés à plat : petits éclats clairs en travers du fil
        D = 0.130 * E + 0.27 * pores + 0.045 * t * k + p.b(0.42, 7, 0.032) + p.b(0.6, 40, 0.030) + p.b(1.8, 160, 0.030) + p.b(6, 420, 0.036) + p.b(24, 700, 0.026) - 0.055 * maille
        T = p.b(12, 500, 0.016) + p.b(3, 200, 0.014) + 0.020 * E + g.normal(0, 0.007) + 0.015 * pores
        D = D + np.clip(g.normal(0, 0.022), -0.04, 0.04)
        c[x0:x1] = moyenne(peint(D, T, np.array((0.80, 1.0, 1.24), "f4")), x1 - x0, N)
        h[x0:x1] = moyenne(-0.030 * pores - 0.014 * E, x1 - x0, N)
        r[x0:x1] = moyenne(0.50 + 0.25 * D - 0.10 * maille, x1 - x0, N)
        feuilles.append([round(x0 * S / N, 5), round((x1 - x0) * S / N, 5)])
    ecrit("chene", np.ascontiguousarray(c.transpose(1, 0, 2)), np.ascontiguousarray(h.T), np.ascontiguousarray(r.T), S, dict(feuilles=feuilles))


# ---------------------------------------------------------------- épicéa
def epicea(p: Piece) -> tuple:
    """lame de lambris : bois clair et uni, une ligne rousse à la fin de chaque été, des nœuds par couronnes tous les 25 à 60 cm"""
    g = p.rng
    signe = lambda: g.choice((-1, 1))  # noqa: E731
    d, y0 = g.uniform(8, 95), g.normal(0, 38)
    r = p.coeur(d, y0, signe() * g.uniform(0.004, 0.020), g.uniform(2, 6)) + p.b(20, 190, g.uniform(0.8, 1.8)) + p.b(5, 40, 0.32) + p.b(1.4, 10, 0.09)
    N, z = [], g.uniform(30, 380)
    while z < p.L - 30:
        for _ in range(g.choice((1, 2, 3), p=(0.50, 0.33, 0.17))):
            a = float(np.clip(g.lognormal(1.85, 0.42), 2.6, 15))
            q = [g.uniform(-p.l / 2 + 4, p.l / 2 - 4), z + g.normal(0, 16), a, g.uniform(1.0, 1.55), g.uniform(-0.2, 0.2), g.random() < 0.28, 1.0]
            if d < 38 and g.random() < 0.45:  # coupé en long, près du cœur : ovale étroit en travers de la lame
                q[2], q[3], q[4] = a * g.uniform(1.6, 2.6), g.uniform(0.28, 0.42), g.uniform(-0.5, 0.5)
            N.append(q)
        z += g.uniform(240, 620)
    for _ in range(g.integers(1, 6)):
        N.append([g.uniform(-p.l / 2 + 4, p.l / 2 - 4), g.uniform(10, p.L - 10), g.uniform(1.0, 2.4), g.uniform(1.0, 1.5), 0.0, g.random() < 0.6, 0.7])
    for q in N:
        S, m = p.autour(q, 7, 12)
        r[S] += signe() * min(q[2], 14) * g.uniform(0.7, 1.3) * np.exp(-0.5 * m.oval(q[:5], 1.7, 2.4 / max(q[3], 0.6), 0.3) ** 2)
    t, c = cernes(g, r, g.uniform(1.9, 4.2), 0.30)
    ete = (0.30 * pas(t, 0.25, 0.85) + 0.70 * pas(t, 0.70, 0.94)) * (1 - pas(t, 0.975, 1.03)) * c
    D = g.uniform(0.17, 0.30) * ete + p.b(0.45, 9, 0.020) + p.b(0.7, 60, 0.020) + p.b(2.2, 190, 0.026) + p.b(9, 330, 0.034) + p.b(36, 520, 0.050)
    T = -0.050 * ete + p.b(16, 300, 0.018)
    h = 0.030 * ete
    if g.random() < 0.35:  # poche ou traînée de résine
        m = np.exp(-0.5 * ((p.y - g.uniform(-0.4, 0.4) * p.l - p.ligne(150, 1.5)) / g.uniform(0.8, 2.2)) ** 2 - 0.5 * ((p.z - g.uniform(0, p.L)) / g.uniform(40, 160)) ** 2) * (1 + p.b(0.8, 20, 0.5))
        D, T = D + 0.30 * m, T - 0.06 * m
    for k in N:
        S, m = p.autour(k, 8, 20)
        flou = m.b(3.6, 4.2, 0.085) + m.b(1.1, 1.3, 0.030)
        q, mort = m.oval(k[:5]) + flou, k[5]
        plein = 1 - pas(q, 0.72, 1.16)
        angle = np.arctan2((m.z - k[1]) / k[3], m.y - k[0]) + m.b(4, 5, 0.25)
        fentes = np.zeros(m.n, "f4")
        for a0 in g.uniform(-3.1, 3.1, g.integers(1, 4)) if k[2] > 3.5 else ():  # gerces, du cœur vers le bord
            fentes += np.exp(-0.5 * (np.sin((angle - a0) / 2) * np.clip(q, 0.05, 1) * k[2] / 0.32) ** 2) * (np.cos((angle - a0) / 2) > 0)
        fentes = np.clip(fentes, 0, 1) * (1 - pas(q, 0.45, 0.85))
        coeur = (0.80 if mort else 0.54) + 0.09 * np.sin(q * k[2] * 1.7 + 14 * flou) + m.b(1.6, 1.8, 0.08) + 0.36 * (1 - np.clip(q, 0, 1)) + 0.70 * fentes
        bord = (0.85 if mort else 0.34) * np.exp(-(((q - 0.98) / (0.11 if mort else 0.17)) ** 2))  # nœud mort : cerclé de noir
        aile = np.exp(-np.maximum(m.oval(k[:5], 1.35, 2.6 / max(k[3], 0.7), 0.4) + 0.6 * flou - 0.45, 0) / 0.50) * (1 - plein)
        D[S] = D[S] * (1 - 0.85 * plein) + k[6] * (plein * coeur + bord + 0.22 * aile * (1 + m.b(0.9, 16, 0.35)))
        T[S] -= 0.060 * aile + 0.075 * plein
        h[S] -= 0.06 * fentes
    return D, T, h


def lambris(N: int = 4096) -> None:
    """une lame de 3 m par rang ; deux lames voisines dans l'image ne viennent pas du même arbre"""
    g, S, E = np.random.default_rng(1480), 3.0, 26
    mm = S * 1000 / N
    X = np.round(np.arange(E + 1) * N / E).astype(int)
    c, h, r, lames = np.empty((N, N, 3), "f4"), np.empty((N, N), "f4"), np.empty((N, N), "f4"), []
    for k, (y0, y1) in enumerate(zip(X, X[1:])):
        p, x0 = Piece(g, S * 1000, (y1 - y0) * mm, mm, mm / 2), int(g.integers(N))
        D, T, z = epicea(p)
        D, T = D * g.uniform(0.85, 1.15) + np.clip(g.normal(0, 0.038), -0.07, 0.07), T + g.normal(0, 0.014)
        f, b = bords(p, (0.55, 2.5, 1.9), (0.22, 0.7, 0.35))
        i = (np.arange(N) + x0) % N
        c[y0:y1, i] = moyenne(peint(D, T, np.array((0.79, 1.0, 1.20), "f4")) * f[..., None], y1 - y0, N)
        h[y0:y1, i] = moyenne(z + b, y1 - y0, N)
        r[y0:y1, i] = moyenne(0.66 + g.normal(0, 0.03) + 0.10 * D, y1 - y0, N)
        lames.append([E - 1 - k, round(x0 * S / N, 5), S])
    ecrit("lambris", c, h, r, S, dict(rang=S / E, lames=lames))


if __name__ == "__main__":
    taille = [int(f) for f in sys.argv[1:] if f.isdigit()]
    for f in [f for f in sys.argv[1:] if not f.isdigit()] or ("parquet", "chene", "lambris"):
        globals()[f](*taille[:1])
