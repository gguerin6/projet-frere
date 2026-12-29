"""Fichier d'une vue à 360 degrés, écrit par tours.py et web.py, ouvert par app.js (cube) : six images WebP bout à bout, puis « ETAL » et la force de l'étalement des
teintes (etale, tours.py ; 0 pour des teintes ordinaires), un nombre à virgule de 4 octets.

Ce sont les faces d'une texture cubique WebGL : +x, -x, +y, -y, +z, -z, y vers le haut. Chaque image dit elle-même sa longueur (« RIFF », puis un entier : octets
restants) ; un logiciel ordinaire ouvre le fichier et montre la première. Séparées, les faces ne partagent aucun bloc de compression, donc aucune couture, et
l'application les ouvre une à une : en 2 048 points de côté, une seule bande de 25 millions de points demandait près de 300 Mio d'un coup à un téléphone, et figeait
sa page le temps de s'ouvrir."""
import io
import os

import numpy as np
from PIL import Image


def ecrit(faces: list, f: str, force: float, qualite: int = 85, effort: int = 6) -> int:
    """faces : six tableaux n x n x 3 sur 8 bits ; rend la taille du fichier en Ko"""
    with open(f + ".neuf", "wb") as h:
        for a in faces:
            b = io.BytesIO()
            Image.fromarray(a).save(b, "WEBP", quality=qualite, method=effort)
            h.write(b.getvalue())
        h.write(b"ETAL" + np.array(force, "<f4").tobytes())
    os.replace(f + ".neuf", f)
    return os.path.getsize(f) // 1024


def decoupe(f: str) -> tuple[list, float]:
    """images mises bout à bout, encore compressées, et force de l'étalement"""
    with open(f, "rb") as h:
        b = h.read()
    L, o = [], 0
    while b[o : o + 4] == b"RIFF":
        n = int.from_bytes(b[o + 4 : o + 8], "little") + 8
        L.append(b[o : o + n])
        o += n
    return L, float(np.frombuffer(b[o + 4 : o + 8], "<f4")[0]) if b[o : o + 4] == b"ETAL" else 0.0


def lit(f: str) -> tuple[list, float]:
    """les six faces et la force de l'étalement. Lit aussi les bandes d'avant : une seule image, faces l'une sous l'autre, chacune entre deux marges ; avec des marges
    d'un 64e, teintes étalées de force 3"""
    L, force = decoupe(f)
    L = [np.asarray(Image.open(io.BytesIO(b)).convert("RGB")) for b in L]
    if len(L) == 6:
        return L, force
    assert len(L) == 1, f + " n'est pas une vue à 360 degrés"
    a, n = L[0], L[0].shape[1]
    h = a.shape[0] // 6
    m = (h - n) // 2
    return [a[i * h + m : i * h + m + n] for i in range(6)], 3.0 if h / n > 1.026 else 0.0


def bout_a_bout(f: str) -> bool:
    """vrai si le fichier est déjà fait de six images"""
    return len(decoupe(f)[0]) == 6
