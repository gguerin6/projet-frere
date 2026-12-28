# Suite du projet intérieur

Dernier travail : maison plus aérée, demandée après la première revue (décisions 37 à 50), rendu photoréaliste dedans et dehors, relecture (2.1.0) ; puis garage et atelier échangés, placards à linge ouvrables (51 et 52, version 2.2.0) ; vues à 360° en qualité photo, étiquettes masquables et placards à ménage ouvrables (53 à 55, version 2.3.0) ; ouverture directe en vue à 360° (56, version 2.3.1). Toute nouvelle archive attend une demande explicite.

## À relever ou à trancher par l'utilisateur
Le détail et la raison de chaque point sont dans `core/data/validations.json` (thème « À vérifier » de l'application).

| Point | Change quoi | Où |
|---|---|---|
| Hauteur sous le faîtage et place des poutres | tous les combles | building.json, `enveloppe` |
| Cotes exactes de la trémie | escalier intérieur | building.json, `escalier` |
| Poteaux, porteurs, hauteurs entre dalles, épaisseur des murs | tout le plan | building.json |
| Profondeur du volume sous la terrasse, mur ou poutre entre les deux portes | longueur des voitures | building.json, `garages` |
| Largeur utile des deux portes sous la terrasse | voitures du garage | building.json, `stationnement` |
| Fraiseuse Z1C : garage où elle est, encombrement, poids, alimentation ; modèle du tour à bois | atelier | building.json, `atelier` |
| Petite fenêtre existante de la chambre 1 des combles : dimensions, s'ouvre-t-elle ? | seule fenêtre de la chambre | niveau_combles.py |
| Droit de passage partagé avec le voisin de l'est | accès du logement 1 | hors modèle |
| Nature des plaques de l'appentis (amiante possible) | local vélos et skis | hors modèle |
| Arrivées d'eau, égout, puissance électrique | colonnes, local technique | reseaux.json |
| Petite fenêtre nord du 1er : photo et dimensions. Laissée telle quelle pour l'instant (28/12/2026) | lumière de la chambre 2 | building.json, `n1-fenetre-nord` |

## À confier à un professionnel avant travaux
Bilan thermique (puissance et emplacement de la pompe à chaleur) ; structure (deux fenêtres de pignon, porte entre l'atelier et le garage, percements des dalles pour les gaines, tranchée sous la dalle, dalle sous la fraiseuse, auvents, charge de neige, poids des chapes) ; bruit et feu entre l'atelier et le logement 1 (faux plafond, plots) ; sortie des combles en cas de feu, l'escalier étant ouvert sur la pièce de vie ; autorisation d'urbanisme pour les percements.

## Améliorations possibles, non demandées
| Idée | Intérêt |
|---|---|
| Mesurer le premier affichage sur un poste avec carte graphique | 30 s avant la 2.1.0, gain non mesuré |
| Version de nuit, lampes allumables | deuxième calcul de lumière, 2 h |
| Placards et fenêtres ouvrants | montrer les rangements de l'intérieur |
| Essai sur un vrai téléphone | jamais fait |
