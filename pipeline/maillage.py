"""Géométrie de l'application : un fichier compressé par étage. Écrit par web.py, lu par app.js (ouvre), relu et comparé au modèle par tests/test_maillage.py.

Un nombre à virgule de 32 bits ne se compresse presque pas. Ici, chaque lot (un étage, une matière) est une suite de colonnes d'entiers : positions au
huitième de millimètre, normales, coordonnées d'image, coordonnées dans la carte de lumière, lumière, puis triangles. Les sommets sont rangés dans l'ordre où
les triangles les emploient ; chaque valeur est notée par son écart avec la précédente, presque toujours petit, et les octets sont regroupés par poids. Les
43,5 Mo de la version 2.3.1 n'en font plus que 7, que le navigateur ouvre seul (DecompressionStream), sans rien changer à ce qu'il envoie à la carte graphique."""
import re
import zlib

import numpy as np

PAS_P, PAS_U = 8192, 16384  # positions par mètre (écart d'au plus 0,061 mm), coordonnées d'image par motif (1/32 de texel au plus pour une image de 1 024 points)


# classe d'affichage de chaque objet : '' gros oeuvre et menuiseries, 'm' mobilier et équipements,
# 's' matériel de ski, 'r' coin du bois et rangements du fond de l'atelier : retirés par les autres usages (building.json, local_evolutif, retire et fond),
# 'v' environs, au-delà de la maquette : seulement en marchant
MEUBLES = {"mobilier", "electromenager", "sanitaire", "equipement", "decoration", "eclairage", "vehicule", "revetement"}
SKIS = {"rdc-ratelier-skis", "rdc-seche-chaussures"}


def classes(noms: list, fiches: dict, fond: set) -> np.ndarray:
    c = []
    for n in noms:
        k, b = fiches[n]["categorie"], n.split("--")[0]
        v = re.fullmatch(r"ext-(?:neige-)?voisins?-(?:-toit-)?(\d)", n)  # maisons voisines : une classe chacune, pour écarter celle qui masque la maquette
        c.append("v" + v[1] if v else "v" if "environs" in b else "" if k not in MEUBLES else "s" if b in SKIS else "r" if b in fond else "m")
    return np.array(c, object)


def etage(nom: str, dyns: dict) -> str:
    """étage d'un tableau de la géométrie : AG à AN, faces planes ; DG à DN, formes denses ; D suivi du nom d'une porte"""
    return nom[1:] if nom[0] == "A" else dyns[nom[1:]]["zone"] if nom[1:] in dyns else nom[1]


def lots(G: dict, lumiere: dict, portes: dict, classe: np.ndarray, sauf: str = "", meubles: dict | None = None):
    """(étage, fiche, coins) de chaque lot, dans les axes de l'application (x est, y haut, z sud) : un tableau, une matière, un groupe et une classe d'affichage.
    lumiere : par sommet des formes denses ; meubles : ceux qui ont leur carte de lumière (meubles.py) ; portes : la même, portes dans leur autre position ; sauf : étages laissés de côté"""
    for nom, o in G["obj"].items():
        z, L, L2 = etage(nom, G["dyns"]), lumiere.get(nom), portes.get(nom[1:], {}).get("l") if nom[0] == "D" else None
        if z in sauf:
            continue
        plage = 4.0 if z in "XN" else 2.0  # PLAGES de lumiere.py, PLAGE de app.js
        P, N = (np.c_[o[a][:, 0], o[a][:, 2], -o[a][:, 1]] for a in "PN")
        P = P.astype("f4")
        dans, place = (meubles or {}).get(nom, (np.zeros(len(o["tp"]), bool), None))
        mi, gt, ct = o["mi"][o["tp"]], np.array([str(g) for g in o["grp"]])[o["tp"]] if o["grp"] is not None else np.array([""] * len(o["tp"])), classe[o["ob"][o["tp"]]]
        for a, g, q, c_ in sorted({(int(a), g, q, bool(d)) for a, g, q, d in zip(mi, gt, ct, dans)}):
            l, m, u1 = o["T"][(mi == a) & (gt == g) & (ct == q) & (dans == c_)].ravel(), o["mats"][a], place if c_ else o["u1"]
            K = np.concatenate([np.round(P[l], 4), np.round(N[l], 2), np.round(o["u0"][l], 4)] + ([u1[l]] if u1 is not None else []), 1).astype("f4")
            _, ix, inv = np.unique(np.ascontiguousarray(K).view(np.dtype((np.void, K.shape[1] * 4))).ravel(), return_index=True, return_inverse=True)
            s = dict(P=P[l][ix], N=np.round(N[l][ix] * 127).astype("i8"))
            if "map" in G["MAT"].get(m, {}) or "nmap" in G["MAT"].get(m, {}):
                s["U"] = o["u0"][l][ix].astype("f8")
                s["U"] -= np.floor(s["U"].min(0))
            if u1 is not None:
                s["V"] = (np.clip(u1[l][ix], 0, 1) * 65535 + 0.5).astype("u2")
            for cle, V in (("l", L), ("l2", L2)):
                if V is None or c_:
                    continue
                # moyenne par position et normale (coins confondus)
                K2 = np.ascontiguousarray(np.round(np.c_[P[l], N[l]], 3).astype("f4"))
                j = np.unique(K2.view(np.dtype((np.void, 24))).ravel(), return_inverse=True)[1].ravel()
                c = np.bincount(j)
                S = np.stack([np.bincount(j, V[l][:, k]) / c for k in range(3)], 1)[j][ix]
                if m.startswith("ph:"):
                    S = np.maximum(S, np.percentile(S, 75, axis=0) * 0.75 if "shelves" in m else np.median(S, 0) * 0.3)
                s[cle] = (np.sqrt(np.clip(S / plage, 0, 1)) * 255 + 0.5).astype("u1")
            yield z, dict(z=nom, g=g, q=q, m=m), {k: v[inv.ravel()] for k, v in s.items()}


