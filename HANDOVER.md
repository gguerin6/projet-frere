# Passation

État à la fin de décembre 2026 : version 1.0.0 exportée, version 2.0.0 en préparation (refonte complète, non exportée). Ce dossier suffit : ni la conversation ni l'artefact d'origine ne sont nécessaires.

## Version de travail du 27 décembre 2026
- **Voir la maison** : `npm start`, ou `python3 scripts/servir.py` si Node n'est pas installé, puis ouvrir l'adresse affichée. L'application est jointe déjà assemblée (`standalone/site`), rien d'autre à installer. Elle montre les deux logements, les combles, le local à skis et les abords refaits, mais pas encore l'atelier.
- **Le modèle est en avance sur l'application** : `core/model/`, `core/data/`, `core/generated/` et `core/geometry/` contiennent déjà l'atelier de bricolage sous la terrasse, sa porte vitrée et la voiture dans la cour. Leur lumière n'est pas encore calculée : `npm run build:web` refuse donc de s'assembler et `npm run validate` le signale. C'est normal.
- **Trémie à corriger** : l'ouverture entre le 2e étage et les combles est dessinée du sud au nord, ce qui est faux (signalé par l'utilisateur). L'escalier, le 2e étage et les combles vont changer : ne pas s'appuyer sur ces deux niveaux pour l'instant. Le 1er étage, le rez-de-chaussée et l'extérieur ne sont pas concernés.
- **À venir dans le prochain envoi** : trémie corrigée, 2e étage et combles réadaptés, lumière de tous les étages, rendu plus réaliste, atelier dans l'application, documents à jour. Pour éviter les conflits, ne pas modifier d'ici là `core/`, `pipeline/` ni `standalone/src/`.

## En deux minutes
1. `pip install -r requirements.txt` (sans `bpy` si Python n'est pas 3.13), puis `npm run validate`.
2. `npm start` : l'application en l'état (`npm run build:web` pour la réassembler, une fois la lumière à jour).
3. `docs/refonte-2026-12.md` : ce qui a changé et pourquoi, avec les chiffres avant et après.
4. `npm run start:original` : la première version publiée, pour comparer.

## Où en est le projet
- L'aménagement actuel vient de la refonte de décembre 2026. L'artefact publié (`original/artifact/`) montre l'ancien ; `compare:original` ne vaut que pour la 1.0.0.
- Tout se reconstruit depuis `core/` : géométrie, lumière, données, application.
- Rien n'est exporté tant que l'utilisateur ne le demande pas.

## Ce qui a été adapté par rapport au code d'origine
Le code d'origine complet est dans `original/pipeline/`. La copie de travail en diffère ainsi :
- chemins relatifs ; cotes de l'enveloppe déplacées dans `building.json` ;
- `core/model/objets.py` et appels `ob()` / `part()` : chaque face connaît son objet ;
- `export.py` découpé en `lumiere.py` (débruitage), `textures.py`, `web.py` (assemblage), pour fonctionner sans Blender ;
- lumière finale conservée dans `core/lighting/` ; les précalculs bruts (300 à 500 Mo) ne sont pas fournis.

## Dépendances à Claude
Aucune à l'exécution. L'artefact publié chargeait three.js depuis cdn.jsdelivr.net ; `scripts/servir.py` le remplace à la volée par `standalone/vendor/`. Un fichier unique de géométrie s'appelle `maison.bin` parce que l'hébergeur d'artefacts limite les types de fichiers. Un artefact public ne sert pas ce fichier aux visiteurs : partager par invitation.

## Suite
Questions ouvertes et travaux : `TODO.md`. Bilan d'exhaustivité : `docs/audit-export-1.0.0.md`.
