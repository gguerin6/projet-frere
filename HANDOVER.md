# Passation

État à la fin de décembre 2026 : version 1.0.0 exportée, version 2.0.0 en préparation (refonte complète, non exportée). Ce dossier suffit : ni la conversation ni l'artefact d'origine ne sont nécessaires.

## Version de travail du 27 décembre 2026
- **Voir la maison** : `npm start`, ou `python3 scripts/servir.py` si Node n'est pas installé, puis ouvrir l'adresse affichée. L'application est jointe déjà assemblée (`standalone/site`), rien d'autre à installer.
- **État intermédiaire du 27 décembre au soir** : modèle, données, plans, documents et application sont de la même version. Seule la lumière des garages, de l'extérieur et de la neige est provisoire (uniforme) dans l'application jointe : elle est en cours de calcul, et `npm run build:web` s'arrête sur ces zones d'ici là. Encore à venir : salon du 1er tourné vers la télé, paysage et matières plus réalistes.
- **Depuis l'envoi précédent** (commit ea629e9) : trémie remise à sa place (au centre, parallèle à la façade), 2e étage et combles redessinés autour, toit ramené à la hauteur du relevé laser, atelier du propriétaire avec sa fraiseuse visible dans l'application, pompe à chaleur retirée du bord de route et placée derrière la maison, sous le bûcher, rendu nettement plus réaliste. Identifiants remplacés et ancres déplacées : `integration/open-world/migrations/index.json`.
- **Rien n'est exporté** : aucune archive n'a été refaite. `docs/asset-manifest.json` et `screenshots/` datent de la 1.0.0.

## En deux minutes
1. `pip install -r requirements.txt` (sans `bpy` si Python n'est pas 3.13), puis `npm run validate`.
2. `npm start` : l'application (`npm run build:web` pour la réassembler après une modification).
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
