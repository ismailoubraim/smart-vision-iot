# Rapport : Smart Vision IoT

![Circuit Wokwi avec les LED rouge et bleue allumées](../figures/03_led_telephone_bouteille.png)

*Les LED rouge et bleue sont allumées : un téléphone et une bouteille sont
détectés.*

La vidéo de la webcam n'est pas montrée pour des raisons de vie privée, mais
chacun peut lancer le programme pour la voir.

Projet personnel inspiré d'un TP universitaire. L'énoncé d'origine utilise un
NodeMCU ESP8266 réel et HTTP. Cette version utilise un ESP32 simulé dans Wokwi
et MQTT.

## 1. Objectifs

- Détecter en temps réel une personne, un téléphone ou une bouteille avec une
  webcam et YOLOv8.
- Allumer la LED associée à chaque objet sur un ESP32.
- Obtenir un système stable : pas de clignotement, reconnexion automatique et
  extinction des LED à la fermeture.

La webcam, la détection et les messages MQTT sont réels. L'ESP32 et les LED sont
simulés.

## 2. Architecture

```mermaid
flowchart LR
    A[Webcam] --> B[YOLOv8<br/>Python sur le PC]
    B -->|ON / OFF| C[Broker MQTT]
    C -->|ON / OFF| D[ESP32<br/>simulé dans Wokwi]
    D --> E[3 LED]
    D -.->|état des LED| C
    C -.->|confirmation| B
```

| Couche IoT | Élément du projet |
|---|---|
| Perception | webcam (capteur), ESP32 et LED (actionneurs) |
| Réseau | Wi-Fi et MQTT |
| Traitement | Python et YOLOv8 sur le PC |
| Application | signalement des objets détectés |

Topics utilisés, avec le préfixe `smart-vision-iot/<id>` :

| Topic | Émetteur | Contenu |
|---|---|---|
| `/cmd/person`, `/cmd/phone`, `/cmd/bottle` | Python | `ON` ou `OFF` |
| `/status` | ESP32 | état des 3 LED en JSON |
| `/online` | ESP32 ou broker | `online` ou `offline` |

Aucune image n'est envoyée au broker.

## 3. Circuit

![Circuit Wokwi, toutes les LED éteintes](../figures/01_circuit_wokwi.png)

*Le circuit au repos : toutes les LED sont éteintes.*

| Objet | LED | GPIO | Résistance |
|---|---|---|---|
| Personne | verte | 25 | 220 Ω |
| Téléphone | rouge | 26 | 220 Ω |
| Bouteille | bleue | 27 | 220 Ω |

La résistance relie le GPIO à l'anode de la LED. Les cathodes sont reliées au
GND. La résistance limite le courant pour protéger la LED et la broche.

## 4. Firmware

Le fichier [src/main.cpp](../src/main.cpp) utilise le framework Arduino.

- Un tableau décrit les trois LED : nom, broche et état. L'énoncé utilisait six
  fonctions presque identiques.
- L'ESP32 s'abonne à `/cmd/+`. Le signe `+` remplace le nom de l'objet.
- Après chaque commande valide, il change la LED et publie l'état des trois LED.
- Il se reconnecte seul au Wi-Fi et au broker.
- Son Last Will est un message confié d'avance au broker. Si l'ESP32 disparaît,
  le broker publie `offline` à sa place.

Le broker, le port et l'identifiant viennent de `mqtt.ini`. PlatformIO les ajoute
au moment de la compilation.

## 5. Programme Python

| Module | Rôle |
|---|---|
| [config.py](../python/config.py) | réglages et options |
| [detector.py](../python/detector.py) | détection avec YOLOv8 |
| [state.py](../python/state.py) | filtre anti-clignotement |
| [esp_client.py](../python/esp_client.py) | commandes MQTT et confirmations |
| [display.py](../python/display.py) | boîtes, FPS et états |
| [fake_esp32.py](../python/fake_esp32.py) | simulation pour le mode démo et les tests |
| [init_config.py](../python/init_config.py) | création de `mqtt.ini` |
| [main.py](../python/main.py) | programme principal |

