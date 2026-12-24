"""Réglages du projet et options de la ligne de commande."""

import argparse
import configparser
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MQTT_CONFIG = ROOT / "mqtt.ini"
MQTT_EXAMPLE = ROOT / "mqtt.example.ini"
PLACEHOLDER_ID = "CHANGE_ME"


@dataclass(frozen=True)
class Target:
    """Un objet à surveiller et la LED associée."""

    key: str  # nom utilisé dans les topics : cmd/<key>
    yolo_class: str  # nom de la classe dans le modèle YOLO
    label: str  # texte affiché (sans accent : limite d'OpenCV)
    color: tuple[int, int, int]  # couleur au format BGR d'OpenCV


TARGETS = (
    Target("person", "person", "Personne", (60, 180, 30)),
    Target("phone", "cell phone", "Telephone", (50, 50, 230)),
    Target("bottle", "bottle", "Bouteille", (230, 120, 30)),
)
KEYS = tuple(target.key for target in TARGETS)


@dataclass(frozen=True)
class MqttSettings:
    broker: str
    port: int
    device_id: str

    @property
    def prefix(self) -> str:
        return f"smart-vision-iot/{self.device_id}"


def load_mqtt_settings(path: Path = MQTT_CONFIG) -> MqttSettings:
    parser = configparser.ConfigParser()
    if not parser.read(path, encoding="utf-8"):
        raise ValueError(f"{path} est absent : lancez python python/init_config.py")
    try:
        section = parser["mqtt"]
        settings = MqttSettings(section["broker"], int(section["port"]),
                                section["device_id"])
    except KeyError as error:
        raise ValueError(f"Réglage absent de {path} : {error}") from error
    if settings.device_id in ("", PLACEHOLDER_ID):
        raise ValueError(f"device_id n'est pas renseigné dans {path}")
    return settings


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
    parser.add_argument("--frames-on", type=positive_int, default=3,
                        help="images consécutives avant d'allumer")
    parser.add_argument("--frames-off", type=positive_int, default=8,
                        help="images consécutives avant d'éteindre")
    parser.add_argument("--demo", action="store_true",
                        help="remplace le broker et l'ESP32 par une simulation locale")
    parser.add_argument("--no-window", action="store_true",
                        help="n'ouvre pas de fenêtre vidéo")
    return parser.parse_args(argv)
