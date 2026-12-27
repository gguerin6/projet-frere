# Suite du projet intérieur

Dernière tâche terminée : premier export complet (1.0.0). Aucune tâche en cours.

## Demandes de l'utilisateur en attente
Aucune demande de modification en attente. Réponses attendues de lui :

| Question | Change quoi | Où |
|---|---|---|
| Taille et place de la petite fenêtre nord du 1er (photo) | `n1-fenetre-nord`, aujourd'hui supposée | building.json |
| Taille du trou existant entre 2e et combles | trémie 2,64 × 0,88 m supposée, donc l'escalier | building.json |
| Épaisseur réelle des murs, isolation prévue | surfaces | building.json |
| Poteaux ou murs porteurs intérieurs, hauteurs entre dalles | tout le plan | building.json |
| Arrivées d'eau, électricité, évacuations | place des pièces d'eau | plan.py |
| À qui est la bande de terrain à l'ouest | possibilité de fenêtres à l'ouest | decisions.md |
| Une PAC commune ou une par logement ; où mettre l'unité extérieure (suggéré : nord) | local technique, extérieur | plan.py |

## Corrections connues
Voir `docs/problemes-connus.md`. Priorité : déduire le chauffage au sol des hauteurs ; test sur un vrai iPhone.

## Améliorations proposées par Claude, NON validées
| Idée | Priorité proposée | Acceptée quand |
|---|---|---|
| Porte d'entrée nord ouvrable dans l'application | haute | on entre au 2e par le nord ; contrat inchangé |
| Sols relevés de 6 à 10 cm, plafonds inchangés | haute | hauteurs libres recalculées, combles vérifiés à 1,75 m |
| Cartes de lumière plus fines, bois et tissus plus détaillés | moyenne | comparaison avant/après aux mêmes points de vue |
| Placards, tiroirs et fenêtres ouvrants | moyenne | nouveaux vantaux avec identifiants et interactions |
| Lumières allumables, version nuit | moyenne | deuxième précalcul |
| Unité extérieure de PAC, suppression des cheminées inutiles | basse | décision de Guillaume |
