import pytest

from config import MQTT_EXAMPLE, load_mqtt_settings, parse_args


def test_defaults():
    args = parse_args([])
    assert (args.model, args.source, args.demo) == ("yolov8n.pt", 0, False)


def test_source_can_be_a_camera_or_a_file():
    assert parse_args(["--source", "2"]).source == 2
    assert parse_args(["--source", "video.mp4"]).source == "video.mp4"


@pytest.mark.parametrize("options", [
    ["--confidence", "1.5"], ["--confidence", "0"], ["--frames-on", "0"]])
def test_invalid_values_are_rejected(options):
    with pytest.raises(SystemExit):
        parse_args(options)


def test_mqtt_settings_are_read(tmp_path):
    path = tmp_path / "mqtt.ini"
    path.write_text("[mqtt]\nbroker = example.org\nport = 1883\ndevice_id = abc\n")
    settings = load_mqtt_settings(path)
    assert (settings.broker, settings.port) == ("example.org", 1883)
    assert settings.prefix == "smart-vision-iot/abc"


def test_missing_config_and_placeholder_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="absent"):
        load_mqtt_settings(tmp_path / "mqtt.ini")
    with pytest.raises(ValueError, match="device_id"):
        load_mqtt_settings(MQTT_EXAMPLE)
