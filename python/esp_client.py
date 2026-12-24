"""Commande des LED par MQTT, avec confirmation par l'ESP32."""

import json
import logging
import threading
import time
from collections.abc import Iterable, Mapping

log = logging.getLogger(__name__)


class EspClient:
    """Amène les LED à l'état voulu sans jamais bloquer la boucle vidéo.

    - desired : ce que le programme veut ;
    - confirmed : ce que l'ESP32 a publié sur /status (None = inconnu).

    Tant que les deux diffèrent, la commande est renvoyée. Le réseau est géré
    par le thread de paho-mqtt : publish() ne fait que déposer le message.
    """

    def __init__(self, mqtt_client, prefix: str, keys: Iterable[str],
                 retry_delay: float = 2.0):
        self._mqtt = mqtt_client
        self._prefix = prefix
        self._retry_delay = retry_delay
        self._desired = {key: False for key in keys}
        self._confirmed: dict[str, bool | None] = dict.fromkeys(self._desired)
        self._sent: dict[str, tuple[bool, float]] = {}  # dernière commande et heure
        self._connected = False
        self._esp_online = False
        self._condition = threading.Condition()

        mqtt_client.on_connect = self._on_connect
        mqtt_client.on_disconnect = self._on_disconnect
        mqtt_client.on_message = self._on_message

    def start(self, broker: str, port: int) -> None:
        """Lance la connexion en arrière-plan. paho se reconnecte seul."""
        self._mqtt.connect_async(broker, port, keepalive=15)
        self._mqtt.loop_start()

    def set_states(self, states: Mapping[str, bool]) -> None:
        """À appeler à chaque image : envoie ou renvoie ce qui est nécessaire."""
        with self._condition:
            self._desired.update(states)
        self._send_pending()

    def confirmed(self) -> dict[str, bool | None]:
        with self._condition:
            return dict(self._confirmed)

    def close(self, timeout: float = 5.0) -> bool:
        """Éteint les LED et se déconnecte. Faux si l'extinction n'est pas confirmée."""
        deadline = time.monotonic() + timeout
        self.set_states(dict.fromkeys(self._desired, False))
        while not (turned_off := self._synced()) and time.monotonic() < deadline:
            with self._condition:
                self._condition.wait(0.05)
            self._send_pending()
        self._mqtt.disconnect()
        self._mqtt.loop_stop()
        return turned_off

    def _synced(self) -> bool:
        with self._condition:
            return self._confirmed == self._desired

    def _send_pending(self) -> None:
        now = time.monotonic()
        commands = {}
        with self._condition:
            # Sans destinataire, inutile d'envoyer : l'essai aura lieu au retour
            if not (self._connected and self._esp_online):
                return
            for key, on in self._desired.items():
                last_on, last_time = self._sent.get(key, (None, 0.0))
                waiting = last_on == on and now - last_time < self._retry_delay
                if self._confirmed[key] != on and not waiting:
                    commands[key] = on
                    self._sent[key] = (on, now)
                    self._confirmed[key] = None  # inconnu jusqu'à la réponse
        # Hors du verrou : les callbacks de paho en ont besoin
        for key, on in commands.items():
            self._mqtt.publish(f"{self._prefix}/cmd/{key}", "ON" if on else "OFF")

    # ------------------------------------ Callbacks, appelés par le thread paho
    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code.is_failure:
            log.warning("Connexion refusée par le broker : %s", reason_code)
            return
        log.info("Connecté au broker MQTT")
        with self._condition:
            self._connected = True
        client.subscribe([(f"{self._prefix}/status", 1), (f"{self._prefix}/online", 1)])

    def _on_disconnect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code.is_failure:
            log.warning("Connexion au broker perdue : %s", reason_code)
        with self._condition:
            self._connected = False
        self._set_online(False)

    def _on_message(self, client, userdata, message) -> None:
        if message.topic == f"{self._prefix}/online":
            online = message.payload == b"online"
            log.info("ESP32 %s", "en ligne" if online else "hors ligne")
            self._set_online(online)
        elif message.topic == f"{self._prefix}/status":
            self._read_status(message.payload)

    def _set_online(self, online: bool) -> None:
        with self._condition:
            self._esp_online = online
            self._sent.clear()
            if not online:
                self._confirmed = dict.fromkeys(self._confirmed)
            self._condition.notify_all()

    def _read_status(self, payload: bytes) -> None:
        # Broker public : un message peut venir de n'importe qui
        try:
            status = json.loads(payload)
            states = {key: status[key] for key in self._desired}
        except (ValueError, KeyError, TypeError):
            log.warning("Message d'état invalide ignoré")
            return
        if not all(isinstance(on, bool) for on in states.values()):
            log.warning("Message d'état invalide ignoré")
            return
        with self._condition:
            changes = {key: on for key, on in states.items()
                       if self._confirmed[key] != on}
            self._confirmed.update(states)
            self._condition.notify_all()
        for key, on in changes.items():
            log.info("LED %s : %s", key, "ON" if on else "OFF")
