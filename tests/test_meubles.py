"""Carte de lumière des grands meubles (pipeline/meubles.py) : deux surfaces ne partagent aucun point de l'image, chaque face y garde à peu près sa taille, rien ne
sort du cadre, et la découpe refaite donne exactement le même résultat. Usage : python3 tests/test_meubles.py [étages]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/pipeline")
import meubles  # noqa: E402
import numpy as np  # noqa: E402
import sortie  # noqa: E402

G, fautes = sortie.lire_geometrie(), []
M = meubles.lit(G)
assert M, "pas de carte des meubles à jour : python3 pipeline/meubles.py ABCG"
for k, (tri, uv) in M.items():
    if len(sys.argv) > 1 and k[1:] not in sys.argv[1]:
        continue
    o, q = G["obj"][k], meubles._lire(k[1:])
    T, d = o["T"][tri], float(q["densite"].ravel()[0])
    U = uv[T].astype("f8") * meubles.COTE
    i, x, y, _ = meubles.points(U)
    double = 1 - len(np.unique(y.astype("i8") * meubles.COTE + x)) / len(i)
    P = o["P"][T].astype("f8")
    aire, vue = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2, np.abs(meubles._det(U)) / 2 / d**2
    grand = aire > 1e-4  # plus petit, l'arrondi des coordonnées compte autant que la face
    petite, grande = np.quantile(vue[grand] / aire[grand], (0.01, 0.99))  # une étoffe à plat est par endroits plus serrée ou plus lâche qu'en place
    print(f"{k} : {len(T)} triangles, {len(i)} points, {100 * double:.3f} % partagés, taille gardée entre {petite:.2f} et {grande:.2f}, {d:.0f} points par mètre")
    if double > 0.002:
        fautes.append(f"{k} : {100 * double:.2f} % des points servent à deux surfaces")
    if grande > 3 or petite < 0.15:
        fautes.append(f"{k} : faces étirées ou écrasées, de {petite:.2f} à {grande:.2f}")
    if U.min() < meubles.MARGE or U.max() > meubles.COTE - meubles.MARGE:
        fautes.append(f"{k} : sort du cadre")
    if k == min(M, key=lambda k: M[k][0].sum()):
        r = meubles.deplie(G, k[1:])
        if not (r["tri"] == tri).all() or not (r["uv"] == q["uv"]).all():
            fautes.append(f"{k} : la découpe refaite diffère")
print("\n".join(fautes) or "carte des meubles : aucune surface l'une sur l'autre")
sys.exit(bool(fautes))
