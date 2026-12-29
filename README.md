# Intérieur du 1798 en 3D

Visite à la première personne d'un projet d'aménagement : deux logements, garage, atelier de bricolage, local vélos et skis, au 1798 route des Launes à Beuil. La visite s'ouvre sur une photo à 360° du séjour. On passe d'une pièce à l'autre, on suit la visite guidée de deux minutes, ou l'on marche dans la vue 3D. Une maquette ouverte montre aussi ce qui existe et ce qui est projet, les cotes, les couchages, les rangements, les réseaux, le chauffage et les points à vérifier.

```
npm start                 # puis http://127.0.0.1:8000 ; Python 3 suffit, la visite est fournie assemblée
npm run start:original    # la toute première version (1.0.0), sans rien installer
npm run validate          # contrôles du modèle, après pip install -r requirements.txt
```

Aucune connexion n'est nécessaire à l'exécution : three.js est inclus. Installation complète : `pip install -r requirements.txt`, puis `npm install` pour le validateur glTF (facultatif). Blender (`bpy`) ne sert qu'à modifier la géométrie ou la lumière.

À mesurer sur place : `docs/fiche-de-releve.html`, une page à imprimer. Reprendre le projet : `HANDOVER.md`. Travailler avec Claude Code : `CLAUDE.md` est lu automatiquement, prompts prêts dans `PROMPTS.md`.
