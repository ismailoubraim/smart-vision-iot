import threading
import time

import pytest

from config import KEYS
from esp_client import EspClient
from fake_esp32 import FakeEsp32

OFF = dict.fromkeys(KEYS, False)


def wait_for(condition, timeout=3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.005)
    return False


@pytest.fixture
def esp():
    fake = FakeEsp32(KEYS)
    fake.start()
    yield fake
    fake.stop()


@pytest.fixture
def make_client():
    clients = []

    def make(url, **options):
        options = {"timeout": 0.5, "retry_delay": 0.02, "sync_interval": 60} | options
        client = EspClient(url, KEYS, **options)
        client.start()
        clients.append(client)
        return client

    yield make
    for client in clients:
        client.close(timeout=0.1)


def test_command_reaches_the_esp(esp, make_client):
    client = make_client(esp.url)
    client.set_states(OFF | {"phone": True})
    assert client.wait_until_synced(3)
    assert esp.states == OFF | {"phone": True}
    assert client.confirmed() == esp.states


def test_same_state_is_sent_once(esp, make_client):
    client = make_client(esp.url)
    for _ in range(50):
        client.set_states(OFF | {"person": True})
    assert client.wait_until_synced(3)
    for _ in range(50):
        client.set_states(OFF | {"person": True})
    time.sleep(0.1)
    assert esp.requests.count("/person_on") == 1


def test_failed_command_is_not_confirmed_then_retried(esp, make_client):
    esp.failing = True
    client = make_client(esp.url)
    client.set_states(OFF | {"person": True})
    assert wait_for(lambda: esp.requests.count("/person_on") >= 2)
    assert client.confirmed()["person"] is None

    esp.failing = False
    assert client.wait_until_synced(3)
    assert esp.states["person"] is True


def test_set_states_does_not_wait_for_the_network(make_client):
    release = threading.Event()
    esp = FakeEsp32(KEYS)
    answer = esp.handle
    esp.handle = lambda path: (release.wait(2), answer(path))[1]
    esp.start()
    try:
        client = make_client(esp.url)
        start = time.perf_counter()
        client.set_states(OFF | {"bottle": True})
        assert time.perf_counter() - start < 0.1
        assert client.confirmed()["bottle"] is None
    finally:
        release.set()
        esp.stop()


def test_states_are_restored_after_an_esp_restart(esp, make_client):
    client = make_client(esp.url, sync_interval=0.05)
    client.set_states(OFF | {"bottle": True})
    assert client.wait_until_synced(3)
    esp.states["bottle"] = False  # l'ESP32 redémarre, LED éteintes
    assert wait_for(lambda: esp.states["bottle"])


def test_close_turns_leds_off(esp, make_client):
    client = make_client(esp.url)
    client.set_states(dict.fromkeys(KEYS, True))
    assert client.wait_until_synced(3)
    assert client.close() is True
    assert esp.states == OFF


def test_close_reports_an_unreachable_esp(esp, make_client):
    esp.failing = True
    assert make_client(esp.url).close(timeout=0.1) is False
