from pathlib import Path

import pytest
import yaml

from tools.readme_install_steps import steps

README = Path(__file__).resolve().parents[1] / "README.md"


def test_readme_gives_each_installation_step() -> None:
    files = steps(README.read_text(encoding="utf-8"))
    service = yaml.safe_load(files["compose.yaml"])["services"]["server"]
    assert service["image"].startswith("ghcr.io/legion-works/assist-live-server:")
    assert "assist_live_server.provision" in files["provision.sh"]
    assert "--healthcheck" in files["healthcheck.sh"]
    assert "--print-token" in files["token.sh"]
    assert files["http.sh"].count("curl ") == 2
    assert "client.stt(" in files["speech.sh"]


def test_missing_step_stops_the_check() -> None:
    text = README.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="heading not found"):
        steps(text.replace("### Test STT and TTS before Home Assistant setup", ""))
