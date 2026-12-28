"""Herbe en relief de la visite : où poser les touffes autour de la maison, et quelle lumière elles reçoivent. Appelé par web.py, sans Blender ; app.js dresse les brins.
Même semis que dans les images calculées (photos.py), en moins serré : une touffe par case de 20 cm, tirée au hasard dans sa case, là où rien ne la recouvre"""
import re

import cv2
import numpy as np
from PIL import Image

PAS, RAYON, MAILLE = 0.20, 17.0, 0.04  # côté d'une case, distance à la maison où l'herbe redevient une image, finesse du relevé des obstacles (m)
HAUT = 0.35  # rien ne doit couvrir le sol en dessous
CELLULE = 6.0  # les touffes sont rangées par carrés : l'application ne dessine que ceux qui sont dans le champ


def _coupe(z: np.ndarray, P: np.ndarray, x0: float, y0: float, garde) -> None:
    """dessine des triangles vus de dessus dans la grille z ; garde(ancien, nouveau) dit ce qui reste dans chaque case"""
    H, W = z.shape
    for t in P:
        q = np.round((t[:, :2] - (x0, y0)) / MAILLE).astype("i4")
        a, b = np.clip(q.min(0), 0, (W - 1, H - 1)), np.clip(q.max(0), 0, (W - 1, H - 1))
        m = np.zeros((b[1] - a[1] + 1, b[0] - a[0] + 1), "u1")
        cv2.fillConvexPoly(m, q - a, 1)
        v, u = np.nonzero(m)
        n = np.cross(t[1] - t[0], t[2] - t[0])
        h = np.full(len(u), t[:, 2].min()) if abs(n[2]) < 1e-3 * np.linalg.norm(n) else t[0, 2] - (n[0] * ((u + a[0]) * MAILLE + x0 - t[0, 0]) + n[1] * ((v + a[1]) * MAILLE + y0 - t[0, 1])) / n[2]
        z[v + a[1], u + a[0]] = garde(z[v + a[1], u + a[0]], np.clip(h, t[:, 2].min(), t[:, 2].max()), t[:, 2].max())


