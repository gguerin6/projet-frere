# Conventions

## Repère
Mètres. Droitier. x : ouest → est le long de la façade sud. y : sud → nord. z : vers le haut. Origine : angle sud-ouest de la maçonnerie, sol du garage (z = 0 ≈ 1550,2 m d'altitude). Angles en degrés, sens trigonométrique vu de dessus. L'origine est fixe et ne dépend pas de la boîte englobante.

| Vers | Conversion |
|---|---|
| glTF, three.js | X = x, Y = z, Z = −y ; même angle autour de +Y |
| Lambert 93 | rotation de +2,0617° puis translation (1017667,42 ; 6340438,264), altitude + 1550,2 |

Le long de la façade, l'azimut vrai de x est de 90,8° : la façade regarde presque plein sud.

Niveaux : `rdc` 0,00 ; `n1` 2,90 ; `n2` 5,80 ; `combles` 8,72 ; `ext` pour l'extérieur. Codes internes hérités : G, A, B, C, X.

## Identifiants
Minuscules, chiffres et tirets. `--` sépare une partie de son objet : `n1-porte-terrasse--vantail`. L'identifiant est **opaque** : son préfixe rappelle l'endroit d'origine, pas l'actuel. Les spots portent leur position d'origine dans leur nom ; elle ne change pas si on les déplace. Registre : `core/data/identifiers.json`, statuts `actif`, `supprime`, `remplace`, `divise`, `fusionne`, `deprecie`.

Fusion : déclarer chaque ancien avec `--remplace ancien nouveau`. Division : `--remplace ancien nouveau1,nouveau2`.

## Provenance des données
| Valeur | Sens |
|---|---|
| `utilisateur` | dit par le propriétaire |
| `photographie` | mesuré sur des vues de rue calées sur le LiDAR, au sud et au nord |
| `lidar` | IGN LiDAR HD |
| `calcul` | déduit d'autres valeurs |
| `hypothese` | supposé, à confirmer |
| `proposition_claude` | choix d'aménagement de Claude |

La vue « Existant et projet » de l'application prend ses couleurs dans ces valeurs : les tenir à jour, c'est la tenir juste. Tout ce qui est dans `core/model/` est une proposition, sauf mention. Précision (`precision_m`) et confiance sont indiquées par cote dans `building.json`.

## Versions
`version.json` : modèle, schéma des données, contrat. Majeure du modèle : l'enveloppe ou une ancre bouge. Mineure : intérieur modifié. Correctif : visuel ou erreur. Le contrat ne passe en majeure que si l'origine, les axes, le format, une entrée ou un champ disparaissent. La révision est une empreinte de tous les fichiers de référence, de la géométrie, de la lumière et des ressources.
