"""Fichiers à envoyer et à retirer pour mettre en ligne la visite assemblée : python3 scripts/a_publier.py <dossier du site déjà en ligne> [dossier du nouveau]
Compare les contenus, pas les dates. N'envoie rien : écrit la liste, et .cache/a_publier.json pour l'outil de mise en ligne."""
import hashlib
import json
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/") + "/"


def lit(d: str) -> dict:
    L = {}
    for a, _, F in os.walk(d):
        for f in F:
            p = os.path.join(a, f)
            with open(p, "rb") as h:
                L[os.path.relpath(p, d).replace("\\", "/")] = (hashlib.sha1(h.read()).hexdigest(), os.path.getsize(p))
    return L


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    a, b = lit(sys.argv[1]), lit(sys.argv[2] if len(sys.argv) > 2 else R + "standalone/site")
    envoyer, retirer = sorted(f for f in b if a.get(f) != b[f]), sorted(set(a) - set(b))
    mo = lambda L: round(sum(b[f][1] for f in L) / 1e6, 1)  # noqa: E731
    print(f"Site : {len(b)} fichiers, {mo(b)} Mo, le plus gros {max(v[1] for v in b.values()) / 1e6:.1f} Mo")
    print(f"À envoyer : {len(envoyer)} fichiers, {mo(envoyer)} Mo\n  " + " ".join(envoyer))
    print(f"À retirer : {len(retirer)}\n  " + " ".join(retirer))
    os.makedirs(R + ".cache", exist_ok=True)
    with open(R + ".cache/a_publier.json", "w", encoding="utf-8") as h:
        json.dump(dict(envoyer=envoyer, retirer=retirer), h, indent=0)
