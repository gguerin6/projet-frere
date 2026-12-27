# Passation

État à la fin de décembre 2026 : refonte complète, version 2.0.0. Ce dossier suffit : ni la conversation ni l'artefact d'origine ne sont nécessaires.

## Version de travail du 27 décembre 2026
- **Voir la maison** : `npm start`, ou `python3 scripts/servir.py` si Node n'est pas installé, puis ouvrir l'adresse affichée. L'application est jointe déjà assemblée (`standalone/site`), rien d'autre à installer.
- **État** : modèle, données, plans, lumière et application sont à jour et accordés ; `npm run validate` passe.
- **Fichier 3D pour un autre outil** : `python3 pipeline/glb.py` écrit `house.glb`, `house-collisions.glb` et `house-navmesh.glb` dans `exports/`, sans Blender, en moins d'une minute. La neige et les abords de démonstration sont dans le fichier : les masquer au départ (`data/couches.json`, champ `visible_par_defaut`).
- **Pour le village 3D** : l'archive d'intégration (`dist/house-integration-v2.0.0.zip`, demandée par l'utilisateur le 27 décembre et déposée dans le dépôt à sa demande) est la seule entrée prévue ; elle contient ces fichiers, les données et la marche à suivre.
- **Depuis l'état du même jour à 17 h** (commit 4d5401f) : les deux salons sont redessinés pour être assis face à l'écran (8 places au 1er, 9 au 2e), textiles simulés, objets du quotidien, vues cadrées comme des photos d'intérieur. Aucun mur ni aucune ouverture déplacés.

## En deux minutes
1. `pip install -r requirements.txt` (sans `bpy` si Python n'est pas 3.13), puis `npm run validate`.
2. `npm start` : l'application (`npm run build:web` pour la réassembler après une modification).
3. `docs/refonte-2026-12.md` : ce qui a changé et pourquoi, avec les chiffres avant et après.
4. `npm run start:original` : la première version publiée, pour comparer.

## Où en est le projet
- L'aménagement actuel vient de la refonte de décembre 2026. L'artefact publié (`original/artifact/`) montre l'ancien ; `compare:original` ne vaut que pour la 1.0.0.
- Tout se reconstruit depuis `core/` : géométrie, lumière, données, application.
- Aucune archive n'est fabriquée tant que l'utilisateur ne le demande pas.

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
