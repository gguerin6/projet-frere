# Passation

État à la fin de décembre 2026 : refonte complète, version 2.4.2. Ce dossier suffit : ni la conversation ni l'artefact d'origine ne sont nécessaires.

## Version de travail du 29 décembre 2026
- **Voir la maison** : `npm start`, ou `python3 scripts/servir.py` si Node n'est pas installé, puis ouvrir l'adresse affichée. L'application est jointe déjà assemblée (`standalone/site`), rien d'autre à installer.
- **Dépôt** : une seule branche, `refonte-2026-12`. La visite assemblée y est suivie, mais `.gitignore` écarte ses nouveaux fichiers : après `npm run build:web`, faire `git add -f standalone/site`, sinon un fichier nouveau manque en ligne sans avertissement. La 2.4.0 remplace `maison.bin` et `maison-2.bin` par un fichier par étage et `herbe.bin` : retirer les deux anciens. À la racine, `manifest.json` date de la 1.0.0 : chaque archive contient le sien, celui-ci ne sert plus. `screenshots/` montre la 2.0.0, jusqu'au prochain export avec `--captures`.
- **État** : modèle, données, plans, lumière, images calculées et application sont à jour et accordés ; `npm run validate`, `tests/test_navigation.py`, `tests/test_parois.py`, `tests/test_maillage.py` et `tests/test_tours.py` passent.
- **Depuis la 2.0.0** (décisions 37 à 63, détail dans `CHANGELOG.md`) :
  - rez-de-chaussée : deux voitures sous la terrasse, atelier de 45,5 m² sous la maison, vélos et skis dans l'appentis, rien de chauffé ;
  - 1er : 4 couchages, une salle de bains agrandie, un WC ;
  - 2e : une seule pièce de vie de 34 m², petite entrée, rambarde de 1 m, baignoire sans douche ;
  - combles : 5 couchages, salle d'eau agrandie ;
  - partout : pierre claire à la place des petits carreaux ; bûcher retiré pour éclairer la chambre 2 du 1er ; portes, fenêtres, bois, pierre et lampes redessinés (2.4.0) ;
  - visite : photos à 360° dès l'ouverture, visite guidée, cinq vues du soir, trois vues sous la neige, un film (`pipeline/film.py`), images calculées, lumière qui suit les portes.
- **Fichier 3D pour un autre outil** : `python3 pipeline/glb.py` écrit `house.glb`, `house-collisions.glb` et `house-navmesh.glb` dans `exports/`, sans Blender, en moins d'une minute. La neige et les abords de démonstration sont dans le fichier : les masquer au départ (`data/couches.json`, champ `visible_par_defaut`).
- **Pour le village 3D** : l'archive d'intégration (`dist/house-integration-v2.0.0.zip`, demandée par l'utilisateur le 27 décembre et déposée dans le dépôt à sa demande) est la seule entrée prévue ; elle contient ces fichiers, les données et la marche à suivre. Aucune version depuis n'a été exportée : le village montre encore la 2.0.0. La prochaine archive attend une demande explicite. Elle portera un numéro majeur, 3.0.0, et le contrat 1.2.0 (`python3 scripts/version.py majeure --contrat 1.2.0`) : l'ancre `anc-ouv-combles-fenetre-pignon-so` a disparu, la façade a changé (`docs/conventions.md`) et le contrat donne maintenant l'échelle de chaque carte de lumière. La lancer avec `--captures`.
- **Règle à garder en tête** : de l'air (décision 42). La place gagnée reste vide ; ne rien ajouter sans retirer.

## En deux minutes
1. `pip install -r requirements.txt` (sans `bpy` si Python n'est pas 3.13), puis `npm run validate`.
2. `npm start` : l'application (`npm run build:web` pour la réassembler après une modification).
3. `docs/refonte-2026-12.md` : ce qui a changé et pourquoi, avec les chiffres avant et après. Après un changement de plan, `npm run build:docs` refait ce tableau, les plans, la coupe et la fiche de relevé ; `npm run validate` signale un chiffre qui ne suit plus le modèle.
4. `npm run start:original` : la première version publiée, pour comparer.

## Où en est le projet
- L'aménagement actuel vient de la refonte de décembre 2026. L'artefact publié (`original/artifact/`) montre l'ancien ; `compare:original` ne vaut que pour la 1.0.0.
- Tout se reconstruit depuis `core/` : géométrie, lumière, données, application.
- Aucune archive n'est fabriquée tant que l'utilisateur ne le demande pas.

## Ce qui a été adapté par rapport au code d'origine
Le code d'origine complet est dans `original/pipeline/`. La copie de travail en diffère ainsi :
- chemins relatifs ; cotes de l'enveloppe déplacées dans `building.json` ;
- `core/model/objets.py` et appels `ob()` / `part()` : chaque face connaît son objet ;
- `export.py` découpé en `lumiere.py` (débruitage), `textures.py`, `maillage.py` et `cube360.py` (fichiers de la visite), `web.py` (assemblage), pour fonctionner sans Blender ;
- tissus simulés par `core/model/textile.py`, matières des images dans `pipeline/matieres.py`, paysage et arbres calculés par `pipeline/panorama.py` et `arbres.py` ;
- lumière finale conservée dans `core/lighting/` ; les précalculs bruts (300 à 500 Mo) ne sont pas fournis : `pipeline/bake_local.py` sait retoucher un endroit sans eux.

## Dépendances à Claude
Aucune à l'exécution. L'artefact publié chargeait three.js depuis cdn.jsdelivr.net ; `scripts/servir.py` le remplace à la volée par `standalone/vendor/`. La géométrie s'appelle `maison-<étage>.bin` parce que l'hébergeur d'artefacts limite les types de fichiers. Un artefact public ne sert pas ces fichiers aux visiteurs : partager par invitation. Deux choses n'ont pas été essayées chez lui, à vérifier dès la première mise en ligne : les adresses suivies d'une empreinte (`maison-A.bin?1a2b3c4d` ; s'il les refuse, `empreinte` doit rendre une chaîne vide dans `web.py`) et les photos à 360° en six images.

## Suite
Questions ouvertes et travaux : `TODO.md`. Bilan d'exhaustivité : `docs/audit-export-1.0.0.md`.
