# Intérieur du 1798 (Beuil)

Projet d'aménagement 3D d'une maison de montagne : deux logements, garage, combles. **Seules les dalles béton existent aujourd'hui** ; tout l'intérieur est une proposition, refaite en décembre 2026 (`docs/refonte-2026-12.md`). L'utilisateur est francophone, veut des réponses courtes et simples, et que tu fasses le travail toi-même.

Deux usages : (A) développer ici l'application autonome ; (B) fournir à un projet de **village 3D indépendant** (autre session, autre compte) une archive d'intégration. Les deux projets ne partagent que des ZIP.

## Règle absolue : aucun export automatique
Les archives ZIP ne sont générées **que si l'utilisateur le demande explicitement**. Finir une tâche, une session ou un gros changement n'est jamais une autorisation. Sans demande : pas de ZIP, pas de GLB de distribution, pas de manifeste, pas de captures complètes, pas d'audit, pas de réécriture générale de la documentation.

| L'utilisateur dit | Commande |
|---|---|
| EXPORT COMPLET | `npm run export:full` |
| EXPORT SOURCE | `npm run export:source` |
| EXPORT INTÉGRATION VILLAGE | `npm run export:integration` |

Procédure : `docs/exporter.md`. Une archive publiée est immuable : nouveau contenu = nouveau numéro.

## Fichiers qui font autorité
- `core/data/building.json` : cotes, niveaux, ouvertures, cloisons principales, escalier, abords et voisins, provenance de chaque mesure.
- `core/model/niveau_*.py` : cloisons et mobilier de chaque niveau. `exterieur.py`, `voisinage.py`, `environs.py` : dehors. `house.py`, `equipements.py`, `atelier.py`, `vehicules.py` : modèles de meubles, d'équipements, de machines et de voitures. `plan.py` : points de vue. `textile.py` : tissus simulés.
- `core/data/reseaux.json`, `validations.json` : tracés techniques, points à faire valider. `core/data/tours.json` : lieux des vues à 360°.
- `core/data/integration.json` : entrées, couches, interactions proposées, collisions complémentaires.
- `core/data/identifiers.json` : registre permanent. `standalone/src/` : application.

Générés, **ne jamais éditer** : `core/generated/`, `core/geometry/`, `core/lighting/`, `standalone/site/`, `exports/`, `docs/plans/`, `docs/asset-manifest.json`, `dist/`. `original/` est une archive intouchable.

## Après une modification
1. Géométrie changée : `python3 pipeline/geometrie.py` (`--garde` pour les étages non touchés, surtout si l'on change de machine) puis recalcul de la lumière des étages touchés, des abords de leurs portes et des images calculées et vues à 360° (`pipeline/tours.py`) où le changement se voit (`docs/architecture.md`, « Modifier »). Sans la lumière, l'application refuse de s'assembler si le nombre de sommets a changé.
2. `tests/test_parois.py` et `tests/test_navigation.py`, puis `npm run build:data`, `npm run ids`, `npm run validate`, `npm run build:web`, `tests/test_tours.py`, puis regarder dans `npm start`.
3. Ajouter une ligne à `CHANGELOG.md` (section « Non publié ») et, si l'utilisateur a tranché quelque chose, à `docs/decisions.md`.

## À respecter
- Identifiants : `ob('id','nom','categorie')` avant chaque objet. Même objet déplacé, redimensionné ou remodelé = même identifiant. Jamais réattribué ; le même objet qui revient retrouve le sien (`scripts/identifiants.py --retablit`). Nouveau ou retiré : `npm run ids:sync`, remplacement : `scripts/identifiants.py --remplace`.
- Repère : mètres, x est, y nord, z haut, origine à l'angle sud-ouest au sol du garage. **L'origine ne bouge pas.** Un changement de façade, de niveau ou d'ancre se note dans `integration/open-world/migrations/index.json`.
- Une hypothèse reste une hypothèse : ne pas changer `provenance` sans nouvelle information.
- Ne pas revenir sur `docs/decisions.md`. En particulier : bâtiment **ouest**, pas de fenêtre à l'ouest pour l'instant, **aucun poêle ni radiateur** (PAC air-eau et chauffage au sol, sans puissance tant qu'il n'y a pas de bilan thermique ; seule exception, des panneaux rayonnants dans l'atelier, hors du volume chauffé), logements séparés, **trémie existante au centre, grand côté parallèle à la façade : ne jamais la tourner ni la déplacer**, aucune machine à laver au garage, **pompe à chaleur derrière la maison, dans un petit abri : rien de technique visible de la route ni de la cour** ; **bûcher existant retiré, pour la lumière**, **deux voitures à l'abri sous la terrasse, une par porte, et la cour libre ; atelier du propriétaire sous la maison**, tout le rez-de-chaussée hors local technique, avec sa fraiseuse Ernault-Somua Z1C, un tour à bois et un faux plafond isolant (il est sous le logement 1), **vélos et skis réunis dans l'appentis, conservé si possible ; aucune pièce chauffée au rez-de-chaussée ; l'ancien local à skis fait partie de l'atelier**.
- Occupation : 4 couchages et 2 d'appoint au 1er, avec une seule salle de bains et un seul WC ; 5 couchages dans les combles. 2e : une seule grande pièce de vie, petite entrée à la porte vitrée **dépolie** (on ne doit pas voir dedans depuis la rue), escalier bordé d'une rambarde de 1 m, rien jusqu'au plafond.
- **Salles de bains et d'eau spacieuses à tous les étages**, quitte à réduire les autres pièces ; au 2e une baignoire et **aucune douche**, pas de baignoire au 1er.
- **Aucun petit carreau** : grandes dalles de pierre claire dans les pièces d'eau, une seule plaque veinée en crédence.
- **De l'air** (demande générale) : la première version était trop étriquée et trop chargée. La place gagnée reste libre ; ne rien ajouter sans retirer.
- L'extérieur suit l'existant (vues de rue, LiDAR, cadastre). Ne rien inventer dehors : ni escalier, ni passage. Tenir compte de la neige.
- Aucun nom d'occupant, aucune image Google Street View, nulle part.
- L'artefact « Valberg – Beuil en 3D » de l'utilisateur n'est pas à modifier depuis ce projet.
- Adulte de 1,75 m : portes 2,04 m, plan de travail 0,90 m, marches 17–19 cm. Vérifier passages et échelle des meubles.
- S'il manque une donnée indispensable, demander.

## Économie de tokens
Utiliser les scripts, ne pas recopier leurs résultats. Ne pas lire `core/generated/objets.json`, `original/` ni les fichiers binaires en entier : chercher un identifiant avec `grep -rn "n2-canape" core/model/`. Analyse ciblée, tests ciblés.

## Quel document lire
| Tâche | Document |
|---|---|
| Reprendre le projet | `HANDOVER.md` |
| Changer un mur, un meuble, la lumière, le rendu | `docs/architecture.md` |
| Unités, identifiants, repère, provenance | `docs/conventions.md` |
| Comprendre un choix | `docs/decisions.md`, puis `docs/refonte-2026-12.md` (aménagement actuel), `docs/contexte-conversation.md` (avant) |
| Fonctions de l'application | `docs/specifications.md` |
| Bugs et limites | `docs/problemes-connus.md` |
| Suite du travail | `TODO.md` |
| Village | `integration/open-world/INTEGRATION.md` et `UPDATE.md` |
| Exporter (sur demande) | `docs/exporter.md` |
