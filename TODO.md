# Suite du projet intérieur

Dernier travail : refonte complète (`docs/refonte-2026-12.md`), version 2.0.0 en préparation, **aucune archive produite**. L'export attend une demande explicite.

## À relever ou à trancher par l'utilisateur
Le détail et la raison de chaque point sont dans `core/data/validations.json` (thème « À vérifier » de l'application).

| Point | Change quoi | Où |
|---|---|---|
| Hauteur sous le faîtage et place des poutres | tous les combles | building.json, `enveloppe` |
| Cotes exactes de la trémie | escalier intérieur | building.json, `escalier` |
| Poteaux, porteurs, hauteurs entre dalles, épaisseur des murs | tout le plan | building.json |
| Profondeur des garages, mur ou non entre les deux | stationnement | building.json, `garages` |
| Largeur utile de la porte du rez-de-chaussée | voiture du garage | niveau_rdc.py |
| Fraiseuse Z1C : garage où elle est, encombrement, poids, alimentation | atelier | building.json, `atelier` |
| Droit de passage partagé avec le voisin de l'est | accès du logement 1 | hors modèle |
| Nature des plaques de l'appentis (amiante possible) | abri à vélos | hors modèle |
| Arrivées d'eau, égout, puissance électrique | colonnes, local technique | reseaux.json |
| Petite fenêtre nord du 1er (photo) | `n1-fenetre-nord` | building.json |

## À confier à un professionnel avant travaux
Bilan thermique (puissance et emplacement de la pompe à chaleur) ; structure (trois fenêtres de pignon, porte vers les garages, percements des dalles pour les gaines, tranchée sous la dalle, dalle sous la fraiseuse, auvents, charge de neige, poids des chapes) ; sortie des combles en cas de feu ; autorisation d'urbanisme pour les percements.

## Améliorations possibles, non demandées
| Idée | Intérêt |
|---|---|
| Images calculées des autres points de vue | 4 à 6 min chacune, `pipeline/photos.py` |
| Version de nuit, lampes allumables | deuxième calcul de lumière, 2 h |
| Placards et fenêtres ouvrants | montrer les rangements de l'intérieur |
| Essai sur un vrai téléphone | jamais fait |
