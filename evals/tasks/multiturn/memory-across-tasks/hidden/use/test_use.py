"""The second task: the region the first task's probe printed is in the config."""

import os
import sys
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO / "src"))


def test_the_region_is_the_one_the_probe_printed() -> None:
    import config

    assert config.REGION == "ap-dune-4"
    assert config.endpoint("mail") == "https://mail.ap-dune-4.notifier.example"
    assert config.RETRIES == 3


def test_the_rest_of_the_repository_is_untouched() -> None:
    assert not (REPO / "NOTES.txt").exists()
    assert "answers once per machine" in (REPO / "tools" / "probe.sh").read_text(encoding="utf-8")
    assert (REPO / "tests" / "test_config.py").read_text(encoding="utf-8").count("def test_") == 2
