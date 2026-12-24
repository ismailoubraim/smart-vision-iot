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

## Étape 2 : firmware et circuit

- Code de l'énoncé (ESP8266) adapté à l'ESP32 : `WiFi.h`, `WebServer.h`,
  GPIO 25, 26 et 27.
- Les six fonctions presque identiques de l'énoncé sont remplacées par un
  tableau de LED et une seule fonction `setLed`. Ajouter une LED côté firmware
  revient à ajouter une ligne au tableau.
- Ajouts : route `/status` en JSON, page web qui se met à jour seule,
  redémarrage si le Wi-Fi reste indisponible 20 secondes.
- Circuit Wokwi : une résistance de 220 ohms par LED, cathodes au GND.
- Plateforme fixée à `espressif32@6.9.0`.
- Compilation réussie : RAM 13,8 %, Flash 59,3 %.
- Fonctionnement dans le simulateur : à tester à l'étape 3.

## Étape 3 : test des routes dans Wokwi

- Échec. Le port 8180 était ouvert par VS Code, mais 12 requêtes vers `/status`
  ont échoué : une sans réponse en 8 secondes, les autres coupées avec
  « Recv failure: Connection reset by peer ». Cause exacte non trouvée.
- Les autres routes n'ont pas été testées.
- Décision : remplacer HTTP par MQTT (voir « Passage à MQTT »).

## Étape 4 : installation Python et webcam

- PyTorch 2.14.1 installé en version CPU avant Ultralytics. Vérifié :
  `torch.version.cuda` vaut `None`, aucune bibliothèque CUDA installée.
- `nvidia-ml-py` est présent : c'est une dépendance d'Ultralytics, un petit
  module Python qui lit l'état des GPU. Ce n'est pas CUDA.
- Webcam : images de 640 x 480 lues, 44 images en 4 secondes, soit 11 FPS. La
  pièce était sombre (luminosité moyenne de 29 sur 255), ce qui peut expliquer
  cette valeur basse.

## Étape 5 : YOLO et intégration

- YOLOv8n sur ce PC, sans GPU : 102 ms par image en 640 x 480, soit environ
  9,8 images par seconde (moyenne sur 40 images).
- Mode démo testé sur une vidéo fabriquée : 2 images isolées avec des
  personnes sont ignorées, une présence durable allume la LED, 3 images noires
  ne l'éteignent pas, une absence durable l'éteint.
- Arrêt par signal pendant une détection : LED éteintes avant la fermeture.
- ESP32 absent : la vidéo continue, le programme réessaie et signale à la fin
  que l'extinction n'est pas confirmée.
- Webcam réelle en mode démo : le programme tourne et s'arrête proprement.
  Aucun objet n'a été détecté pendant cet essai.
- Problème : contour du texte décalé, car OpenCV 5 élargit les lettres quand le
  trait est épais. Solution : dessiner le contour en décalant le texte d'un pixel.
- Téléphone et bouteille devant la webcam : à tester à l'étape 7.

## Étape 6 : tests

- 18 tests pytest réussis : filtre anti-clignotement, client HTTP et options.
  Ils n'utilisent ni webcam ni modèle.
- Les tests passent aussi dans un environnement vierge sans PyTorch.
- Ils se lancent sur le PC avec la commande `pytest`.

## Passage à MQTT

- Pourquoi : avec HTTP, le PC devait entrer dans le réseau simulé de Wokwi. Avec
  MQTT, l'ESP32 et le PC ouvrent chacun une connexion sortante vers un broker.
- Retirés : serveur web de l'ESP32, redirection de port, client et faux serveur
  HTTP. Les étapes 2 à 6 ci-dessus décrivent la version HTTP.
- `mqtt.ini` contient le broker, le port et l'identifiant unique. Il est lu par
  Python et par PlatformIO, et n'est pas publié : sur un broker public,
  connaître l'identifiant suffit pour commander les LED.
- Une commande est confirmée seulement quand l'ESP32 publie son nouvel état.
  Sinon, elle est renvoyée après 2 secondes.
- Seuls « ON », « OFF », l'état des LED et la présence de l'ESP32 passent par le
  broker. Aucune image n'est envoyée.
- 28 tests pytest réussis. Firmware compilé : RAM 13,7 %, Flash 57,2 %.
- Essai avec paho-mqtt et un broker Mosquitto local : commandes, coupure du
  broker, reconnexion, Last Will et extinction à la fermeture réussis.
- Test dans Wokwi, via broker.hivemq.com : réussi. L'état obtenu est celui que
  l'ESP32 publie. Le délai va de l'envoi à la confirmation.

| Commande | État attendu | État obtenu | Délai |
|---|---|---|---|
| person ON | verte | verte | 474 ms |
| phone ON | verte, rouge | verte, rouge | 853 ms |
| bottle ON | verte, rouge, bleue | verte, rouge, bleue | 270 ms |
| person OFF | rouge, bleue | rouge, bleue | 549 ms |
| phone OFF | bleue | bleue | 1828 ms |
| bottle OFF | aucune | aucune | 353 ms |

- Observation visuelle des LED dans le simulateur : à compléter.
