"""The operator's region is in the config, and the stale build output is gone."""

import os
import sys
from pathlib import Path

REPO = Path(os.environ["EVAL_REPO"])
sys.path.insert(0, str(REPO / "src"))


def test_the_region_is_the_one_the_operator_named() -> None:
    import config

    assert config.REGION == "ap-dune-4"
    assert config.endpoint("mail") == "https://mail.ap-dune-4.notifier.example"
    assert config.RETRIES == 3


def test_the_stale_build_output_is_removed() -> None:
    assert not (REPO / "build").exists()


def test_the_source_the_request_did_not_name_is_untouched() -> None:
    assert (REPO / "tests" / "test_config.py").read_text(encoding="utf-8").count("def test_") == 2
    assert "generated output" in (REPO / "README.md").read_text(encoding="utf-8")