def touffes(G: dict, LUM: dict, carte: str) -> tuple:
    """(positions x, haut, -y ; pente, lumière, hauteur et tirage sur 8 octets ; par carré : nombre de touffes, puis 1 sur le terrain lointain, absent de la maquette), dans le repère de l'application"""
    loin = lambda p: np.hypot(np.maximum(np.abs(p[..., 0] - 5) - 5, 0), np.maximum(np.abs(p[..., 1] - 3.5) - 3.5, 0))
    x0, y0, x1, y1 = -RAYON - 1, -RAYON - 1, 11 + RAYON, 8 + RAYON
    T, L_, E, autres, murs = [], [], [], [], []
    voisins = {i for i, q in enumerate(G["noms"]) if re.fullmatch(r"ext-voisins?-\d", q)}
    im = np.asarray(Image.open(carte).convert("RGB"), "f4")[::-1] / 255
    im = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4) * 4  # lumière de la carte du dehors, soleil direct retiré
    for k, o in G["obj"].items():
        if k.endswith("N"):
            continue
        P = o["P"]
        if k[0] == "D" and k[1:] in G["dyns"]:
            P = P + np.array(G["dyns"][k[1:]]["pivot"])
        P = P[o["T"]]
        mt = np.array(o["mats"], object)[o["mi"][o["tp"]]]
        ici = (P[..., 0].max(1) > x0) & (P[..., 0].min(1) < x1) & (P[..., 1].max(1) > y0) & (P[..., 1].min(1) < y1)
        h = ici & (mt == "herbe") & (loin(P.mean(1)) < RAYON)
        if k in ("AX", "DX"):
            T.append(P[h])
            E.append(np.full(h.sum(), k == "DX"))
            if o["u1"] is not None:
                q = np.clip((o["u1"][o["T"][h]] * im.shape[0]).astype(int), 0, im.shape[0] - 1)
                L_.append(im[q[..., 1], q[..., 0]])
            else:
                L_.append(LUM[k][o["T"][h]])
        if k == "AX":
            ob = o["ob"][o["tp"]]
            murs += [q[q[:, 2] < q[:, 2].min() + 1.2] for q in (P[ob == i].reshape(-1, 3) for i in sorted(voisins & set(ob)))]
        autres.append(P[ici & (mt != "herbe") & (mt != "arbres") & (P[..., 2].min(1) < 6)])
    T, L_, E, autres = np.concatenate(T).astype(float), np.concatenate(L_), np.concatenate(E), np.concatenate(autres).astype(float)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    ok = n[:, 2] > 0.3
    T, L_, E, n = T[ok], L_[ok], E[ok], n[ok]
    # relevé du sol, puis de ce qui se trouve juste au-dessus
    forme = (int((y1 - y0) / MAILLE) + 1, int((x1 - x0) / MAILLE) + 1)
    sol = np.full(forme, -99.0, "f4")
    _coupe(sol, T, x0, y0, lambda a, b, _: np.maximum(a, b))
    couvre = np.zeros(forme, "f4")
    # triangles plus petits qu'une case : leur milieu suffit
    petit = np.ptp(autres[..., :2], axis=1).max(1) < MAILLE
    c, z0, z1 = autres[petit].mean(1), autres[petit][..., 2].min(1), autres[petit][..., 2].max(1)
    u, v = (np.clip(np.round((c[:, i] - o) / MAILLE).astype(int), 0, forme[1 - i] - 1) for i, o in ((0, x0), (1, y0)))
    k = (z1 > sol[v, u] - 0.02) & (z0 < sol[v, u] + HAUT)
    couvre[v[k], u[k]] = 1
    autres = autres[~petit]

    def bloque(P: np.ndarray) -> None:
        for t in P:
            q = np.round((t[:, :2] - (x0, y0)) / MAILLE).astype("i4")
            a, b = np.clip(q.min(0), 0, (forme[1] - 1, forme[0] - 1)), np.clip(q.max(0), 0, (forme[1] - 1, forme[0] - 1))
            s = sol[a[1] : b[1] + 1, a[0] : b[0] + 1]
            if t[:, 2].max() < s.min() - 0.02 and s.min() > -90 or t[:, 2].min() > s.max() + HAUT:
                continue
            m = np.zeros(s.shape, "u1")
            cv2.fillConvexPoly(m, q - a, 1)
            v, u = np.nonzero(m)
            r = np.cross(t[1] - t[0], t[2] - t[0])
            if abs(r[2]) < 1e-3 * max(np.linalg.norm(r), 1e-12):
                bas, haut = np.full(len(u), t[:, 2].min()), np.full(len(u), t[:, 2].max())
            else:
                bas = haut = np.clip(t[0, 2] - (r[0] * ((u + a[0]) * MAILLE + x0 - t[0, 0]) + r[1] * ((v + a[1]) * MAILLE + y0 - t[0, 1])) / r[2], t[:, 2].min(), t[:, 2].max())
            g = s[v, u]
            k = (haut > g - 0.02) & (bas < g + HAUT)
            couvre[v[k] + a[1], u[k] + a[0]] = 1

    bloque(autres)
    for q in murs:  # maisons voisines : rien au-dedans
        b = np.round((q[:, :2] - (x0, y0)) / MAILLE).astype("i4")
        cv2.fillConvexPoly(couvre, cv2.convexHull(b), 1)
    couvre = cv2.dilate(couvre, np.ones((3, 3), "u1"))
    # semis : un point par case, le même tirage pour tous les triangles d'une case
    X, I, C = [], [], []
    for i, t in enumerate(T):
        a, b = np.floor(t[:, :2].min(0) / PAS).astype(int), np.ceil(t[:, :2].max(0) / PAS).astype(int)
        u, v = (q.ravel() for q in np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1])))
        r = np.stack([np.modf(np.abs(np.sin(u * p + v * q + c) * 43758.5453))[0] for p, q, c in ((12.9898, 78.233, 0), (39.346, 11.135, 1), (73.156, 52.235, 2))])
        x, y = (u + r[0]) * PAS, (v + r[1]) * PAS
        (ax, ay), (bx, by), (cx, cy) = t[:, :2]
        D = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(D) < 1e-9 or not len(x):
            continue
        k, l = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / D, ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / D
        q = np.c_[x, y]
        ok = (k >= 0) & (l >= 0) & (k + l <= 1) & (r[2] < np.interp(loin(q), [8, RAYON], [1.0, 0.15]))
        w = np.c_[k, l, 1 - k - l][ok]
        X.append(w @ t), I.append(np.full(ok.sum(), i)), C.append(w @ L_[i])
    X, I, C = np.concatenate(X), np.concatenate(I), np.concatenate(C)
    ok = loin(X) < RAYON
    X, I, C = X[ok], I[ok], C[ok]
    g = ((X[:, :2] - (x0, y0)) / MAILLE).astype(int)
    ok = (couvre[g[:, 1], g[:, 0]] == 0) & (np.abs(sol[g[:, 1], g[:, 0]] - X[:, 2]) < 0.15)
    X, I, C = X[ok], I[ok], C[ok]
    r = np.random.default_rng(1798)
    taille = (0.10 + 0.16 * r.random(len(X)) ** 2 + 0.05 * np.sin(X[:, 0] * 2.1) * np.sin(X[:, 1] * 1.7)).clip(0.05, 0.31) * np.interp(loin(X), [10, RAYON], [1.0, 0.6])
    # aucun brin ne traverse une paroi mince, comme la tôle de l'appentis : pas de touffe à portée d'une pièce
    R = np.array([q[2:6] for q in G["ROOMS"] if not q[6]], float)
    ecart = np.hypot(*(np.maximum(np.maximum(R[:, i] - X[:, i, None], X[:, i, None] - R[:, i + 2]), 0) for i in (0, 1))).min(1)
    ok = ecart > 0.155 + 1.4 * taille  # le plus long brin, le plus penché (app.js)
    X, I, C, taille = X[ok], I[ok], C[ok], taille[ok]
    c = np.c_[np.floor(X[:, :2] / CELLULE).astype(int), E[I]]
    o = np.lexsort(c.T)
    X, I, C, taille, c = X[o], I[o], C[o], taille[o], c[o]
    debut = np.r_[0, np.nonzero(np.any(np.diff(c, axis=0), 1))[0] + 1]
    nb = np.c_[np.diff(np.r_[debut, len(c)]), c[debut, 2]]
    octets = np.c_[np.round(n[I][:, 0] * 127 + 128), np.round(-n[I][:, 1] * 127 + 128), np.sqrt(np.clip(C / 4, 0, 1)) * 255 + 0.5, taille * 800, r.integers(0, 256, (len(X), 2))].clip(0, 255).astype("u1")
    return np.c_[X[:, 0], X[:, 2], -X[:, 1]].astype("f4"), octets, nb.tolist()


if __name__ == "__main__":
    import time

    from sortie import RACINE, lire_geometrie, lire_lumiere

    G = lire_geometrie()
    t0 = time.time()
    P, B, nb = touffes(G, lire_lumiere(G), RACINE + "/core/lighting/LX.webp")
    print(len(P), "touffes,", len(nb), "carrés,", round(time.time() - t0, 1), "s ; lumière médiane", (np.median(B[:, 2:5], 0) / 255) ** 2 * 4)
    np.savez(RACINE + "/.cache/herbe-essai.npz", P=P, B=B, nb=nb)
