import pytest

from config import parse_args


def test_defaults():
    args = parse_args([])
    assert (args.model, args.source, args.url) == (
        "yolov8n.pt", 0, "http://localhost:8180")


def test_source_can_be_a_camera_or_a_file():
    assert parse_args(["--source", "2"]).source == 2
    assert parse_args(["--source", "video.mp4"]).source == "video.mp4"


@pytest.mark.parametrize("options", [
    ["--confidence", "1.5"], ["--confidence", "0"], ["--frames-on", "0"]])
def test_invalid_values_are_rejected(options):
    with pytest.raises(SystemExit):
        parse_args(options)
