"""Smart Vision IoT : programme principal."""

import logging
import signal
import sys

import cv2
import paho.mqtt.client as mqtt

from config import KEYS, TARGETS, MqttSettings, load_mqtt_settings, parse_args
from detector import Detector
from display import FpsCounter, draw
from esp_client import EspClient
from fake_esp32 import FakeEsp32
from state import StateFilter

WINDOW = "Smart Vision IoT"
log = logging.getLogger("main")


def window_closed() -> bool:
    """Vrai si l'utilisateur appuie sur Échap ou q, ou ferme la fenêtre."""
    key = cv2.waitKey(1) & 0xFF
    return key in (27, ord("q")) or cv2.getWindowProperty(
        WINDOW, cv2.WND_PROP_VISIBLE) < 1


def run(args, capture, detector: Detector, client: EspClient) -> None:
    state_filter = StateFilter(KEYS, args.frames_on, args.frames_off)
    fps = FpsCounter()
    while True:
        ok, frame = capture.read()
        if not ok:
            log.info("Fin de la vidéo ou webcam déconnectée")
            return
        detections = detector.detect(frame)
        client.set_states(state_filter.update({d.target.key for d in detections}))
        fps.tick()
        if not args.no_window:
            draw(frame, detections, client.confirmed(), fps.value)
            cv2.imshow(WINDOW, frame)
            if window_closed():
                return


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        datefmt="%H:%M:%S")
    args = parse_args()
    try:
        settings = (MqttSettings("demo", 0, "demo") if args.demo
                    else load_mqtt_settings())
    except ValueError as error:
        log.error("%s", error)
        return 1

    # Un arrêt par « kill » passe aussi par le bloc finally : LED éteintes
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

    log.info("Chargement du modèle %s", args.model)
    detector = Detector(args.model, args.confidence, TARGETS)

    capture = cv2.VideoCapture(args.source)
    if not capture.isOpened():
        log.error("Impossible d'ouvrir la source vidéo %s", args.source)
        return 1
    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # limite le retard de l'image

    if args.demo:
        log.info("Mode démo : broker et ESP32 simulés, aucun accès réseau")
        connection = FakeEsp32(settings.prefix, KEYS)
    else:
        connection = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client = EspClient(connection, settings.prefix, KEYS)
    client.start(settings.broker, settings.port)
    if not args.no_window:
        cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    try:
        run(args, capture, detector, client)
    except KeyboardInterrupt:
        log.info("Arrêt demandé")
    finally:
        capture.release()
        cv2.destroyAllWindows()
        if client.close():
            log.info("LED éteintes")
        else:
            log.warning("ESP32 injoignable : extinction des LED non confirmée")
    return 0


if __name__ == "__main__":
    sys.exit(main())
