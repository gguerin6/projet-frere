# Exporter (seulement sur demande explicite)

1. `npm run status` : ce qui a changé depuis la dernière publication.
2. Si quelque chose a changé : `python3 scripts/version.py majeure|mineure|correctif` (règles dans `conventions.md`).
3. `CHANGELOG.md` : passer « Non publié » sous le nouveau numéro, avec les rubriques touchées.
4. Si une ancre, une entrée, l'enveloppe ou un identifiant utilisé par le village a changé : ajouter l'étape dans `integration/open-world/migrations/index.json`.
5. Pour un EXPORT COMPLET : relire `HANDOVER.md`, `TODO.md`, `docs/decisions.md` et n'y corriger que ce qui a changé.
6. Lancer la commande. Ajouter `--captures` si l'aspect a changé (`python3 scripts/publier.py --complet --captures`).

| Commande | Produit | Ne fait pas |
|---|---|---|
| `npm run export:full` | les deux ZIP | |
| `npm run export:source` | `dist/house-source-vX.Y.Z.zip` | archive du village |
| `npm run export:integration` | `dist/house-integration-vX.Y.Z.zip` | archive source, consolidation de l'historique |

Le script régénère les dérivés, contrôle tout, refuse de publier en cas d'échec, crée le ZIP, le décompresse dans un dossier neuf et le revérifie. Deux exports du même état donnent des fichiers identiques octet pour octet avec les mêmes versions d'outils. Il refuse d'écraser une archive ou de réutiliser un numéro pour un autre état.

Les anciens ZIP ne sont jamais inclus dans les nouveaux. `releases/` garde pour chaque version les empreintes, identifiants et ancres : c'est ce qui permet `npm run status`.

Donner ensuite à l'utilisateur : les fichiers, ce qui a changé, ce que le village devra adapter.

`dist/` est ignoré par git. L'archive d'intégration 2.0.0 y est pourtant suivie, à la demande de l'utilisateur, pour que la session du village la prenne sur GitHub. Pour une version suivante, seulement s'il le redemande : `git add -f dist/house-integration-vX.Y.Z.zip`.
