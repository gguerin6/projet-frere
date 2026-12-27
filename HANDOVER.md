# Passation

État au 27 décembre 2026, version 1.0.0. Ce dossier suffit : ni la conversation ni l'artefact d'origine ne sont nécessaires.

## En deux minutes
1. `npm run start:original` : voir la version publiée.
2. `pip install -r requirements.txt` (sans `bpy` si Python n'est pas 3.13), puis `npm run validate`.
3. `npm run build:web && npm run compare:original` : l'application reconstruite doit être « FIDÈLE ».
4. `npm start`.

## Où en est le projet
- Version de référence : l'artefact privé « Intérieur du 1798 en 3D », version en ligne `1798339022-9693`, copié tel quel dans `original/artifact/` (96 fichiers).
- La maison se reconstruit depuis `core/` avec exactement la même géométrie. L'application reconstruite ne diffère de l'originale que d'un octet de lumière sur 18,6 millions.
- Ajouté pour cet export, sans changer le rendu : identifiants permanents, données JSON, GLB, collisions, navigation, contrat, outils.

## Ce qui a été adapté par rapport au code d'origine
Le code d'origine complet est dans `original/pipeline/`. La copie de travail en diffère ainsi :
- chemins relatifs ; cotes de l'enveloppe déplacées dans `building.json` ;
- `core/model/objets.py` et appels `ob()` / `part()` : chaque face connaît son objet ;
- `export.py` découpé en `lumiere.py` (débruitage), `textures.py`, `web.py` (assemblage), pour fonctionner sans Blender ;
- lumière finale conservée dans `core/lighting/` ; les précalculs bruts (180 Mo) ne sont pas fournis.

## Dépendances à Claude
Aucune à l'exécution. L'artefact publié chargeait three.js depuis cdn.jsdelivr.net ; `scripts/servir.py` le remplace à la volée par `standalone/vendor/`. Un fichier unique de géométrie s'appelle `maison.bin` parce que l'hébergeur d'artefacts limite les types de fichiers. Un artefact public ne sert pas ce fichier aux visiteurs : partager par invitation.

## Suite
Questions ouvertes et travaux : `TODO.md`. Bilan d'exhaustivité : `docs/audit-export-1.0.0.md`.
