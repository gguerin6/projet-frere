"""Arbres et haies autour de la maison, au-delà de la maquette. Places, hauteurs, largeurs, conifère ou feuillu : photographie aérienne (core/data/releve-ortho.json).
L'application les montre sur des plans découpés tournés vers la maison, huit images calculées par pipeline/arbres.py --planche ; les images réalistes les plantent en volume."""
import json
import os

with open(os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/data/releve-ortho.json", encoding="utf-8") as _f:
    ARBRES = [tuple(a) for a in json.load(_f)["arbres"]]  # x, y, hauteur, rayon du houppier, type
CENTRE = (5.0, 3.5)  # la maison, vers laquelle les plans sont tournés
LARGEUR, HAUTEUR = 0.72, 1.08  # d'un plan, pour un arbre de 1 m
IMAGES_ARBRES = [(e, g) for e in ("epicea", "feuillu") for g in (1, 2, 3, 4)]  # essence et graine de chaque image
RAYON = dict(epicea=0.235, feuillu=0.32)  # du houppier dessiné par pipeline/arbres.py, pour un arbre de 1 m


def plants() -> list[tuple]:
    """x, y, hauteur du modèle, part enterrée, élargissement, essence, graine. Haies et arbustes : un feuillu plus grand au tronc enterré, feuillage jusqu'au sol"""
    out = []
    for i, (x, y, h, r, t) in enumerate(ARBRES):
        e = "epicea" if t == "conifere" else "feuillu"
        H, bas = (h * 1.32, 0.30) if e == "feuillu" and h < 6 else (h, 0.0)
        out.append((x, y, H, bas, r / (RAYON[e] * H), e, 1 + i % 4))
    return out