Pour chaque image, le programme :

1. lit la webcam ;
2. détecte les objets ;
3. applique le filtre : 3 images d'accord pour allumer, 8 pour éteindre ;
4. dépose les commandes nécessaires, que le thread de paho-mqtt envoie ;
5. affiche l'image et les états confirmés par l'ESP32.

Le client compare l'état voulu et l'état confirmé. S'ils diffèrent, il renvoie la
commande après 2 secondes. À la fermeture, il demande l'extinction et attend la
confirmation pendant 5 secondes au maximum.

## 6. Fonctionnement de YOLOv8

YOLO signifie « You Only Look Once ». Le réseau de neurones analyse l'image
entière en un seul passage et donne, pour chaque objet :

- une boîte, c'est-à-dire sa position ;
- une classe, par exemple `person` ;
- un score de confiance entre 0 et 1.

Le modèle a trois parties. Le « backbone » extrait les formes de l'image. Le
« neck » combine les informations à plusieurs échelles, pour les petits et les
grands objets. La « head » produit les boîtes et les classes. Enfin, une étape
appelée NMS supprime les boîtes en double sur un même objet.

Le projet utilise `yolov8n`, la plus petite version, déjà entraînée sur les 80
classes du jeu de données COCO. Il n'y a pas eu de nouvel entraînement. Le
programme garde trois classes et un seuil de confiance de 0,4.

## 7. Étapes réalisées

1. Vérification de l'environnement.
2. Création de la structure du projet et du dépôt Git.
3. Adaptation du firmware à l'ESP32 et création du circuit Wokwi.
4. Installation de PyTorch en version CPU et test de la webcam.
5. Test de YOLO seul, puis intégration complète.
6. Écriture des tests pytest.
7. Remplacement de HTTP par MQTT.
8. Essais des trois objets devant la webcam.
9. Rédaction de la documentation.

Le détail est dans le [journal de bord](journal.md).

## 8. Problèmes et solutions

| Problème | Solution |
|---|---|
| Le code de l'énoncé est prévu pour l'ESP8266 | bibliothèques et broches adaptées à l'ESP32 |
| Par HTTP, les requêtes vers l'ESP32 simulé étaient coupées (« Connection reset by peer »), cause exacte non trouvée | passage à MQTT, sans redirection de port |
| L'ESP32 disparaissait du broker pendant les essais | garder la fenêtre du simulateur visible, car la simulation se met en pause quand elle est cachée |
| Python et l'ESP32 doivent utiliser le même broker et le même identifiant | un seul fichier `mqtt.ini`, lu des deux côtés |
| Le contour du texte était décalé avec OpenCV 5 | contour dessiné en décalant le texte d'un pixel |

## 9. Tests

### Commandes MQTT dans Wokwi

L'état obtenu est celui que l'ESP32 publie.

| Commande | LED allumées, attendu | Obtenu | Délai de confirmation |
|---|---|---|---|
| person ON | verte | verte | 474 ms |
| phone ON | verte, rouge | verte, rouge | 853 ms |
| bottle ON | verte, rouge, bleue | verte, rouge, bleue | 270 ms |
| person OFF | rouge, bleue | rouge, bleue | 549 ms |
| phone OFF | bleue | bleue | 1828 ms |
| bottle OFF | aucune | aucune | 353 ms |

### Essais devant la webcam, simulateur visible

| Action | Attendu | Obtenu |
|---|---|---|
| Personne | LED verte allumée | réussi |
| Téléphone | LED rouge allumée | réussi |
| Bouteille | LED bleue allumée | réussi |
| Fermeture avec Échap | toutes les LED éteintes | réussi |

![Circuit Wokwi avec la LED verte allumée](../figures/02_led_personne.png)

