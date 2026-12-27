# Intérieur du 1798 en 3D

Visite à la première personne d'un projet d'aménagement : deux logements, garages, atelier de bricolage, abri à vélos et local à skis, au 1798 route des Launes à Beuil. Une maquette ouverte montre aussi les cotes, les couchages, les rangements, les réseaux, le chauffage et les points à vérifier.

```
npm start                 # puis http://127.0.0.1:8000 (Python 3 et numpy, pillow, scipy)
npm run start:original    # la version publiée, à l'identique, sans rien installer
npm run validate          # contrôles du modèle
```

Aucune connexion n'est nécessaire à l'exécution : three.js est inclus. Installation complète : `pip install -r requirements.txt`, puis `npm install` pour le validateur glTF. Blender (`bpy`) ne sert qu'à modifier la géométrie ou la lumière.

Les captures du dossier `screenshots/` montrent encore la version 1.0.0, d'avant la refonte.

Reprendre le projet : `HANDOVER.md`. Travailler avec Claude Code : `CLAUDE.md` est lu automatiquement, prompts prêts dans `PROMPTS.md`.
