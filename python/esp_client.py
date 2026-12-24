"""Client HTTP de l'ESP32, exécuté dans son propre thread."""

import logging
import threading
import time
from collections.abc import Iterable, Mapping

import requests

log = logging.getLogger(__name__)


class EspClient:
    """Amène les LED à l'état voulu sans jamais bloquer la boucle vidéo.

    - desired : ce que le programme veut ;
    - confirmed : ce que l'ESP32 a confirmé (None = inconnu).

    Le thread envoie une commande quand les deux diffèrent, et recommence tant
    que l'ESP32 n'a pas répondu correctement.
    """

    def __init__(self, base_url: str, keys: Iterable[str], timeout: float = 2.0,
                 retry_delay: float = 1.0, sync_interval: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retry_delay = retry_delay
        self.sync_interval = sync_interval
        self._desired = {key: False for key in keys}
        self._confirmed: dict[str, bool | None] = dict.fromkeys(self._desired)
        self._connected: bool | None = None
        self._stopping = False
        self._condition = threading.Condition()
        self._session = requests.Session()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def set_states(self, states: Mapping[str, bool]) -> None:
        """Enregistre les états voulus. Retour immédiat, aucun accès réseau."""
        with self._condition:
            if any(self._desired[key] != on for key, on in states.items()):
                self._desired.update(states)
                self._condition.notify_all()

    def confirmed(self) -> dict[str, bool | None]:
        with self._condition:
            return dict(self._confirmed)

    def wait_until_synced(self, timeout: float) -> bool:
        """Attend que l'ESP32 ait confirmé tous les états voulus."""
        with self._condition:
            return self._condition.wait_for(lambda: not self._pending(), timeout)

    def close(self, timeout: float = 5.0) -> bool:
        """Éteint les LED puis arrête le thread. Faux si l'extinction échoue."""
        self.set_states(dict.fromkeys(self._desired, False))
        turned_off = self.wait_until_synced(timeout)
        with self._condition:
            self._stopping = True
            self._condition.notify_all()
        self._thread.join(self.timeout + 1)
        return turned_off

    # ------------------------------------------------------ Côté thread réseau
    def _pending(self) -> dict[str, bool]:
        return {key: on for key, on in self._desired.items()
                if self._confirmed[key] != on}

    def _run(self) -> None:
        next_sync = time.monotonic() + self.sync_interval
        while True:
            with self._condition:
                self._condition.wait_for(
                    lambda: self._stopping or self._pending(),
                    max(0.0, next_sync - time.monotonic()),
                )
                if self._stopping:
                    return
                commands = self._pending()

            if commands:
                results = [self._send(key, on) for key, on in commands.items()]
                success = all(results)
            else:
                success = self._sync()
                next_sync = time.monotonic() + self.sync_interval

            if not success:
                with self._condition:
                    self._condition.wait_for(lambda: self._stopping, self.retry_delay)

    def _send(self, key: str, on: bool) -> bool:
        response = self._get(f"/{key}_{'on' if on else 'off'}")
        if response is None:
            return False
        with self._condition:
            self._confirmed[key] = on
            self._condition.notify_all()
        log.info("LED %s : %s", key, "ON" if on else "OFF")
        return True

    def _sync(self) -> bool:
        """Relit /status : un ESP32 qui a redémarré a perdu ses états."""
        response = self._get("/status")
        try:
            status = response.json() if response is not None else {}
        except ValueError:
            status = {}
        with self._condition:
            for key in self._confirmed:
                self._confirmed[key] = status.get(key)
        return response is not None

    def _get(self, route: str) -> requests.Response | None:
        try:
            response = self._session.get(self.base_url + route, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as error:
            if self._connected is not False:  # un seul message par coupure
                log.warning("ESP32 injoignable, nouvel essai en cours : %s", error)
            self._connected = False
            return None
        if self._connected is False:
            log.info("Connexion à l'ESP32 rétablie")
        self._connected = True
        return response
