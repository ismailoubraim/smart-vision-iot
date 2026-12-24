"""Logique anti-clignotement, sans caméra, réseau ni modèle."""

from collections.abc import Collection, Iterable


class StateFilter:
    """Change un état seulement après plusieurs images consécutives d'accord.

    YOLO peut rater un objet sur une image isolée. Sans filtre, la LED
    clignoterait à chaque erreur.
    """

    def __init__(self, keys: Iterable[str], frames_on: int, frames_off: int):
        self.frames_on = frames_on
        self.frames_off = frames_off
        self.states = {key: False for key in keys}
        self._streaks = {key: 0 for key in self.states}

    def update(self, detected: Collection[str]) -> dict[str, bool]:
        """Prend les objets vus sur une image et renvoie les états stables."""
        for key, state in self.states.items():
            seen = key in detected
            if seen == state:
                self._streaks[key] = 0
                continue
            self._streaks[key] += 1
            if self._streaks[key] >= (self.frames_on if seen else self.frames_off):
                self.states[key] = seen
                self._streaks[key] = 0
        return dict(self.states)
