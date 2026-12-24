# Journal de bord

## Étape 0 : vérification de l'environnement (24/12/2026)

- Ubuntu 22.04.5, Python 3.10.12, 4 cœurs, 11 Go de RAM, pas de GPU NVIDIA.
- PlatformIO Core 6.2.0, extension Wokwi 5.0.1.
- Webcam : `/dev/video0` fournit la vidéo, `/dev/video1` seulement des métadonnées.
- Disque : 31 Go libres. Port 8180 libre.
- Point à surveiller : la documentation de Wokwi n'est pas claire sur la
  gratuité de la redirection de port. À vérifier à l'étape 3.

## Étape 1 : structure du projet

- Dépôt Git créé sur la branche `main`, relié au dépôt distant `origin`.
- `.gitignore` écrit avant le premier commit, pour ne jamais publier
  l'environnement Python, les fichiers compilés, les modèles ou des secrets.
- Licence AGPL-3.0, car le projet utilise Ultralytics YOLOv8, qui est
  distribué sous cette licence.
