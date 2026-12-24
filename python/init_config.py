"""Crée mqtt.ini avec un identifiant unique, une seule fois."""

import secrets
import sys

from config import MQTT_CONFIG, MQTT_EXAMPLE, PLACEHOLDER_ID


def main() -> int:
    if MQTT_CONFIG.exists():
        print(f"{MQTT_CONFIG.name} existe déjà : rien n'est modifié.")
        return 0
    lines = MQTT_EXAMPLE.read_text(encoding="utf-8").splitlines(keepends=True)
    settings = "".join(line for line in lines if not line.startswith(";"))
    MQTT_CONFIG.write_text(
        settings.replace(PLACEHOLDER_ID, secrets.token_hex(8)).lstrip(),
        encoding="utf-8")
    print(f"{MQTT_CONFIG.name} créé. Recompilez maintenant le firmware.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
