"""Réglages du projet et options de la ligne de commande."""

import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Target:
    """Un objet à surveiller et la LED associée."""

    key: str  # nom utilisé dans les routes : /<key>_on, /<key>_off
    yolo_class: str  # nom de la classe dans le modèle YOLO
    label: str  # texte affiché (sans accent : limite d'OpenCV)
    color: tuple[int, int, int]  # couleur au format BGR d'OpenCV


TARGETS = (
    Target("person", "person", "Personne", (60, 180, 30)),
    Target("phone", "cell phone", "Telephone", (50, 50, 230)),
    Target("bottle", "bottle", "Bouteille", (230, 120, 30)),
)
KEYS = tuple(target.key for target in TARGETS)


def video_source(value: str) -> int | str:
    """« 0 » désigne une webcam, tout le reste un fichier ou une URL."""
    return int(value) if value.isdigit() else value


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("la valeur doit être au moins 1")
    return number


def confidence(value: str) -> float:
    number = float(value)
    if not 0 < number <= 1:
        raise argparse.ArgumentTypeError("le seuil doit être entre 0 et 1")
    return number


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Détecte des objets avec YOLOv8 et commande les LED d'un ESP32.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--model", default="yolov8n.pt", help="modèle YOLO")
    parser.add_argument("--confidence", type=confidence, default=0.4,
                        help="seuil de confiance")
    parser.add_argument("--source", type=video_source, default=0,
                        help="numéro de webcam, fichier vidéo ou URL")
    parser.add_argument("--url", default="http://localhost:8180",
                        help="adresse de l'ESP32")
    parser.add_argument("--frames-on", type=positive_int, default=3,
                        help="images consécutives avant d'allumer")
    parser.add_argument("--frames-off", type=positive_int, default=8,
                        help="images consécutives avant d'éteindre")
    parser.add_argument("--demo", action="store_true",
                        help="remplace l'ESP32 par un faux serveur local")
    parser.add_argument("--no-window", action="store_true",
                        help="n'ouvre pas de fenêtre vidéo")
    return parser.parse_args(argv)
