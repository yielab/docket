"""The entry point: ``python -m docket_linear --config <file.toml> [--once]``."""

from __future__ import annotations

import argparse
import logging
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from docket_linear.config import Config, ConfigError, load_config
from docket_linear.docket_api import DocketClient, DocketError
from docket_linear.linear import LinearClient, LinearError, RateLimited
from docket_linear.poll import Poller
from docket_linear.state import State, StateError

log = logging.getLogger("docket_linear")
MIN_API_VERSION = 6


def run(config: Config, *, once: bool = False) -> int:
    """Poll until stopped (or once); the exit code is 1 when a one-shot poll had an error."""
    docket = DocketClient(config.docket_url, config.docket_token)
    version = docket.api_version()
    if version < MIN_API_VERSION:
        raise DocketError(f"docket answers API {version}; this client needs {MIN_API_VERSION}")
    poller = Poller(
        config,
        LinearClient(config.linear_url, config.linear_key),
        docket,
        State.load(config.state_file),
    )
    while True:
        wait = config.poll_seconds
        failed = True
        try:
            failed = bool(poller.poll_once())
        except RateLimited as exc:
            wait = max(wait, exc.retry_after)
            log.warning("%s; waiting %s s", exc, wait)
        except (LinearError, DocketError) as exc:
            log.warning("poll failed: %s", exc)
        if once:
            return 1 if failed else 0
        time.sleep(wait)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="docket_linear", description=__doc__)
    parser.add_argument("--config", required=True, type=Path, help="the TOML configuration file")
    parser.add_argument("--once", action="store_true", help="poll once and exit")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(message)s")
    try:
        return run(load_config(args.config), once=args.once)
    except (ConfigError, StateError, DocketError) as exc:
        log.error("%s", exc)
        return 2
    except KeyboardInterrupt:
        return 0