*La LED verte est allumée : une personne est détectée. L'image en haut du rapport
montre le résultat pour un téléphone et une bouteille.*

![Journal MQTT avec les états des LED et deux déconnexions](../figures/04_terminal_mqtt.png)

*Journal MQTT du programme Python.*

L'ESP32 passe deux fois hors ligne, à 19:15:27 et à 19:16:20. C'est une limite de
la simulation : Wokwi se met en pause quand sa fenêtre est cachée. À son retour,
à 19:15:39 et à 19:16:22, l'ESP32 republie automatiquement l'état des 3 LED. Le
programme Python le compare à l'état voulu et envoie une commande seulement pour
les LED qui diffèrent.

### Tests automatiques et mesures

- 28 tests pytest réussis, lancés sur le PC, sans webcam, modèle ni réseau.
- YOLOv8n : 102 ms par image de 640 × 480, moyenne sur 40 images, soit environ
  9,8 images par seconde (Intel Core i5-6200U, sans GPU NVIDIA).
- Pendant 30 secondes de calcul YOLO, l'ESP32 a répondu aux 22 commandes
  envoyées : médiane 833 ms, maximum 2430 ms.
- Firmware : 13,7 % de la RAM et 57,2 % de la Flash.

La précision de la détection n'a pas été mesurée.

## 10. Limites

- L'ESP32 et les LED sont simulés. Rien n'a été testé sur du matériel réel.
- Quand la fenêtre du simulateur est cachée, la simulation se met en pause et
  l'ESP32 se déconnecte du broker.
- Le broker est public, sans authentification ni chiffrement. Connaître
  l'identifiant suffit pour commander les LED.
- Si Python s'arrête brutalement, ou si l'ESP32 est hors ligne à la fermeture,
  les LED peuvent rester allumées.

## 11. Réponses aux questions de l'énoncé

**1. Pourquoi YOLOv8 n'est-il pas exécuté directement sur l'ESP8266 ?**
Il n'a ni la mémoire ni la puissance nécessaires. C'est aussi vrai pour l'ESP32 :
il a environ 520 Ko de RAM interne, alors que le fichier YOLOv8n pèse environ
6 Mo.

**2. Quel est le rôle de la couche traitement ?**
Elle transforme les images en décisions. YOLOv8 trouve les objets, puis Python
décide quelles LED allumer.

**3. Pourquoi utilise-t-on HTTP entre Python et le NodeMCU ?**
HTTP est simple : une adresse correspond à une action et se teste dans un
navigateur. Ce projet l'a utilisé au début, puis l'a remplacé par MQTT, car la
redirection de port vers le simulateur ne fonctionnait pas.

**4. Quelle est la différence entre un capteur et un actionneur ?**
Un capteur mesure le monde réel, comme la webcam. Un actionneur agit sur lui,
comme une LED.

**5. Pourquoi le PC et le NodeMCU doivent-ils être sur le même réseau Wi-Fi ?**
En HTTP, le PC contacte directement l'adresse IP locale de la carte. Cette
adresse n'est normalement pas accessible depuis un autre réseau. Avec MQTT, ce
n'est plus nécessaire : il suffit que chacun puisse joindre le broker.

**6. Quel est le rôle du seuil de confiance ?**
Il écarte les détections trop incertaines. Un seuil bas trouve plus d'objets,
mais fait plus d'erreurs. Un seuil haut fait moins d'erreurs, mais rate des
objets.

**7. Pourquoi éviter d'envoyer plusieurs fois la même commande ?**
Pour ne pas charger inutilement le réseau et l'ESP32. Le programme envoie une
commande quand l'état change, et la renvoie seulement si elle n'est pas
confirmée.

**8. Comment remplacer HTTP par MQTT ?**
C'est ce qui a été fait. Python publie `ON` ou `OFF` sur un topic par objet.
L'ESP32 s'y abonne, change la LED et publie son état. Un broker transmet les
messages.