def ecarts(v: np.ndarray, k: int) -> bytes:
    """colonne d'entiers sur k octets : écart avec la valeur précédente, signe replié dans le bit de poids faible, octets de même poids à la suite"""
    d = np.diff(v.astype("i8"), prepend=0)
    d = np.where(d >= 0, 2 * d, -2 * d - 1)
    if d.size and d.max() >= 1 << 8 * k:
        raise ValueError(f"écart de {d.max()} : trop grand pour {k} octets")
    return b"".join((d >> 8 * i & 255).astype("u1").tobytes() for i in range(k))


def ecarts8(v: np.ndarray) -> bytes:
    """même chose sur un octet, où les valeurs font le tour"""
    return (np.diff(v.astype("i4"), prepend=0) & 255).astype("u1").tobytes()


def code(c: dict) -> tuple[dict, bytes]:
    """un lot de triangles, décrit coin par coin (trois lignes par triangle) : P positions, N normales entre -127 et 127, U coordonnées d'image ou rien, V coordonnées
    dans la carte de lumière sur 16 bits ou rien, l et l2 lumière sur 8 bits ou rien. Rend sa fiche et ses octets ; les coins identiques deviennent un seul sommet"""
    q = np.round(c["P"].astype("f8") * PAS_P).astype("i8")
    K = [q, c["N"].astype("i8")]
    u = None if c.get("U") is None else np.round(c["U"].astype("f8") * PAS_U).astype("i8")
    K += [v.astype("i8") for v in (u, c.get("V"), c.get("l"), c.get("l2")) if v is not None]
    A = np.concatenate(K, 1)
    cle = (A.astype("u8") * np.random.default_rng(1).integers(1, 1 << 63, A.shape[1], "u8")).sum(1)  # une ligne résumée par un nombre : trente fois plus vite à trier
    _, ix, I = np.unique(cle, return_index=True, return_inverse=True)
    assert (A[ix[I]] == A).all(), "deux sommets différents confondus"
    _, premier = np.unique(I, return_index=True)  # rang du premier coin qui emploie chaque sommet
    ordre = np.argsort(premier)
    rang = np.empty(len(ordre), "i8")
    rang[ordre] = np.arange(len(ordre))
    I, ix = rang[I], ix[ordre]
    n = len(ix)
    F = [ecarts(q[ix, k], 3) for k in range(3)] + [ecarts8(c["N"][ix, k]) for k in range(3)]
    if u is not None:
        F += [ecarts(u[ix, k], 3) for k in range(2)]
    if c.get("V") is not None:
        F += [ecarts(c["V"][ix, k], 3) for k in range(2)]
    for a in ("l", "l2"):
        if c.get(a) is not None:
            F += [ecarts8(c[a][ix, k]) for k in range(3)]
    d = np.maximum.accumulate(np.r_[-1, I])[:-1] + 1 - I  # triangles : distance au prochain sommet neuf, 0 quand c'est lui
    F.append(b"".join((d >> 8 * i & 255).astype("u1").tobytes() for i in range(2 if n < 65536 else 3)))
    fiche = dict(n=n, c=len(I), **{a: 1 for a, v in (("u", u), ("v", c.get("V")), ("l", c.get("l")), ("l2", c.get("l2"))) if v is not None})
    return fiche, b"".join(F)


def compresse(b: bytes) -> bytes:
    """format « deflate-raw » de DecompressionStream"""
    z = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    return z.compress(b) + z.flush()


def lit(b: bytes, fiches: list) -> list:
    """inverse de code() pour un étage entier, déjà décompressé : même lecture que dans app.js. Un lot : P, N, U, V, l, l2 par sommet, I par coin"""
    B, L, p = np.frombuffer(b, "u1").astype("i8"), [], 0

    def nombres(n, k):
        nonlocal p
        v = sum(B[p + i * n : p + i * n + n] << 8 * i for i in range(k))
        p += n * k
        return v

    def colonnes(n, m, k):
        L_ = []
        for _ in range(m):
            d = nombres(n, k)
            L_.append(np.cumsum(np.where(d & 1, -(d + 1 >> 1), d >> 1)))
        return np.stack(L_, 1)

    def octets(n, signe=False):
        v = np.stack([np.cumsum(nombres(n, 1)) & 255 for _ in range(3)], 1)
        return np.where(v > 127, v - 256, v) if signe else v

    for f in fiches:
        n, r = f["n"], {}
        r["P"], r["N"] = colonnes(n, 3, 3) / PAS_P, octets(n, True)
        if f.get("u"):
            r["U"] = colonnes(n, 2, 3) / PAS_U
        if f.get("v"):
            r["V"] = colonnes(n, 2, 3)
        for a in ("l", "l2"):
            if f.get(a):
                r[a] = octets(n)
        d = nombres(f["c"], 2 if n < 65536 else 3)
        r["I"] = np.cumsum(np.r_[0, d[:-1] == 0]) - d
        L.append(r)
    if p != len(b):
        raise ValueError(f"{len(b) - p} octets en trop")
    return L
