# Passation

État à la fin de décembre 2026 : refonte complète, version 2.3.0. Ce dossier suffit : ni la conversation ni l'artefact d'origine ne sont nécessaires.

## Version de travail du 28 décembre 2026
- **Voir la maison** : `npm start`, ou `python3 scripts/servir.py` si Node n'est pas installé, puis ouvrir l'adresse affichée. L'application est jointe déjà assemblée (`standalone/site`), rien d'autre à installer.
- **État** : modèle, données, plans, lumière, images calculées et application sont à jour et accordés ; `npm run validate`, `tests/test_navigation.py`, `tests/test_parois.py` et `tests/test_tours.py` passent.
- **Depuis la 2.0.0** : maison plus aérée après la revue du propriétaire (décisions 37 à 55) : deux voitures à l'abri sous la terrasse, atelier de 45,5 m² sous la maison, vélos et skis réunis dans l'appentis, plus rien de chauffé au rez-de-chaussée, 4 couchages et une seule salle de bains au 1er, grande pièce de vie de 34 m², petite entrée et rambarde de 1 m au 2e, 5 couchages dans les combles, salles de bains et d'eau agrandies à tous les étages, une baignoire et pas de douche au 2e, pierre claire à la place des petits carreaux, bûcher retiré pour éclairer la chambre 2 du 1er ; rendu refait pour ressembler à des photos (tissus, matières, exposition, paysage et arbres en volume), démarrage plus court, lumière qui suit les portes, vues à 360° en qualité photo, corrections de relecture (`CHANGELOG.md`).
- **Fichier 3D pour un autre outil** : `python3 pipeline/glb.py` écrit `house.glb`, `house-collisions.glb` et `house-navmesh.glb` dans `exports/`, sans Blender, en moins d'une minute. La neige et les abords de démonstration sont dans le fichier : les masquer au départ (`data/couches.json`, champ `visible_par_defaut`).
- **Pour le village 3D** : l'archive d'intégration (`dist/house-integration-v2.0.0.zip`, demandée par l'utilisateur le 27 décembre et déposée dans le dépôt à sa demande) est la seule entrée prévue ; elle contient ces fichiers, les données et la marche à suivre. Ni la 2.1.0, ni la 2.2.0, ni la 2.3.0 n'ont été exportées : tout l'intérieur, une fenêtre de pignon et le bûcher ont changé, le village montre donc encore la 2.0.0 ; une archive attend une demande explicite.
- **Règle à garder en tête** : de l'air (décision 42). La place gagnée reste vide ; ne rien ajouter sans retirer.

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
- tissus simulés par `core/model/textile.py`, matières des images dans `pipeline/matieres.py`, paysage et arbres calculés par `pipeline/panorama.py` et `arbres.py` ;
- lumière finale conservée dans `core/lighting/` ; les précalculs bruts (300 à 500 Mo) ne sont pas fournis : `pipeline/bake_local.py` sait retoucher un endroit sans eux.

## Dépendances à Claude
Aucune à l'exécution. L'artefact publié chargeait three.js depuis cdn.jsdelivr.net ; `scripts/servir.py` le remplace à la volée par `standalone/vendor/`. La géométrie s'appelle `maison.bin` parce que l'hébergeur d'artefacts limite les types de fichiers, et elle est coupée en tranches parce qu'il limite leur taille. Un artefact public ne sert pas ce fichier aux visiteurs : partager par invitation.

## Suite
Questions ouvertes et travaux : `TODO.md`. Bilan d'exhaustivité : `docs/audit-export-1.0.0.md`.
