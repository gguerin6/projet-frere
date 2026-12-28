# Audit du premier export (1.0.0)

## Exporté intégralement
- Artefact publié : 96 fichiers, tailles et empreintes comparées à la version en ligne `1798339022-9693` pour les principaux, liste complète identique.
- Code d'origine complet, y compris les anciennes versions du plan et de l'application (`original/pipeline/historique/`).
- 15 pièces, 4 niveaux, abords, 321 objets ou parties, avec dimensions, position, matières, paramètres de génération et collisions.
- Matières, textures, modèles sources, ciel, lumière précalculée finale.
- Fonctions de l'application : mêmes fichiers `app.js` et `index.html`.
- Modèle GLB complet, collisions, navmesh, contrat, schémas, registre d'identifiants, outils de mise à jour.
- Données de mesure : LiDAR, cadastre, calculs de recalage.

## Exporté partiellement
- **Conversation** : messages de l'utilisateur relevés, avec de courts passages manquants ; réponses de Claude résumées.
- **Rotation des meubles** : connue pour les objets paramétriques ; pour ceux construits en boîtes, la position et la boîte englobante font foi.
- **Interactions** : seules les portes sont articulées. Les autres ouvrants ne sont pas modélisés, donc rien à animer.
- **Miroirs et reflets** : propres à l'application ; dans le GLB, matière métallique parfaite.
- **Séparation du modèle et de l'application** : faite, mais `plan.py` reste du code avec des coordonnées, pas un fichier JSON pur. Transformer tout le plan en JSON aurait risqué de changer la géométrie ; à faire progressivement si besoin.

## Non récupérable ou volontairement absent
- Images Google Street View : jamais enregistrées, non redistribuables. Points de mesure conservés.
- Plans, croquis ou photos de l'intérieur : aucun n'a été fourni.
- Précalculs bruts de lumière (180 Mo) : recalculables.
- Textures téléchargées à l'essai mais non utilisées.
- Image du ciel d'origine en 8192 px (50 Mo) : remplacée par la version 4096 px réellement utilisée ; adresse dans `asset-manifest.json`.

## Demande une intervention
- Réponses de l'utilisateur listées dans `TODO.md`.
- Dans le village : tout `validation/rapport.json`, partie « à exécuter ».

## Vérifications réellement faites
| Contrôle | Résultat |
|---|---|
| Géométrie reconstruite contre géométrie publiée | identique, écart nul sur tous les sommets |
| Application reconstruite contre version publiée | 94 fichiers sur 96 identiques ; 1 octet de lumière d'écart ; mêmes données |
| Schémas, identifiants, ancres, dimensions, ressources | réussis |
| GLB dans le validateur Khronos | 0 erreur, 0 avertissement (tangentes calculées à l'affichage et UV inutilisés ignorés) |
| GLB dans three.js 0.170 (Chrome), déplacé et tourné | 380 nœuds, position conforme à moins de 0,1 mm, 17 vantaux ouverts au bon angle |
| Marche simulée depuis les 3 entrées principales | 14 pièces intérieures sur 14 atteintes, logements bien séparés |
| Outils du village sur un village vide et une version 4.0.0 factice | 15 contrôles sur 15 |
| Archive source décompressée dans un dossier neuf | application reconstruite, contrôles réussis, archives régénérées à l'identique |

## Vérifications NON faites
- Essai dans le vrai projet du village, performances comprises.
- Vrai téléphone ; Windows et macOS.
- Autres moteurs que three.js (Unreal, Unity, Babylon, Godot).
- Recalcul complet de la lumière avec les scripts réorganisés : seulement un essai rapide sur le garage.
- Fidélité au bâtiment réel : aucune mesure sur place.
