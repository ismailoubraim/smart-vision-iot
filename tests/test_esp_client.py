import pytest

from config import KEYS
from esp_client import EspClient
from fake_esp32 import FakeEsp32

OFF = dict.fromkeys(KEYS, False)
UNKNOWN = dict.fromkeys(KEYS)


@pytest.fixture
def esp():
    return FakeEsp32("test", KEYS)


def start(esp, retry_delay=60.0):
    client = EspClient(esp, "test", KEYS, retry_delay=retry_delay)
    client.start("unused", 0)
    return client


def test_command_reaches_the_esp_and_is_confirmed(esp):
    client = start(esp)
    client.set_states(OFF | {"phone": True})
    assert esp.commands == [("phone", "ON")]
    assert client.confirmed() == esp.states == OFF | {"phone": True}


def test_same_state_is_sent_once(esp):
    client = start(esp)
    for _ in range(50):
        client.set_states(OFF | {"person": True})
    assert esp.commands == [("person", "ON")]


def test_unconfirmed_command_is_retried(esp):
    esp.responding = False
    client = start(esp, retry_delay=0)
    client.set_states(OFF | {"person": True})
    client.set_states(OFF | {"person": True})
    assert esp.commands == [("person", "ON")] * 2
    assert client.confirmed()["person"] is None

    esp.responding = True
    client.set_states(OFF | {"person": True})
    assert client.confirmed()["person"] is True


def test_retry_waits_for_the_delay(esp):
    esp.responding = False
    client = start(esp, retry_delay=60)
    for _ in range(10):
        client.set_states(OFF | {"person": True})
    assert len(esp.commands) == 1


def test_opposite_command_does_not_wait_for_the_delay(esp):
    esp.responding = False
    client = start(esp, retry_delay=60)
    client.set_states(OFF | {"person": True})
    client.set_states(OFF)
    assert esp.commands == [("person", "ON"), ("person", "OFF")]


def test_nothing_is_sent_while_the_esp_is_offline(esp):
    client = start(esp)
    esp.send_online(False)
    client.set_states(OFF | {"person": True})
    assert esp.commands == []
    assert client.confirmed() == UNKNOWN

    esp.send_status()
    esp.send_online(True)
    client.set_states(OFF | {"person": True})
    assert esp.states["person"] is True


def test_states_are_restored_after_an_esp_restart(esp):
    client = start(esp)
    client.set_states(OFF | {"bottle": True})
    esp.restart()
    assert esp.states == OFF
    client.set_states(OFF | {"bottle": True})
    assert esp.states["bottle"] is True


@pytest.mark.parametrize("payload", [
    b"", b"\xff", b"[]", b"null", b"{}", b'{"person":1,"phone":0,"bottle":0}'])
def test_invalid_status_is_ignored(esp, payload):
    client = start(esp)
    esp.send("status", payload)
    assert client.confirmed() == OFF


def test_close_turns_leds_off(esp):
    client = start(esp)
    client.set_states(dict.fromkeys(KEYS, True))
    assert client.close() is True
    assert esp.states == OFF


def test_close_reports_an_unconfirmed_shutdown(esp):
    client = start(esp)
    client.set_states(dict.fromkeys(KEYS, True))
    esp.responding = False
    assert client.close(timeout=0.1) is False
