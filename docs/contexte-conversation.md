# Contexte de la conversation d'origine

**Limite** : le texte complet des premiers échanges n'était plus accessible au moment de l'export. Les messages de l'utilisateur ci-dessous viennent d'un relevé fait pendant la conversation ; « […] » marque ce qui y manquait déjà. Les réponses de Claude ne sont pas reproduites mot à mot, seul leur contenu utile est repris. Le brief et la demande d'export sont complets dans `original/source-data/`.

## Objectif et contexte
Maison de famille ou d'un proche. L'utilisateur veut voir ce que donnerait la maison rendue habitable : bien conçue, fonctionnelle, adaptée à la montagne. Il attend un rendu réaliste et un vrai travail de vérification (« Mega cook it »), avec des réponses courtes.

## Messages de l'utilisateur, dans l'ordre
1. Brief joint (`brief-initial.txt`).
2. « Famille ou proche » ; « Tout est à faire à l'intérieur, actuellement il n'y a aucun mur ni rien, juste les dalles béton. Tu dois me faire une simulation de ce que ça pourrait donner après travaux majeurs pour être habitable, bien designé, fonctionnel et adapté à l'environnement. Il faut 2 logements distincts (le 1er, et le 2e + combles, car il y a déjà un "trou" carré au milieu de la dalle des combles […] il faut mettre des escaliers) » ; « Logements séparés » ; « Fais au mieux selon mes réponses précédentes » ; « Un projet d'aménagement ».
3. « Pour les mesures et autres données, consulte aussi le cadastre, Google Street View et d'autres cartes […] (les 2 étages principaux font 56 m2 de surface chacun) »
4. « J'ai l'impression que tu as pris les mauvaises photos de l'extérieur : il devrait y avoir 3 fenêtres sur le balcon et sur l'étage 2 (qui ne possède pas de balcon). […] j'ai peur que tu aies pris la mauvaise maison. Mega cook it »
5. « J'espère que tu as bien rechallengé, vérifié et pris en compte les bonnes mesures et dimensions, tout doit être corrigé et adapté pour vraiment correspondre à la bonne maison »
6. Questions sur l'avancement.
7. « Il faut ajouter une chambre à l'étage 1 (sachant qu'il y a une petite fenêtre au niveau de la salle de bains sur ta proposition), fais mieux »
8. « Si on veut trouer des fenêtres dans les murs sur le seul côté qui n'en a aucune, ça couterait combien par fenêtre ? Donne un ordre de grandeur »
9. « Ne mets pas la fenêtre pour l'instant, je parlais bien de l'étage 1 avec le balcon. Fais une estimation du coût total des travaux »
10. « Le dortoir des combles doit devenir une vraie chambre et permettre de faire dormir 3 personnes (le poêle dégage) »
11. « Et le poële dégage aussi complètement du 2ème étage puisqu'il y aura une PAC air-eau avec chauffage au sol, ce qui permettra de libérer de l'espace dans l'appartement (à optimiser) »
12. Demande d'export (`demande-export-v1.txt`).

## Contraintes du brief toujours valables
Nouvel artefact privé, distinct de « Valberg – Beuil en 3D » qu'il ne faut pas modifier. Aucun nom ni recherche sur les occupants. Aucune image Street View recopiée. Échelle d'un adulte de 1,75 m. Matières libres, lumière précalculée, chargement raisonnable sur iPhone. Contrôler visuellement ordinateur et téléphone avant de livrer. Dire ce qui est mesuré, dit, inventé.

## Comment la maison a été mesurée
Trois points de vue de rue ont été recalés sur les bords du toit relevés par le LiDAR HD (erreurs de l'ordre de 10 à 30 cm), puis les baies projetées sur le plan de chaque façade. L'emprise a été recoupée avec le cadastre et les 56 m² annoncés. Calculs : `original/source-data/survey/fit.py` et `m2.py`. Le modèle a ensuite été superposé aux vues de rue : façades, toit, balcon et garages concordent.

## Coûts donnés (ordres de grandeur de Claude, sans devis, pour la version 1.0.0 ; jamais refaits)
- Percer une fenêtre dans le mur ouest : 3 500 à 6 000 € pièce.
- Travaux complets : environ 260 000 € TTC (fourchette 180 000 à 340 000 €), dont 95 000 € pour le logement 1 et 165 000 € pour le logement 2.
- Avec PAC air-eau et chauffage au sol, poêle déduit : 265 000 à 270 000 €.

## Capacité obtenue (version 1.0.0)
Logement 1 : 2 chambres, 4 couchages. Logement 2 : 5 couchages en chambres (lit 160, lit 140, lit 90), plus un appoint sur la mezzanine.
