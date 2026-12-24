"""Faux broker et faux ESP32, sans réseau, pour le mode démo et les tests.

La classe offre les méthodes de paho.mqtt.client.Client utilisées par EspClient
et répond comme le firmware.
"""

import json
from collections.abc import Iterable
from types import SimpleNamespace

SUCCESS = SimpleNamespace(is_failure=False)


class FakeEsp32:
    def __init__(self, prefix: str, keys: Iterable[str]):
        self.prefix = prefix
        self.states = {key: False for key in keys}
        self.commands: list[tuple[str, str]] = []
        self.responding = True  # passe à False pour simuler des messages perdus
        self.on_connect = self.on_disconnect = self.on_message = None

    # ---------------------------------------------- Interface de paho-mqtt
    def connect_async(self, host, port, keepalive=60):
        pass

    def loop_start(self):
        self.on_connect(self, None, None, SUCCESS, None)

    def subscribe(self, topics):
        self.send_status()
        self.send_online(True)

    def publish(self, topic, payload):
        key = topic.removeprefix(f"{self.prefix}/cmd/")
        self.commands.append((key, payload))
        if self.responding and key in self.states and payload in ("ON", "OFF"):
            self.states[key] = payload == "ON"
            self.send_status()

    def disconnect(self):
        self.on_disconnect(self, None, None, SUCCESS, None)

    def loop_stop(self):
        pass

    # ------------------------------------------------ Comportement de l'ESP32
    def send(self, subtopic: str, payload: bytes) -> None:
        self.on_message(self, None, SimpleNamespace(
            topic=f"{self.prefix}/{subtopic}", payload=payload))

    def send_status(self) -> None:
        self.send("status", json.dumps(self.states).encode())

    def send_online(self, online: bool) -> None:
        self.send("online", b"online" if online else b"offline")

    def restart(self) -> None:
        self.send_online(False)
        self.states = dict.fromkeys(self.states, False)
        self.send_status()
        self.send_online(True)
