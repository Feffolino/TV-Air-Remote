from pathlib import Path
from types import SimpleNamespace

from tv_air_remote import __main__ as app
from tv_air_remote.__main__ import build_config, main, parse_args


def test_parse_args_defaults():
    args = parse_args([])
    assert args.config == "config.yaml"
    assert args.camera is None
    assert args.lang is None
    assert not args.dry_run


def test_parse_args_language():
    assert parse_args(["--lang", "it"]).lang == "it"


def test_dry_run_without_config_uses_defaults(tmp_path):
    args = parse_args(["--dry-run", "--config", str(tmp_path / "missing.yaml")])
    assert build_config(args).tv.host == "dry-run"


def test_missing_config_exits_with_error(tmp_path, caplog):
    assert main(["--config", str(tmp_path / "missing.yaml")]) == 1
    assert "config.example.yaml" in caplog.text


def test_example_config_is_valid():
    example = Path(__file__).resolve().parent.parent / "config.example.yaml"
    args = parse_args(["--config", str(example)])
    cfg = build_config(args)
    assert cfg.tv.port == 8002
    assert cfg.mapping["tv"]["PALM_CLICK"].key == "KEY_ENTER"
    assert "Victory" not in cfg.mapping["tv"]


class _Camera:
    def __init__(self, frames=10):
        self.frames = frames

    def read(self):
        assert self.frames > 0, "the loop did not stop"
        self.frames -= 1
        return object(), self.frames


def _run_loop_with_window(monkeypatch, visibility, keys=()):
    """Run the main loop with a fake window; return the number of frames shown."""
    visibility, keys, shown = list(visibility), list(keys), []
    monkeypatch.setattr(app, "draw", lambda *args: None)
    monkeypatch.setattr(app.cv2, "imshow", lambda *args: shown.append(1))
    monkeypatch.setattr(app.cv2, "waitKey", lambda _: keys.pop(0) if keys else -1)
    monkeypatch.setattr(app.cv2, "getWindowProperty", lambda *args: visibility.pop(0))
    recognizer = SimpleNamespace(recognize=lambda frame, t_ms: [])
    interpreter = SimpleNamespace(mode="tv", gesture=None, joysticks={},
                                  update=lambda hands, t_ms: [])
    tv = SimpleNamespace(status=SimpleNamespace(value="dry-run"))
    app.run_loop(_Camera(), recognizer, interpreter, tv)
    return len(shown)


def test_closing_the_window_stops_the_loop(monkeypatch):
    assert _run_loop_with_window(monkeypatch, [1.0, 1.0, 0.0]) == 3


def test_backend_without_window_visibility_keeps_running(monkeypatch):
    assert _run_loop_with_window(monkeypatch, [-1.0] * 3, keys=[-1, -1, ord("q")]) == 3
