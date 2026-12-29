# Suite du projet intérieur

Dernier travail : passe de finition de toute la maison et de la visite (2.4.0, décisions 57 à 62). Avant elle : maison plus aérée et rendu photoréaliste (2.1.0, décisions 37 à 50), garage et atelier échangés (2.2.0), vues à 360° en qualité photo (2.3.0), ouverture directe sur l'une d'elles (2.3.1). Toute nouvelle archive attend une demande explicite.

## À relever ou à trancher par l'utilisateur
Le détail et la raison de chaque point sont dans `core/data/validations.json` (thème « À vérifier » de l'application). Pour mesurer sur place : `docs/fiche-de-releve.html`, une page à imprimer, seize mesures ; les mêmes numéros sont sur la coupe `docs/plans/coupe.svg`.

| Point | Change quoi | Où |
|---|---|---|
| Hauteur sous le faîtage et place des poutres | tous les combles | building.json, `enveloppe` |
| Cotes exactes de la trémie | escalier intérieur | building.json, `escalier` |
| Poteaux, porteurs, hauteurs entre dalles, épaisseur des murs | tout le plan | building.json |
| Dessus de la dalle brute par rapport aux seuils des portes | sols chauffants, portes, escalier | building.json, `niveaux` |
| Mur nord du 1er et du rez-de-chaussée, contre la terre : traces d'eau, drain | doublage, salle de bains, cuisine | hors modèle |
| Profondeur du volume sous la terrasse, mur ou poutre entre les deux portes | longueur des voitures | building.json, `garages` |
| Largeur utile des deux portes sous la terrasse | voitures du garage | building.json, `ouvertures` (`rdc-garage-porte-1` et `-2`), puis `stationnement` |
| Fraiseuse Z1C : garage où elle est, encombrement, poids, alimentation ; modèle du tour à bois | atelier | building.json, `atelier` |
| Petite fenêtre existante de la chambre 1 des combles : dimensions, s'ouvre-t-elle ? | seule fenêtre de la chambre | building.json, `combles-lucarne` |
| Droit de passage partagé avec le voisin de l'est | accès du logement 1 | hors modèle |
| Nature des plaques de l'appentis (amiante possible) | local vélos et skis | hors modèle |
| Arrivées d'eau, égout, puissance électrique | colonnes, local technique | reseaux.json |
| Petite fenêtre nord du 1er : photo et dimensions. Laissée telle quelle pour l'instant (28/12/2026) | lumière de la chambre 2 | building.json, `n1-fenetre-nord` |
| Porte vitrée du 1er : en verre dépoli, comme au 2e ? Du passage, que le voisin emprunte aussi, on voit le séjour et jusqu'au chevet de la chambre 1 | intimité du logement 1 | `niveau_n1.py`, `depoli=True` dans l'appel de `porte_entree` |
| Au 2e, un long canapé sous le mur de pierre, à la place de la console, du pouf et de la table basse ? L'écran passerait sur la cloison d'en face | salon du 2e | `niveau_n2.py` |
| La vue « Autres usages » propose une buanderie au fond de l'atelier, alors que la décision 19 refuse toute machine à laver au garage : la retirer ? | une des trois propositions | building.json, `local_evolutif` |
| Vus sur la photo aérienne, tout près de la maison : deux arbustes, et une bande rouge-brun de 1,50 m entre l'appentis et la véranda voisine. Non dessinés. Que sont-ils ? | abords | `core/data/releve-ortho.json` |

## À confier à un professionnel avant travaux
Bilan thermique (puissance et emplacement de la pompe à chaleur) ; structure (deux fenêtres de pignon, porte entre l'atelier et le garage, percements des dalles pour les gaines, tranchée sous la dalle, dalle sous la fraiseuse, auvents, charge de neige, poids des chapes) ; bruit et feu entre l'atelier et le logement 1 (faux plafond, plots) ; sortie des combles en cas de feu, l'escalier étant ouvert sur la pièce de vie ; autorisation d'urbanisme pour les percements ; électricité (triphasé, place des tableaux) ; évacuations des cuisines.

## Améliorations possibles, non demandées
| Idée | Intérêt |
|---|---|
| Essayer la visite sur un vrai téléphone, dans Safari et dans Firefox | jamais fait : seulement simulé dans Chrome |
| Mesurer l'ouverture et la marche sur un poste avec carte graphique | jamais fait |
| Le soir dans toute la visite, lampes allumables | aujourd'hui, seulement quelques vues à 360° ; il faut refaire la lumière et toutes les photos : 4 h environ |
| Autres placards et fenêtres ouvrants | montrer les rangements de l'intérieur ; quatre placards s'ouvrent déjà |
