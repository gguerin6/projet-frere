"""Versions plus fines des mêmes matières (Poly Haven, licence CC0), pour les images calculées seulement : l'application garde les siennes.
Usage : python pipeline/textures_hd.py [2k|4k] [noms…]   -> .cache/hd/<matière>/, jamais envoyé dans le dépôt ; photos.py les prend si elles y sont.
Demande l'accès à api.polyhaven.com et dl.polyhaven.org. Chaque fichier est contrôlé par son empreinte."""
import hashlib
import io
import json
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
TEXTURES, HD = RACINE + "/assets/textures/", RACINE + "/.cache/hd/"
CARTES = ("Diffuse", "nor_gl", "Rough")


def lit(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "textures-hd/1.0"}), timeout=60) as r:
        return r.read()


def une(nom: str, taille: str) -> str:
    from PIL import Image

    J, faits = json.loads(lit(f"https://api.polyhaven.com/files/{nom}")), []
    os.makedirs(HD + nom, exist_ok=True)
    for c in CARTES:
        if not os.path.exists(f"{TEXTURES}{nom}/{c}.jpg"):
            continue
        t = taille if taille in J[c] else max(J[c], key=lambda k: int(k[:-1]))
        q = J[c][t]["jpg"]
        assert q["url"].startswith("https://dl.polyhaven.org/"), q["url"]
        a = lit(q["url"])
        assert hashlib.md5(a).hexdigest() == q["md5"], f"{nom} {c} : fichier abîmé"
        w, h = Image.open(io.BytesIO(a)).size
        with open(f"{HD}{nom}/{c}.jpg", "wb") as f:
            f.write(a)
        faits.append(f"{c} {w} x {h}")
    return f"{nom} : " + ", ".join(faits)


if __name__ == "__main__":
    taille = sys.argv[1] if len(sys.argv) > 1 else "4k"
    noms = sys.argv[2:] or sorted(d for d in os.listdir(TEXTURES) if os.path.exists(f"{TEXTURES}{d}/nor_gl.jpg") and not d.startswith("projet_"))
    with ThreadPoolExecutor(4) as P:
        for r in P.map(lambda n: une(n, taille), noms):
            print(r, flush=True)
